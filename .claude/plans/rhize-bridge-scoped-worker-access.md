# rhize-bridge: review findings and scoped worker access

Status: draft for Codex review, 2026-12-04. Owner: rhize-ops (`scripts/agent_bridge.py`,
`docs/agent-bridge.md`, `skills/cross-model-handoff`). Nothing here is built yet.

## Why

On 2026-12-04 a thread could not use the bridge for Mac-side work because bridge workers have
no tools. The owner asked whether that is a bridge choice or a hard limit, and asked for the bridge
to be reviewed and enhanced.

Answer: it is a bridge choice. `worker_command` disables shell, patch, MCP and web for Codex
and passes `--tools ""` to Claude. Two things are Codex-side and stay out of reach of any
bridge change: `codex exec` refuses connector writes when no one can approve, and the Codex
CLI (0.169.0) cannot create scheduled tasks (desktop app and web only).

## Review of the current bridge (1.1.0, rhize-ops 0.39.1)

Sound and kept as is: subscription-only auth with no API fallback, argv arrays, environment
allowlist, private state, UUID idempotency, model pins, the Codex worker home that drops global
`AGENTS.md` and skills, fail-closed parsing, coordinator-owned tests and integration.

Gaps found:

1. A worker cannot look at anything it was not handed. A review of a large diff or a design
   that touches several files has to fit in 64 KB of pasted evidence, and the reviewer cannot
   open a neighbouring file to check a claim. Most `needs_context` results come from this.
2. A task worker cannot run a test. It returns whole replacement files it has never executed,
   so every defect reaches the coordinator.
3. `job_status` has no wait. Callers poll every 5 to 10 seconds, which costs a model turn each.
4. A caller that loses its job ID (compaction, restart) cannot find the job. There is no list.
5. `submit` holds the SQLite write lock while `snapshot` runs `git` (up to 10 s), which stalls
   the other host's connection.
6. Job folders hold source and prompts and are never pruned.
7. `timeout_seconds` tops out at 600, which is right for no-tools work and too short for a
   worker that explores or runs tests.

## Design: access levels

One new optional request field, `access`, on `request_review` and `request_task`. The default
is `none`, which is today's behaviour byte for byte.

| Level | Worker may | Worker may not |
| --- | --- | --- |
| `none` | answer from the packet | anything else (unchanged) |
| `inspect` | read files inside a bridge-made copy of the repository | write, run commands that change state, network, MCP, web, read outside the copy |
| `build` | `inspect`, plus edit files and run commands inside the copy | network, MCP, web, write outside the copy, touch the source checkout |

Not offered: a level that acts on the live machine (connectors, scripts against real state).
See decision D1.

### The copy

For `inspect` and `build` the bridge builds `<job>/workspace` before the worker starts:

- Source: `git ls-files -z --cached --others --exclude-standard` in `repository`, so tracked
  files plus untracked files that are not ignored. Working-tree content is copied, so
  uncommitted edits are included, as today.
- Excluded: `.git`, symlinks, files over 2 MB, and any path with a component matching
  `.env*` or the existing credential/secret name pattern. Ignored files (which is where
  `.env` lives) never enter because of `--exclude-standard`.
- Caps: 20,000 files and 200 MB, else the request is rejected.
- No `.git` directory in the copy. The worker cannot reach repository metadata, hooks or
  remotes.
- Binding: a manifest of path to SHA-256 is stored with the job; `source.tree_hash` is the
  hash of that manifest. `expected_head` is checked as today.
- A review with `access` other than `none` takes `repository` and `expected_head` too.

### What each CLI is started with

Codex, `inspect`: today's argv with `shell_tool` left on, `--sandbox read-only`, cwd set to the
copy, network off (default), `mcp_servers={}`, web search disabled, approval policy `never`.
Codex, `build`: the same with `--sandbox workspace-write`, `apply_patch_freeform` on, and
`sandbox_workspace_write.network_access=false`. Only the copy is a writable root.

Claude, `inspect`: `--tools "Read,Grep,Glob"`, no Bash, cwd set to the copy, permission mode
`dontAsk`, empty MCP config, hooks disabled, file tools confined to the working directory.
Claude, `build`: adds `Edit,Write,Bash` with the built-in sandbox on
(`sandbox.enabled`, `allowUnsandboxedCommands:false`, `failIfUnavailable:true`, no allowed
network domains, writes allowed only in the copy).

The system prompt gains one paragraph per level saying what the worker may do. The prompt is
guidance only. Enforcement is the three layers below.

### Three layers of enforcement

1. **CLI confinement** as above.
2. **Event audit.** The bridge already rejects any native item that is not a message or
   reasoning. For a tool level it accepts only the item types that level allows
   (Codex: `command_execution`, plus `file_change` for `build`; Claude: `tool_use` for the
   allowed tool names) and fails the job on anything else (`mcp_tool_call`, `web_search`,
   `collab_tool_call`, unknown types). For Claude it also checks every file-tool path
   resolves inside the copy. Claude tool levels switch to `--output-format stream-json
   --verbose` so tool calls are visible. The audited list of commands and exit codes is
   returned in the result as `activity`.
3. **Result derived from disk, not from the worker's claim.** For `build`, the patch is the
   diff between the manifest and the copy after the worker exits. Any changed, created or
   deleted path outside `editable_paths` fails the job. The worker's JSON answer carries
   summary and findings only. The coordinator still verifies hashes, runs its own checks and
   integrates, exactly as today.

### Read confinement is the hard part

Verified from the Codex source: the read-only and workspace-write sandboxes on macOS allow
reading the whole disk (`(allow file-read*)`), including `~/.ssh` and other repositories.
Network is off, so nothing leaves the machine except through the worker's own conversation
with its provider. That is still a path for a secret to reach OpenAI or Anthropic if repository
content talks the worker into reading it.

Codex has permission profiles (`default_permissions`, `[permissions.<name>.filesystem]` with
`read`/`write`/`deny`) that can restrict reads. They are marked Beta, are silently ignored
when `--sandbox` is passed, and have not been tried on 0.169.0. Claude's sandbox has
`filesystem.denyRead`/`allowRead` for Bash only; its file tools are a separate permission
layer.

So the bridge must not assume. See decision D2.

### Deployment gate and per-binary attestation

- A server started without `--allow-access` rejects every request whose `access` is not
  `none`. The tool schema advertises only the levels the deployment allows. Installing a
  release therefore changes nothing until a host entry gains the flag, which is a deliberate
  change with the owner's go.
- A level is usable for a target only if `<state>/confinement/<target>.json` holds a passing
  probe record for that level whose CLI version and binary SHA-256 match the binary the
  bridge is about to run. A CLI upgrade invalidates it and requests fail with
  `confinement_unverified` until the probe is run again. The bridge never runs the probe
  itself.
- The probe is `tests/rhize-ops/worker_confinement_probe.py`, modelled on
  `muse_confinement_probe.py`: a disposable home with canary files outside the copy, the
  bridge's exact argv, and a control that must be able to read the canary or the probe
  reports itself broken. Codex is probed without a model call through `codex sandbox macos`
  where possible. Claude needs one small subscription call per level, because its file-tool
  confinement lives in the CLI, not in an OS sandbox.

### Smaller changes in the same release

- `job_status` takes optional `wait_seconds` (0 to 45) and returns early when the job is
  terminal.
- New tool `list_jobs`: this origin's most recent jobs (ID, kind, target, status, age), 20 by
  default.
- `snapshot` runs before the SQLite write lock is taken; the lock covers only the
  check-and-insert.
- `timeout_seconds` maximum is 600 for `none`, 1800 for `inspect` and `build`.
- `agent_bridge.py --prune --older-than-days N` deletes terminal job folders and keeps the
  database rows. Manual only.
- Docs, skill, README, GUIDE, CHANGELOG, and the "Shared Claude/Codex bridge" section of
  `claude-config` `CLAUDE.md` plus `codex/AGENTS.md`, in the same change.

## Decisions for review

D1. **No live-machine level.** Recommendation: do not build one. Running a script or calling a
connector on the Mac already has an owner, the coordinating host's own tools under its own
approval rules. A bridge worker doing the same would be a second, weaker permission system
driven by a model that reads untrusted repository content. The two things the 2026-12-04
thread wanted (connector writes, creating a scheduled task) are refused or absent in
`codex exec` anyway.

D2. **Read confinement policy.** Recommendation: `inspect` and `build` are enabled for a
target only where the probe proves reads outside the copy are denied. Where the CLI cannot do
that, the level stays off for that target. Alternative: allow it with a deny list of known
secret locations and accept the remaining risk.

D3. **Copy, not a git worktree.** Recommendation: copy. A worktree shares `.git`, so a worker
with write access could reach refs, hooks and config of the real repository.

D4. **`build` needs toolchains** (node through mise, Python virtualenvs) that live under the
home directory, which strict read confinement denies. Recommendation: ship `build` behind
the same gate, with read access to an explicit, deployment-configured list of toolchain
directories (`--build-read-root`, repeatable), and treat `build` on a target as unavailable
until the probe passes with that list. If neither CLI can express "deny home except these
roots", ship `inspect` only and leave `build` designed but off.

D5. **Result from disk for `build`** rather than replacement files in the answer.
Recommendation: yes; it removes the 256 KB answer cap from the edit path and means an edit the
worker did not report is still seen.

D6. **Attestation by version and binary hash.** Recommendation: yes. The alternative, trusting
flags by name, is how the Sep 27 skills leak happened: a flag that was accepted and did
nothing.

## Order of work

1. Phase A (cloud, unit-tested with fake CLIs): access field, copy and manifest, per-level
   argv, event audit, disk-derived patch, deployment gate, attestation check, `wait_seconds`,
   `list_jobs`, lock fix, prune, docs. Default behaviour unchanged.
2. Phase B (Mac): write and run the probe against the installed Codex and Claude binaries,
   record fixtures, correct the argv to what actually confines, release, install.
3. Phase C (owner's go): add `--allow-access` to the host entries and run one live review and
   one live task per direction.

## Not verified yet

- Any permission-profile behaviour on Codex 0.169.0, and whether `-c` overrides apply with
  `--ignore-user-config`.
- Whether Claude's Bash sandbox and file-tool confinement apply in `--print` mode, and the
  exact flag spellings on the installed version.
- Whether `stream-json` keeps `modelUsage` and `structured_output` on the final result.

## Review outcome, 2026-12-04 (supersedes the draft above where they differ)

Codex review through rhize-bridge, job `05d8656d-cca0-480f-ac33-98cfaf489120`, requested model
`gpt-6.2-astra` (served model unattested, as for every Codex job). Verdicts: D1 agree; D2 to D6
agree with changes. Probes ran the same day on Codex CLI 0.169.0 and Claude Code 2.1.303.

What the probes established:

- Codex default sandbox reads the whole disk. A permission profile passed only with `-c`
  (`default_permissions="scoped"`, `permissions.scoped.filesystem={":minimal"="read",
  ":workspace_roots"="read"}`) denies reads outside the workspace under `codex sandbox`.
  `:minimal` still exposes `/tmp` (read and write), `/private/var/tmp`, `/etc` and
  `/Applications`, so the workspace must not live under a temp directory and temp paths need
  an explicit deny. There is no `codex sandbox macos` subcommand; the form is
  `codex sandbox [OPTIONS] -- <cmd>`. Whether the profile holds under `codex exec` with
  `--ignore-user-config` is not verified: it needs a model call.
- Claude `--restricted --tools "Read,Grep,Glob"` denied a Read outside the working directory
  in `--print` mode. The stream's `result` event carries `modelUsage`, `structured_output` and
  `permission_denials`, is not the last line, and reports `success` despite a denial.
  `StructuredOutput` appears in the tool list. Grep, Glob and symlinks were not exercised.
- `build` is unproven on both: the mise node shim cannot exec under the Codex profile, and
  the Claude Bash sandbox was not tried.

Adopted scope for this release:

1. `access: "inspect"` on `request_review` only. `build` stays designed and is not built.
2. The copy holds caller-selected `inspect_paths` (files or directories, tracked files only
   unless `include_untracked` is true), read with no-follow opens, regular files only, hashed
   from the bytes copied, caps enforced while reading, omissions reported in the result.
3. Deployment gate is `--inspect-root <dir>` (repeatable): a repository must sit under an
   authorized root. No roots means no inspect.
4. Attestation is bound to target, level, policy hash (the argv template and probe revision),
   resolved executable and its SHA-256, CLI version and OS version.
5. The probe must show a positive workspace read and an observed denial for each prohibited
   operation through the production launch. A tool call the model skipped is inconclusive.
6. Listing recent jobs goes into `job_status` (omit `job_id`), so the four-tool contract, the
   installer's tool check and Codex per-tool approvals stay as they are.
7. `wait_seconds`, the submit lock change (check, snapshot, recheck under the lock, discard
   the losing staging copy) and `--prune` ship in the same release.
