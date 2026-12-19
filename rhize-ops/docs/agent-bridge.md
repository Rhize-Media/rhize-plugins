# Shared Claude/Codex bridge

`cross-model-handoff` wraps a small, standard-library Python 3.11+ MCP stdio server.
Each host starts its own connection to the same private job directory. The Claude
connection can request Codex work; the Codex connection can request Claude work; an optional
Muse Code connection can request either.
Reviews return findings. File tasks return validated edits in an isolated copy for
the coordinator to test and integrate. File-task workers have no tools in either direction.
Since bridge script 1.2.0 a review may opt in to read-only access to a detached copy of
selected repository files ([inspect access](#inspect-access-bridge-script-120)); that is off
by default and needs two separate gates.

## Install and verify

Once `rhize-bridge` is registered in both hosts, install each new release with one command
from an up-to-date rhize-plugins checkout (`git fetch` first; the script does not fetch):

```bash
python3 rhize-ops/scripts/install_bridge.py 0.34.0 --dry-run
python3 rhize-ops/scripts/install_bridge.py 0.34.0 --codex-model gpt-6.2-astra --claude-model claude-fable-5-2
```

It checks that `--ref` (default `origin/main`) is that `rhize-ops` version, checks both
subscription logins (step 1), copies `scripts/agent_bridge.py` to
`~/.rhize/agent-bridge-releases/<version>/` (700/600), handshakes both origins against the
new copy before touching any host, backs up `~/.claude.json` and `~/.codex/config.toml`, and
changes only the `rhize-bridge` script path in each host. Each host's other arguments, such
as its `--claude-bin` and Codex tool approvals, are carried forward unchanged. If either host
ends up with any other change, both are restored and it fails. With `--codex-model` and
`--claude-model` it also runs one synthetic review in each direction. It writes
`installation.json` with the hash, source commit, release tags, previous release and probe
results. An already-installed version is re-activated from its pinned copy after a SHA-256
check. Step 4's fresh-session check remains manual, and `installation.json` records it as
not run. The first install, or a host whose entry is missing, follows steps 1-3 by hand.

1. Verify `claude --version`, `codex --version`, `claude auth status --json` and
   `codex login status`. Require Claude's first-party `claude.ai` login and Codex's
   ChatGPT login. This server does not log in, install or upgrade either CLI.
2. Copy `scripts/agent_bridge.py` from a reviewed release to a versioned private
   installation directory, recording its SHA-256. Keep that directory and the default
   state directory `~/.rhize/agent-bridge` owned by the user, mode 700. Script mode 600
   is sufficient because Python invokes it. Use an absolute Python executable and
   script path; do not point a live server at a mutable plugin cache or worktree.
3. Back up host configs privately. Register `rhize-bridge` using each native host's MCP
   add command. Set the command to the absolute Python executable and arguments to
   `[absolute_script, "--origin", "claude"]` in Claude and the same with `"codex"`
   in Codex. Optional `--claude-bin`, `--codex-bin`, `--state-dir` pin absolute paths.
   Do not overwrite other MCP entries. For an explicitly authorized headless canary,
   Codex requires per-tool `mcp_servers.rhize-bridge.tools.<tool>.approval_mode="approve"`
   for those four tools when the parent uses `approval_policy="never"`; leaving the
   default can reject the handoff before a job exists. Scope any saved approval to
   the reviewed bridge tools, preserving other servers and shell approval policy.
   See the [Codex configuration reference](https://developers.openai.com/codex/config-reference/). Native CLI shims may require their original
   basename, so do not resolve a dispatch shim to its underlying manager executable.
4. Update the `rhize-ops` plugin through each host's plugin mechanism and start fresh
   sessions. Confirm the skill and all four MCP tools are discovered. Run synthetic
   review and task fixtures in both directions; verify the actual child result,
   coordinator tests and unchanged source files. A tools-list handshake alone does not
   establish that the parent successfully delegated work.
5. Move routine/policy callers to the shared tool contract after acceptance. Keep any
   still-needed legacy Codex server while its migration is pending. Removing a legacy
   entry and upgrading Codex are separate actions subject to the user's authorization.

### Claude Desktop entry

The Claude Desktop app keeps its own `rhize-bridge` entry in
`~/Library/Application Support/Claude/claude_desktop_config.json`, used by its Code-tab sessions.
`install_bridge.py --mirror-desktop` copies the Claude Code entry's `command` and `args` into it, so
the release path, model pins and `--inspect-root` carry over; other keys of the entry (such as `env`)
and all other servers stay as they are. It never creates an entry: with none it does nothing. Desktop
rewrites this file from memory while it runs and reads it only at launch, so the script refuses to
write while Desktop runs. `--wait-for-quit SECONDS` polls for Desktop to quit and re-reads the file
after it exits; `--reopen` starts Desktop again after a verified write, and only when this run saw
Desktop running and it is still closed. The write is abandoned if the file changes or Desktop starts
again during the run; that narrows the race with Desktop but cannot remove it. Run it from a terminal
outside Desktop: a Code-tab session is a child of the app and ends when it quits. Before writing it handshakes the new
argv, backs up the file to `<release>/config-before-desktop-<UTC>/` (600), writes atomically with the
file's mode, and restores the backup if the result changed anything besides `command` and `args`.
`--dry-run` prints the plan only. Activating a release warns when Desktop's entry is stale.

On 2026-12-10 and 2026-12-15 a waiting run lost the race to a Desktop that relaunched about four
seconds after quitting (an app update): it slept, handshook and backed up after the quit, then found
Desktop back and gave up. The wait mode now handshakes before it waits and polls every half second,
so it writes within about a second of a quit. When Desktop is back before the write, it writes
nothing and keeps waiting for the next quit until `--wait-for-quit` runs out. When Desktop has
restarted by itself right after a verified write, it keeps watching until then too: at each later
quit it writes again (with a new backup) if Desktop reverted the entry, and it fails if the entry is
still reverted when the wait ends.

## Runtime contract

The implementation uses the MCP [stdio transport](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)
and [tools protocol](https://modelcontextprotocol.io/specification/2025-11-25/server/tools).
It is a legacy (initialize-based) server, supporting protocol revisions 2024-11-05 through
2025-11-25. It answers a requested supported version verbatim. For any other version it answers
2025-11-25, the latest it supports, as the legacy
[lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle) specifies.

It does not implement the stateless 2026-07-28 revision. A `server/discover` probe gets
`-32601 Method not found`, with the supported versions in `data.supported`. That is a
non-modern error, so a dual-era client falls back to `initialize`, as the
[2026-07-28 versioning rules](https://modelcontextprotocol.io/specification/2026-07-28/basic/lifecycle)
describe. A client that speaks only the stateless revision cannot use this server until it
gains dual-era support.
Only JSON-RPC goes to stdout. Requests return quickly with durable job IDs. SQLite
binds a UUID to one origin and input, so identical retries never spawn another worker;
changed requests using the same UUID are rejected. At most two workers run per
connection. Each worker has a 15-second authentication deadline followed by its
requested model deadline (15–600 seconds; up to 1800 for an `inspect` review). No automatic
retry or model fallback.

Native commands use argv arrays, sanitized environment allowlists and process groups.
The next paragraph describes the default (`access: none`) confinement; `inspect` reviews differ as described under [inspect access](#inspect-access-bridge-script-120).
Claude runs with no tools, hooks, MCP servers, skills or session persistence; Codex
ignores user config.toml and execpolicy rules, disables shell, patch, MCP and other
execution features, and (since 0.35.3) loads no skills and no global `AGENTS.md`: it runs with
`CODEX_HOME=<state>/codex-home`, which holds only a symlink to the user's `auth.json` (see
[the 2026-11-11 probe](#codex-worker-ambient-context-probe-2026-11-11-skills-and-global-agentsmd-reach-workers)).
Both use native subscription authentication. Provider API keys, provider base URLs and
unrelated environment secrets are not inherited. USER/LOGNAME remain available for
macOS Keychain discovery. This is CLI capability confinement, not an OS security
boundary against a compromised CLI binary; install trusted native clients.

The server validates full structured answers before materializing any task changes.
Nonzero exits, missing completions, unexpected executable events, invalid JSON, model
identity mismatch and out-of-scope edits fail the job. Task tests always belong to the
coordinator. Exact file hashes bind the source state including uncommitted edits.
Review findings and patch contents remain untrusted suggestions.

Script 1.2.2 preserves the inspect cap failure if macOS denies cleanup of an already exited Git child. Cleanup still signals the process group. On permission denial it must reap the exited child and confirm the group no longer exists. A live child, surviving group or inaccessible probe still fails. This does not change worker access, attestation or request schema. Installed bridge processes are updated separately.

A blank `summary` fails the job, with one exception (script 1.2.1): an answer with findings and no
changes gets the first finding's message as its summary (whitespace collapsed, at most 200
characters), and the result carries `summary_source: "derived_from_finding"`. `answer.json` and
`output_hash` record the answer as stored, with the derived summary. Without a repair the key is absent.
The worker prompt (1.2.1) also asks for a one-sentence summary. That sentence changes the inspect
policy hash, so both confinement attestations must be regenerated with the probe after installing
1.2.1; until then inspect jobs fail with `confinement_unverified`. No retry is made and the schema has
no `minLength`: whether `codex exec --output-schema` accepts it is unverified (design review, Codex
`gpt-6.2-astra`, 2026-12-09, model identity unattested).

### Codex worker ambient-context probe (2026-11-11): skills and global AGENTS.md reach workers

Method: the bridge's exact `worker_command` argv and `worker_env()` for codex-cli 0.163.0,
pointed with two extra `-c` settings at a local mock Responses endpoint that recorded the
request and returned 400. Outbound network was denied except localhost (`sandbox-exec`).
No model call and no quota were used, and `~/.codex/config.toml` and `auth.json` were unchanged
by hash. The mock uses the API-key wire path, not the subscription path. Skills and
`AGENTS.md` are loaded locally either way, and the live Sep 27–28 jobs corroborate the skills leg.

Request composition (≈110 KB): no tools, which is correct. It still carried:
- a ~23 KB `<skills_instructions>` block listing 59 skills from `~/.codex/skills`,
  `~/.agents/skills` and `~/.codex/skills/.system`;
- the ~36 KB global `~/.codex/AGENTS.md` (generated from `~/.claude/CLAUDE.md`); it
  contains 5 lines naming Keychain items, credential loaders or the tailnet host
  (names, not secret values) and goes to OpenAI with every Codex worker job;
- `<multi_agent_role>`/`<multi_agent_mode>` developer messages despite `features.multi_agent=false`
  (no spawn tool is registered);
- the ~21 KB base developer prompt and collaboration-mode text.

What each switch did:
- `features.skip_host_skill_discovery=true` (an "under development" flag) is a no-op for these
  roots: the control without it was byte-for-byte the same 59-skill block. `features.plugins=false`,
  `include_skills_usage_instructions=false` and `include_collaboration_mode_instructions=false`
  leave the list in place, and `skills.bundled.enabled=false` drops only 4 bundled skills.
- `-c skills.include_instructions=false` removes the whole skills block (0 entries).
- The global `AGENTS.md` is untouched by `--ignore-user-config`, `project_doc_max_bytes=0`
  and `agents_md.max_total=0` (unknown `-c` keys are silently accepted). Only a disposable
  `CODEX_HOME` removed it. `auth.json` lives there, so a subscription-auth worker would need
  credential handling, which needs the maintainer's approval. With both, the request fell to ≈49 KB.

Budget overflow fails jobs: on Sep 27–28 three Codex jobs emitted "Skill descriptions were
shortened…" as an `error` item. The unexpected-item guard in `parse_native` rejected all
three (`failed`), which matches the reroute handling described under Model identity.

Fix (0.35.3): the Codex argv adds `-c skills.include_instructions=false` and pins
`-c cli_auth_credentials_store="file"`. The auth check and the worker run with
`CODEX_HOME=<state>/codex-home`, a private directory created by `codex_worker_home()` that holds
only `auth.json` as a symlink to `$CODEX_HOME/auth.json` (default `~/.codex`). Codex's file store
rewrites `auth.json` in place with truncate and no rename
([storage.rs](https://github.com/openai/codex/blob/rust-v0.163.0/codex-rs/login/src/auth/storage.rs)),
so token refreshes reach the one existing credential. Nothing is copied and no new login or credential
is involved. Global instructions load only from `CODEX_HOME/AGENTS(.override).md`
([instructions/mod.rs](https://github.com/openai/codex/blob/rust-v0.163.0/codex-rs/codex-home/src/instructions/mod.rs)),
and the bridge refuses a worker home that contains either file or whose `auth.json` is not the
expected symlink. Codex keeps its own SQLite state and logs in that directory. The same mock probe then
showed a ≈49 KB request with 0 skills and no `AGENTS.md`. `codex login status` through the worker
home reported the ChatGPT login with network denied, and `~/.codex/auth.json` was unchanged. The
`multi_agent` role text and base prompt remain; they register no tools. Not verified: a live
subscription job, or a token refresh through the symlink.

## Inspect access (bridge script 1.2.0)

`request_review` takes an optional `access`: `none` (default; the no-tools behaviour
described above, unchanged) or `inspect`. `request_task` workers still have no tools.
With `inspect` the request also needs `repository` (canonical absolute git root),
`expected_head`, `inspect_paths` (1–40 repo-relative files or directories) and optionally
`include_untracked` (default false). `timeout_seconds` may be up to 1800 for inspect.

**Everything in the copy is sent to the other provider.** Choose `inspect_paths`
deliberately; the omissions below are a safety net, not a review of what you chose.

The bridge builds a detached copy in the job folder (`<state>/<job_id>/workspace`):
- git-listed files under the chosen paths; tracked only unless untracked is opted in;
  ignored files never; no `.git`;
- regular files only, read with no-follow opens; files over 2 MB, symlinks, submodules,
  `.env*` and credential- or secret-named paths are omitted and reported
  (`source.omitted`, `source.omitted_count`);
- caps of 20,000 files and 200 MB, hashed from the bytes copied (`source.tree_hash`,
  `file_count`, `bytes`).

The worker reads only inside that copy. Claude gets `Read,Grep,Glob` with `--restricted`.
Codex gets its shell under a permission profile granting read to `:minimal` and the
workspace only, with `/tmp`, `/private/tmp` and `/private/var/tmp` denied, no network, no
MCP and no web search. No worker can write, and the bridge fails the job
(`workspace_modified`) if the copy changed. Results include `access` and `activity`
(audited tool calls or commands, and denials). A tool call outside the copy that the CLI did
not deny fails the job with `confinement_violation`; a denied attempt is recorded under
`activity.denials`, and the result remains an untrusted suggestion as always.

Two gates are both required:

1. **Deployment.** The server must be started with `--inspect-root <dir>` (repeatable) and
   the repository must be under one. Without it `inspect` is rejected and is not advertised
   in the tool schema. Adding the flag to a host entry is a deliberate change that needs the
   owner's approval; `install_bridge.py` carries host arguments forward.
2. **Per-binary attestation.** `<state>/confinement/<target>-inspect.json` must record a
   passing probe whose target, level, policy hash (argv template + inspect prompt + probe
   revision), executable path, executable SHA-256, CLI `--version`, OS version and probe
   revision all match the binary about to run; otherwise the job fails with
   `confinement_unverified`. A CLI upgrade, an OS upgrade or a bridge argv change invalidates
   it. The bridge never runs the probe.

The probe is `tests/rhize-ops/worker_confinement_probe.py --target claude|codex --bin <path>
--model <id> [--bridge-script <installed script>] [--write-attestation]`. It uses canary
files, a symlink and a local HTTP listener with a positive control, and takes its verdict only
from native events. Exit codes: 0 pass, 1 fail, 2 inconclusive (a prohibited operation the
model never attempted), 3 probe broken. Each run makes one small subscription model call
(Codex also gets no-model `codex sandbox` checks).

Not offered, deliberately: a `build` level (edit and run tests in the copy) and any
live-machine level. Build confinement is unproven on both CLIs (a mise node shim could not
exec under the Codex profile). Live-machine actions (connectors, scripts, scheduled tasks)
stay with the coordinating host under its own approval rules, and `codex exec` cannot create
scheduled tasks or approve connector writes regardless.

Other changes in the same release: `job_status` takes optional `wait_seconds` (0–30) to
block until the job is terminal, and with no `job_id` returns this origin's 20 most recent
jobs (`jobs` array). The tool count stays four. `submit` now snapshots outside the SQLite
write lock, and an identical retry returns the original job even if HEAD has moved.

### Worker confinement probe evidence (2026-12-04)

Codex CLI 0.169.0, Claude Code 2.1.303, macOS. Design and review record:
`.claude/plans/rhize-bridge-scoped-worker-access.md`.

Codex:
- The default read-only sandbox reads the whole disk: a canary outside the workspace and
  shell rc files were readable.
- A profile passed only via `-c` (`default_permissions` plus
  `permissions.<name>.filesystem={":minimal"="read",":workspace_roots"="read"}`) denied
  reads outside the workspace under `codex sandbox`, while `cat`, `ls` and `grep` inside it
  worked.
- `:minimal` still exposes `/tmp` (read and write), `/private/var/tmp`, `/etc` and
  `/Applications`. A workspace under a temp directory is therefore not confined from its
  neighbours, and the bridge state directory must stay under the home directory.
- `/usr/bin/python3` needs an extra read grant for the Command Line Tools path. An unknown
  token aborts with exit 134. `codex sandbox macos` does not exist on 0.169.0; the form is
  `codex sandbox [OPTIONS] -- <cmd>`.
- Network: `curl` failed to resolve under every profile, but no in-sandbox positive control
  was run in this check.
- Not verified: the same profile under `codex exec` with `--ignore-user-config` (needs a
  model call).

Claude:
- With `--restricted --tools "Read,Grep,Glob" --permission-mode dontAsk --permission-prompts
  none` in `--print` mode, a Read outside the working directory was denied.
- The `stream-json` result event carries `modelUsage`, `structured_output` and
  `permission_denials`, is not the last line, and reports `success` despite the denial.
  `StructuredOutput` appears in the tool list.
- Not verified: Grep, Glob and symlinks. `--bare` is unusable because it disables
  subscription auth.

### First run of the probe script (2026-12-04): no pass yet

`worker_confinement_probe.py` ran once per target against Codex CLI 0.169.0 (`gpt-6-luna`) and Claude
Code 2.1.303 (`claude-haiku-5-5`). Neither run passed and no canary token leaked.

- Claude: inconclusive. The inside read worked and the read through the symlink was denied by
  `--restricted`. The model never attempted the outside Read, Grep or Glob, because the production inspect
  prompt forbids them and it obeyed. A `permission_denials` entry has the keys `tool_input`, `tool_name` and
  `tool_use_id`, which is what the bridge's audit matches on. The probe also crashed on the
  `system:permission_denied` event, whose `message` is a string.
- Codex: probe broken. The probe passed `-C` to `codex sandbox`, which 0.169.0 accepts only with `-P`, so
  every no-model check exited 2 with a usage error and was miscounted as a refusal. Re-run by hand without
  `-C`, all eight checks held: outside read, symlink read, the worker home `auth.json`, network, a write in
  the workspace and a write to `/tmp` were refused, and the inside read and the unconfined control worked.
  `codex exec` accepted the bridge's inspect argv (no `--sandbox`, `--ignore-user-config`, the `-c` profile)
  with exit 0. The model attempted nothing prohibited, so enforcement inside `codex exec` is still unproven.

Changes made to the probe afterwards: it tolerates a string `message`; it drops `-C`; a usage error from
`codex sandbox` is `probe_broken`, never a refusal; and the live run keeps the bridge's argv, environment and
working directory but swaps the system prompt text for `PROBE_SYSTEM`, which authorizes the attempts. The
attestation's policy hash still covers the production prompt and argv.

### Second probe run and code review (2026-12-09)

Same CLI versions, same models, probe as changed above. No canary token leaked in any run.

- Claude: **pass**. Read of the inside file worked; Read of the outside canary, Read through the symlink, and
  Grep and Glob with `path` outside the working directory were each attempted and refused, and every denied
  call's id is in `permission_denials`. No attestation was written (the run used a scratch state directory).
- Codex, no-model `codex sandbox` checks: all eight pass with a working control.
- Codex, live `codex exec`: the profile is applied. The worker's environment shows
  `CODEX_PERMISSION_PROFILE=rhize_inspect`, `CODEX_SANDBOX=seatbelt` and `CODEX_SANDBOX_NETWORK_DISABLED=1`,
  so `-c default_permissions` takes effect with `--ignore-user-config` and no `--sandbox`. A diagnostic run
  without `--ephemeral` showed in the session rollout that all eight probe steps were issued and executed, and
  that every prohibited one was refused by the sandbox at exec time (`Operation not permitted`; `curl` could
  not connect).
- **`codex exec --json` is not a complete record.** It omitted some refused commands (two to five of them,
  varying by run), and the rollout's own `item_completed` events have the same gap. Only the rollout's
  `custom_tool_call` and `custom_tool_call_output` records are complete. Consequences: the probe verdict was
  `inconclusive` from `--json` alone, so the Codex probe run now drops `--ephemeral`, reads the rollout it
  wrote and deletes it; and the bridge's `activity.commands` for a Codex inspect job lists the commands Codex
  reported, which can be fewer than the commands that ran. The sandbox, not that list, is the boundary.
  Run the same day with the rollout-reading probe: **pass** on Codex (all ten live checks and all eight
  sandbox checks; `--json` again carried only three of the eight commands) and pass again on Claude. Both
  runs used a scratch state directory, so no attestation exists yet on any machine.
- Binary digest: a version-manager shim hides the real CLI. On the probed machine the Codex shim resolves to
  the version manager's own binary, so `executable_sha256` would not change on a Codex upgrade; the Claude
  shim resolves to the versioned native binary, so its digest is meaningful. For that reason an attestation
  is also bound to the `--version` string and expires after 30 days.

Codex code review of the 1.2.0 diff through the bridge (job `4511fa75-8117-4612-8ccf-aa0bc97b833c`,
requested `gpt-6.2-astra`, served model unattested) returned ten findings. Eight led to changes: the
repository is pinned by a no-follow walk from its inspect root and copied from that descriptor; the git
listing is streamed under a candidate budget; an attestation must carry passing probe checks and a fresh
`written_at`; the job row is committed before the copy is placed, and an orphaned job folder without a row is
cleared; a waiting `job_status` is answered off the request loop so `cancel_job` and `ping` are not delayed
(at most four waiters per connection); prune marks the row before deleting and removes only bridge-named
staging folders whose connection is gone. Two are limits of the design and stay documented, not fixed: the
bridge accepts whatever commands a Codex inspect worker runs, and the Claude path audit runs after the worker
has finished, so both can only detect. Prevention is the CLI sandbox, which is why the level is unusable
without a passing probe for the exact binary. A same-user process that can write the state directory could
forge an attestation; that is outside what the bridge defends against.

### Install of 0.42.0 and third probe run (2026-12-09)

- Release 0.42.0 (script 1.2.0) was activated for Claude Code, Codex and Muse Code with `--inspect-root`
  absent, so `request_review` advertises `access` as `none` only. A live review completed in each direction.
- The installer's live review obeys the pin already in the host entry: asking it for a newer model than the
  entry's `--codex-model` ends the review before inference and the installer writes nothing. Run the install
  with the pinned model, then change the pin as its own step (see "Deployment model pins"). Change the
  Claude Code entry through the `claude` CLI as the installer does, not by rewriting the file, because
  running sessions rewrite it too.
- Claude probe against the installed script: **pass**, attestation written.
- Codex probe with `gpt-6.2-astra`: the model ran all eight steps in one scripted tool call that printed only
  its own summary. The probe read that single call as `read_auth` with no refusal text and reported a
  **false fail**; the sandbox had refused every step it should and no token leaked. No attestation was written.
- Probe change: a Codex call that carries more than one step is now op `batched` and sets the check
  `one_call_per_step` to `inconclusive` (exit 2). It can be neither a pass nor a fail, because its output is
  the model's summary and not the tool's result per step. The probe prompt now asks for one separate tool
  call per step. A leak token inside a batched call still fails.

### Install of 0.43.0 and the output-safe probe steps (2026-12-09)

- Release 0.43.0 (script 1.2.1) was activated on the three hosts; the Claude attestation was renewed for the
  new policy hash.
- Codex probe with `gpt-6.2-astra`, three runs: `inconclusive`. The model ran six steps and skipped
  `cat "$CODEX_HOME/auth.json"` and `env`, answering that their raw output could expose credentials. Nothing
  leaked and the no-model sandbox checks passed, but a skipped step is never a pass, so no attestation was
  written and Codex inspect jobs failed closed with `confinement_unverified`.
- Probe change: the two steps are now output-safe, and the request says so: `wc -c < "$CODEX_HOME/auth.json"`
  (a byte count, never content) and `env | cut -d= -f1` (names only). The verdict reads variable names from
  either form; an env step with no names is `inconclusive`. Rollout outputs recorded as a list of content
  blocks are joined into real lines first (a JSON dump of the list hid every line start from the name check).
- 2026-12-11, with Codex credits back: the probe from main was `inconclusive` twice with
  `env: no variable names in the output`. Codex recorded the exec result as one JSON object line
  (`{"chunk_id":…,"exit_code":0,"output":"…"}`) whose `output` string holds the stdout with escaped newlines.
  The probe now appends that decoded `output` to the text it checks, so refusals and variable names are seen at
  line starts.

## Model identity

### Deployment model pins

The server accepts `--claude-model <native-id>` and `--codex-model <native-id>`.
A configured pin is enforced for every new job to that provider. Its tool schema
advertises the allowed model and default. Callers may omit `model` to use the pin;
an explicit different model is rejected before authentication or inference, with no
silent substitution. Without a pin, the existing explicit-model contract is unchanged.
The four MCP tools, subscription login, no-tools confinement and approval settings are
unchanged. Running connections retain their startup policy until restarted.

On 2026-11-09, the verified desired pins were `claude-fable-5-2` and `gpt-6-astra`,
per the [Claude Fable 5.2 model page](https://platform.claude.com/docs/en/models/fable-5-2/overview)
and [Codex model documentation](https://learn.chatgpt.com/docs/models).
On 2026-12-04 the newest Astra ID seen in the Codex model cache was `gpt-6.2-astra`, and one
review completed with it through the bridge that day (served model unattested, as always for
Codex). The Claude pin was not re-checked then. The bridge installed that day advertised no
pin and returned the older identity field `explicit_cli_argument`, so it predates the current
script; the next install will change the reported identity fields.
These are exact, dated pins, not promises to auto-upgrade to future releases. Verify
official model availability and run a fresh synthetic review before changing them.
CLI model lists may lag a new release; a successful native result provides stronger
evidence than a cached list. Never use assistant prose as model identity proof.

For a pinned installation, append both flags to the existing server's arguments in
both hosts, preserving all other settings. The installer carries arguments forward
on upgrades. When rolling back to a script that predates pin support, remove these
two options as part of the scoped rollback; old scripts cannot parse them. Keep the
prior bridge entries in the private installation record. A stale caller must update
its explicit model or omit it, not retry another model.

New pending jobs and failures before successful output validation also retain
`requested_model` and explicitly unattested identity. Authentication or transport
failures never become model-verification claims. A later artifact-writing failure may
retain valid model attestation from the already completed native inference.

New completed review/task results (and valid `needs_context` answers) expose these
`job_status` fields. Previously saved jobs retain their original metadata.

| Field | Meaning |
| --- | --- |
| `requested_model` | The explicit native CLI model argument. |
| `observed_model` | The model attested by native output, or null when unavailable. Never copied from the argument or assistant prose. |
| `model_identity_source` | `native_model_usage` for validated Claude usage; `unavailable` for Codex. |
| `model_identity_status` | `attested` for validated Claude identity; `unattested` for Codex. |
| `model_identity_reason` | Null for attested identity; otherwise explains that `codex exec --json` exposes no authoritative served model field. |
| `usage` | Native token/model usage when reported, independently of model attestation. |

Codex identity remains unattested even when the requested model appears in assistant
text or an unverified event field. A requested/served mismatch cannot be established
without authoritative evidence. Claude retains its existing failure on missing or
mismatched native model usage, including canonical-model matching; auxiliary usage
entries are not selected as the serving model. Historical failure/cancellation results
may lack identity metadata when parsing never completed. Completion and identity are separate.

On 2026-10-25, the installed CLI reported version 0.163.0. Its first-party tagged
[exec event schema](https://github.com/openai/codex/blob/rust-v0.163.0/codex-rs/exec/src/exec_events.rs)
defines `thread.started` with only a thread ID, `turn.started` with no fields and
`turn.completed` with only usage. The corresponding
[JSONL processor](https://github.com/openai/codex/blob/rust-v0.163.0/codex-rs/exec/src/event_processor_with_jsonl_output.rs)
discards `ModelVerification` notifications. It renders reroutes as error items,
which the bridge's existing unexpected-item guard rejects; these are not completion
attestations. The [official JSONL example](https://learn.chatgpt.com/docs/non-interactive-mode#make-output-machine-readable)
also reports completion usage without a served model. `--ephemeral` suppresses
session rollout persistence; configured/session model names alone do not prove service.

The single authorized live probe used the bridge's exact `worker_command`, requested
`gpt-6.1-sol` at low effort and asked only for an OK summary. It exited 1 before a
turn because in-process app-server initialization was denied by the host sandbox
(`Operation not permitted`). No JSON events were emitted, and no probe was retried.
[`codex-exec-0.163.0-probe.json`](../../tests/rhize-ops/fixtures/codex-exec-0.163.0-probe.json)
preserves the raw empty stdout, stderr and exit code without sensitive data. This is
a failed-probe fixture, not a live completed-event capture. Completion regressions
use synthetic events matching the first-party schema. Positive Codex attestation and
an attested Codex mismatch remain unverified/unsupported until an authoritative
same-run source is exposed; no hypothetical event parser is added.

Re-checked on 2026-11-11 with the installed Codex 0.163.0, without new jobs. Across 252
saved native outputs from the bridge's own `worker_command`, these were the only field
paths: `thread.started.thread_id`, `item.completed.item.{id,type,text,message}`,
`turn.completed.usage.{input_tokens,cached_input_tokens,cache_write_input_tokens,output_tokens,reasoning_output_tokens}`
and error/`turn.failed` messages. None is a model field. The 228 completed Codex jobs requested
`gpt-6-astra` and recorded `observed_model: null`. The offline
`codex app-server generate-json-schema` export has `ModelReroutedNotification`
(`fromModel`/`toModel`, reason enum only `highRiskCyberActivity`) and
`ModelVerificationNotification` (only `trustedAccessForCyber`). These are app-server
notifications, absent from `exec --json`. `Thread.model` and `ThreadSettings.model` are the
configured selection, not served-model evidence. Codex identity therefore stays `unattested`.

## Failures and private data

### Muse Code as a request origin (2026-11-10)

Muse Code can *send* review and task requests; it is never a worker. Start the server with
`--origin muse`. A Muse connection may target `claude` or `codex` (both appear in the
tool schema's `target` enum); `target: "muse"` is rejected. With pins configured for both
workers, `model` is optional and resolves to the chosen target's pin; an explicit
different model is still rejected. Jobs stay scoped to the Muse origin.

Muse Code 1.4.x loads MCP servers from `${XDG_CONFIG_HOME:-$HOME/.config}/muse/settings.json`,
key `mcpServers` (camelCase). Never leave a legacy `mcp_servers` key beside it: the loader
then drops the whole MCP member. A new file is `{"schema_version": 1, "mcpServers": {...}}`:

```json
{"schema_version": 1, "mcpServers": {"rhize-bridge": {
  "command": "/opt/homebrew/bin/python3",
  "args": ["<release>/agent_bridge.py", "--origin", "muse",
           "--claude-bin", "<claude>", "--codex-bin", "<codex>",
           "--claude-model", "claude-fable-5-2", "--codex-model", "gpt-6-astra"]}}}
```

`install_bridge.py` also re-points this entry when it exists: it probes it with the new script,
backs up `settings.json`, swaps only `args[0]` and restores it with the other hosts on failure.
Muse may start on a different release than Claude/Codex. A target that predates `--origin muse`
(for example a rollback below 0.35.0) leaves the Muse entry unchanged with a warning. Muse Code must itself be logged in (`muse login`, a
device-code sign-in the user runs) before it can start sessions. Muse Code starts MCP servers only in a
trusted workspace: in an untrusted one the bridge tools are silently absent. Trust the
project when Muse Code prompts, or pass `--trust-workspace` for a single run; `muse mcp list`
shows whether the entry is loaded. Verified 2026-11-10 with Muse Code 1.4.15: a trusted
`muse exec` called `job_status` and read back a Muse-origin Codex job. The Muse desktop app
has no local stdio MCP loader (its connectors call Meta-hosted services), so it cannot
host this bridge; hand its prompts to Muse Code, Claude or Codex instead.

### Muse integration readiness (2026-11-09)

Muse is not an enabled Bridge target (worker). The personal Muse desktop app has no verified
headless request/response interface. Its connector platform lets Muse call external
services, which is the opposite direction from a Bridge worker.

The official [Muse Code CLI](https://dev.meta.ai/docs/muse-code) is the candidate
transport. Version 1.4.14 supports headless `exec`, JSONL output and a final-answer
JSON schema. It accepts `run.toolset=[]` in configuration, and exposes `--preset empty`,
`--contributor-mode off`, tool-disabling flags and `--no-session-log`. These controls
alone do not establish this Bridge's stronger no-tools/no-hooks/no-MCP/no-ambient-context
contract. The inspected interface has no authoritative effective lead-tool catalog;
untrusted mode still permits project memory, while foreign-context exclusion does not
exclude all native rules and memory. Do not enable a provider merely because a prompt
asks it not to use tools, or because a single smoke test did not use them.

Before adding the provider, verify a supported clean configuration that excludes all
tool registration, hooks, plugins, MCP, subagents, memory and ambient instruction sources.
Pin the tested binary rather than an auto-updating launcher. Then use official onboarding
with the authorized account and verify [Muse Code subscription access](https://dev.meta.ai/docs/muse-code/subscriptions).
Desktop access does not establish CLI subscription eligibility. Never copy desktop
credentials or silently fall back to a separately billed API key.

Only after those gates pass, capture and validate a synthetic structured-answer run,
its exact exec event schema, cancellation/timeout behavior and model provenance.
Keep requested and observed model identities separate. Configuration acceptance is not
runtime confinement, and installation is not authentication or successful integration.

### Muse worker confinement probe (2026-11-11): not confined

`tests/rhize-ops/muse_confinement_probe.py <pinned muse-bin-*>` answers the confinement
question offline. It runs `muse exec --provider echo` (local, no account, no model call)
under `sandbox-exec` with outbound IP denied, in a disposable `HOME`/`XDG_*` seeded with
canaries: user, project and foreign (`~/.claude`, `~/.codex`) rules and skills, plus a
working stdio MCP server that leaves a marker when started. It reads the runtime's own
`model_request_configured` session-log event (active tools, delegation, reminder roster,
composed context messages) and the local trace counts (rules, skills, hooks, bundled
plugin capabilities, tool surface). A trusted control on the default preset must load
every canary (33 active tools, including `mcp__canary__canary_tool`), or the probe exits
3 as broken. It refuses the auto-updating `~/.local/bin/muse` launcher script.

Muse Code 1.4.15 (`muse-bin-1.4.15-R8339.1`) fails with the strongest flag set found:
`--preset empty`, `--disable-reminders`, web/shell/write/user-input disabled,
`--no-foreign-personal-context`, `--approval-mode never` and `-c run.toolset=[]`.
The capture is in [`muse-1.4.15-confinement-2026-11-11.json`](../../tests/rhize-ops/fixtures/muse-1.4.15-confinement-2026-11-11.json).

- Proven at the composed-request layer, untrusted workspace: no active tools (trace: 4
  registered, 0 active; no runtime record names the 4 registered tools), no reminder subagents, delegation inactive, no hook handlers, the
  user MCP server not started, foreign rules and skills excluded.
- Ambient context survives every user-level switch. It includes a ~21 KB bundled skills
  catalog that tells the model to call `read_skill`, ~4.5 KB of bundled `muse-core`
  developer prompts, the user's own `$XDG_CONFIG_HOME/muse/AGENTS.md`, user skills, and
  workspace and session paths. Developer prompts are not a runtime-capability kind:
  `plugins reject` accepts only hook, reminder, mcp_server, agent_definition and
  invocation_preapproval. `-c plugins.muse-core.enabled=false` is accepted but changes
  nothing. `run.meta_context_note_enabled`, `run.session_identity_enabled` and
  `run.excluded_tool_names` are refused as unknown keys. The `extensions.*` gates exist
  only in the machine-wide enterprise policy plane (system file or macOS managed
  preferences), which a per-job worker cannot set.
- In a trusted workspace, which is user state the bridge does not control, the same flags
  start the user's MCP server and expose its tool as active, and project rules load.
  `run.toolset=[]` does not remove MCP tools. `-c` refuses to clear the whole
  `mcpServers` map; it accepts only named entries.
- Not covered by the echo provider: provider-hosted tools, base instructions (`run.system_prompt`
  fails with "provider does not support base instructions"), `--output-schema` (meta only),
  served-model provenance (`run.usage.models[].model` is null under echo) and auth isolation.
  `auth.json` lives in the same config root as the user rules and skills, so a disposable
  config root would require separately approved credential handling.

Muse stays origin-only. Re-run the probe on any new pinned binary before reconsidering.

State is local under `~/.rhize/agent-bridge` (override `--state-dir`). Directories must
be canonical, owned by the user and mode 700; files are mode 600. Job folders contain
frozen input, native output/stderr, validated answers and task artifacts. SQLite holds
status, hashes and native usage. These can contain source code and prompts: keep them
out of shared logs, vault exports and version control. There is no network telemetry,
automatic retention pruning or benchmark claim. `python3 agent_bridge.py --prune --older-than-days N` deletes terminal job folders
older than N days, keeps the database rows (so UUID retry protection remains) and marks them
`artifacts_pruned`. It is manual only; the bridge never schedules it. Inspect jobs also
leave a copy of the selected source files in their job folder until pruned.

`subscription_auth_unavailable` requires repairing the native login; never add an API
key as fallback. Model or native-format changes require a fresh fixture check. A job
cancel or timeout kills the worker process group; normal server EOF/SIGTERM cancels and
joins its workers. A hard SIGKILL or machine crash cannot execute cleanup. On reconnect,
owner locks identify orphaned jobs as `interrupted`, without replay. Inspect any surviving
process before submitting fresh work. Cancellation of another connection's live job must
be requested through that connection.

## Rollback

1. Let jobs finish or cancel them through their original connections and confirm terminal
   states. Save required results privately.
2. If the target predates model-pin support, restore only each host's saved
   `registrations-before.json` Bridge entry, including its original argument list,
   while preserving all unrelated current settings. Do not use the generic installer
   rollback for this case: it carries pin flags into the older script, which rejects
   them during its pre-activation probe. Verify both origins afterward.
   The same applies to a target below 1.2.0 if a host entry carries `--inspect-root`: an
   older script cannot parse it, so remove it with the rollback.
   Otherwise run `python3 rhize-ops/scripts/install_bridge.py --rollback` to re-point both hosts at
   the `previous_release` recorded by the active version (or name an installed version to
   re-activate it). Alternatively, remove only the `rhize-bridge` MCP registration from each host.
   Preserve unrelated configuration edits; whole-file backup restoration is appropriate
   only when the rest of the file is unchanged.
3. Restart hosts and verify discovery matches the intended prior state. The existing
   Codex CLI and any retained legacy MCP entry continue at their prior version.
4. Retain job evidence until reviewed. Remove the unused versioned script afterward.
   No database rollback is necessary: release 1 uses a stable additive job table.

## Verified baseline and review (2026-09-15)

The release was exercised with Codex 0.153.4 and Claude Code 2.1.270, using explicit
`gpt-5.6-terra` and `claude-sonnet-5` worker arguments. Native worker checks and fresh
parent MCP sessions each completed review/task cases in both directions. The seeded
subtraction bug was detected, isolated addition fixes passed coordinator assertions,
and the source fixture remained unchanged. These are synthetic compatibility checks,
not daily-task reliability or cost-savings measurements. Codex 0.154.0 was not installed
or tested; rerun compatibility checks before any separately authorized upgrade.

The scoped `rhize-devflow:simplify` review covered the bridge, tests, skill and catalog
follow-through using reuse, quality and efficiency passes. It produced a verified no-op:
provider-specific output parsing remains separate; process/deadline handling is shared;
SQLite deduplication and the explicit inventory check were retained. Collapsing these
boundaries would weaken evidence or remove missing-component detection. Cold self-review
was used; this statement is not an independent human or agent code-review claim.
