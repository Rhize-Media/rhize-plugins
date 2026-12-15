# rhize-devflow

## Routing scope

Test-evidence routing retains `evidence` and `testing`; generic `review` no longer contributes a declared match. Regression-test evidence instructions and explicit-name routing are unchanged. This precision candidate passed the static routing harness; prospective paired real-traffic evaluation must still check false fires and legitimate recall.

Keeps a change honest from the moment you start touching code to the moment it ships: plan the
impact, implement it, simplify, check, get it independently reviewed, and release — one enforced
workflow instead of separate ad hoc steps.

Rhize Media's engineering control-plane plugin. It makes Rhize engineering policy executable
and enforceable across the whole lifecycle of a change:

```text
impact-map → implement → simplify → check → review → release
```

Everything namespaces as `rhize-devflow:<skill>` and `/rhize-devflow:<command>`.

Optional [Ponytail integration](docs/ponytail-integration.md) adds the upstream full-mode
simplicity ladder during implementation and a complexity lens during simplify/review. Keep
Ponytail standalone; Dev Flow retains behavior-preservation, validation and release gates.

## Install

For the complete CodeGraph + semantic impact-map workflow, install both this plugin and
`rhize-context-manager`.

**Claude Code — first time on this machine (marketplace not yet configured):**

```text
/plugin marketplace add https://github.com/Rhize-Media/rhize-plugins
/plugin install rhize-devflow@rhize-plugins
/plugin install rhize-context-manager@rhize-plugins
```

**Claude Code — `rhize-plugins` marketplace already configured (the common case on a Rhize dev
machine):**

```bash
claude plugin install rhize-devflow@rhize-plugins
claude plugin install rhize-context-manager@rhize-plugins
```

**Claude Code — updating an existing install:**

Use the [automatic per-host update helper](docs/plugin-update-safety.md): the coordinator queues
reviewed versions. Codex stages native packages in isolation and publishes new version directories
without deleting old ones. Qualified idle conversations can continue on their original versions;
unknown/legacy lifecycle coverage and Claude retain the closed-host fallback. Apps can close
separately. Matching turn-end evidence, a quiet interval and publication lock protect the cutover.
Native hook trust remains owned by the host; source merge alone is not activation.
The installer preserves existing hook positions. Explicit reconciliation can replace an obsolete
unstarted queue while retaining its original receipt; active publication cannot be superseded.

**Codex:**

```bash
codex plugin marketplace add https://github.com/Rhize-Media/rhize-plugins
codex plugin add rhize-devflow@rhize-plugins
codex plugin add rhize-context-manager@rhize-plugins
```

Codex reaches the same canonical command bodies as Claude through `.codex-plugin/plugin.json`'s
`skills: "./skills/"` router — there is no separate Codex-specific workflow body to keep in sync.

Restart Claude/Codex after installing or updating so the refreshed skills, commands,
and compiled cross-plugin relationship are loaded. Do not append a local cachebuster suffix
(a throwaway branch ref, a `?v=` query string, a re-cloned temp path) to force a refresh for a
published release — resolve through the named `rhize-plugins` marketplace entry and the update
commands above.

### Cache/reinstall smoke test

Plugin caches only refresh on session start, so an update can silently fail to take effect until
you verify it. After any install or update:

1. Start a **fresh** Claude Code session (not a resumed one).
2. Confirm the `/rhize-devflow:` commands appear in the slash-command list (`impact-map`,
   `simplify`, `check`, `test-evidence`, `review`, `mutation-check`, `browser-qa`, `devflow-setup`, and the six
   deprecated adapters) —
   or run `claude plugin details rhize-devflow` for a non-interactive check of the installed
   component inventory.
3. Confirm the nine skills above (`simplify`, `test-evidence`, `completed-branch-promotion`,
   `dev-flow-foundations`, `data-mutation-consistency`,
   `error-lifecycle-management`, `sentry-instrumentation`, `sanity-development`,
   `chrome-devtools-mcp`) are discoverable in that session.
4. Start a **fresh** Codex session and confirm the same skills load from
   `.codex-plugin/plugin.json`'s `skills: "./skills/"` path.
5. Run `python3 "$CLAUDE_PLUGIN_ROOT/scripts/devflow.py" doctor` — it should report `HEALTHY`
   (informational findings are fine; anything else means the cache is stale or the install is
   incomplete).
6. If a command or skill is missing after an update, the installed plugin cache is likely pinned
   behind this repo — re-run `claude plugin marketplace update rhize-plugins` then
   `claude plugin update rhize-devflow`, then repeat steps 1–3 in a new session.

## Where your data lives

Every default is under your home directory, so Claude Code and Codex on the same machine use the same folders; nothing depends on the current directory. Nothing is created at install time. `XDG_DATA_HOME`, when set, moves only the folders marked so below. Full list across plugins: the [cross-plugin index](../START-HERE.md#where-your-data-lives); machine-readable: the [setup-artifacts inventory](../rhize-core/docs/setup-artifacts.md).

| Path | Override | Contents | Created by | Safe to delete? |
| --- | --- | --- | --- | --- |
| `~/.claude/rhize-devflow/refactor-gate/` | `RHIZE_REFACTOR_GATE_STATE_DIR` | Prepared impact-map state and reconcile records per workspace | `scripts/refactor_gate.py prepare` | Yes, between tasks; an in-flight prepare is lost |
| `~/.rhize/test-evidence/packets/`, `leases`, `receipts/` | `--output`, `--lease-root` (CLI only) | Test-evidence packets, run lease, sandbox receipts | `/rhize-devflow:test-evidence` (`scripts/test_evidence.py run`, `scripts/test_sandbox.py`) | Yes; old evidence is regenerated by the next run |
| `~/.local/share/rhize/plugin-updates/<host>/` | none | Update helper worker, `status.json`, staged inputs, doctor evidence | `scripts/plugin_updates.py install` | Only after removing the helper and its LaunchAgent |
| `~/Library/LaunchAgents/media.rhize.plugin-updates.<host>.plist` | none | macOS LaunchAgent that runs the update helper | `scripts/plugin_updates.py install` | Yes, after `launchctl bootout` |
| `~/.local/share/rhize/plugin-update-safety/` | `XDG_DATA_HOME` (base) | Per-session update-guard markers | update guard hook | Yes |
| `~/.local/share/rhize/typed-decisions/devflow-selection/` | `--receipt-root` (CLI only; `RHIZE_TYPED_DECISIONS_ROOT` does not move it) | Typed selection receipts (shared root owned by rhize-context-manager) | `scripts/typed_selection.py` | Yes; loses decision history |
| `<project>/.claude/error-patterns.local.md` | none | Per-project tenant notes (gitignored) | `/rhize-devflow:devflow-setup` | Yes; rerun the wizard |

## Optional static evidence

An explicitly supplied [Skylos report](docs/skylos-evidence.md) adds bounded, source-bound static
findings to `devflow.py evidence --skylos-report`. It requires a separately provisioned pinned
runtime and a working macOS sandbox. It is advisory, has no automatic hook or installation, and
never replaces tests or review. Unsupported execution is reported as unavailable.
On macOS, cleanup reaps an exited leader and retries its process group once; a persistent
signal denial still makes evidence unavailable.

## Product boundary

| Owner | Responsibility |
|---|---|
| **Rhize Dev Flow** (this plugin) | Change impact analysis, implementation validation, regression checks, production merge/release review, authorized completed-branch promotion, mutation and browser acceptance workflows. |
| **Rhize Context Manager** | Session state, context retrieval/compression, memory, checkpoints, context health, learning persistence — `/start`, `/done`, `/context-hygiene`, `/context-doctor`. |
| **Official/specialist plugins** | Platform API documentation and specialist analysis (Sentry, Sanity, browser, ECC). This plugin layers Rhize-specific conventions on top of them rather than re-shipping their docs. |

`rhize-context-manager`'s `/done` delegates code-change review to `/rhize-devflow:review` when
Dev Flow is installed and code changed this session; otherwise it runs a disclosed local
fallback checklist. See [rhize-context-manager's README](../rhize-context-manager/README.md) for
the session-lifecycle side of this boundary.

### Decision-accountability adapter

Dev Flow may map an already reviewed release, rollback, or completed-branch promotion into the
shared graph-memory decision proposal. Git/PR/deployment revisions, repository policy, evidence,
and approval remain authoritative; Dev Flow does not own a decision ledger or Neo4j/Jira client.
The adapter only calls the canonical
[typed decision contract](../rhize-context-manager/skills/graph-memory/references/typed-decision-adapters.md),
never deploys from a graph record, and preserves `unavailable` while the governed projection is off.

## Commands

### Canonical control-plane workflow

| Command | Stage | Purpose |
|---|---|---|
| `/rhize-devflow:impact-map` | 1 — map | Compact (≤500 words) CodeGraph-first executable contract paired with a semantic impact map; detailed examples and troubleshooting load on demand from [`docs/impact-map-reference.md`](docs/impact-map-reference.md). It verifies saved plans directly in the owning checkout and preserves deterministic `rg` fallback, preparation, and graph/diff/map reconciliation; one recent complete map carrying the active preparation ID is auto-prepared at the first source write if manual preparation is missed. |
| `/rhize-devflow:simplify` | post-implementation | Safely reduces duplication, accidental complexity, redundant React state/effects, and unnecessary work within the exact task diff. Uses a behavior-preservation candidate gate, validates applied changes, and treats a verified no-op as success. The command is a thin adapter over the canonical `simplify` skill so Claude and Codex share one contract. |
| `/rhize-devflow:check` | 2 — validate | Evidence-driven mid-implementation validation. Builds a deterministic evidence packet (`devflow.py evidence`), selects checks only from repository instructions and known-safe declared package scripts, runs focused tests then repository-mandated gates, returns `PASS` / `PASS_WITH_WARNINGS` / `BLOCKED`. Never executes shell text parsed from prose. |
| `/rhize-devflow:test-evidence` | pre-review evidence | Classifies behavior/artifact/structural contracts and validates state-bound packets. Explicitly selecting a pinned local Docker image enables isolated execution of a declared Python/Node test file or package-script oracle; no host execution or automatic image download. The pytest harness counts the selected items at collection completion; empty, skipped or errored runs stay unsupported. Package-script failures cannot establish a killed mutant, and unavailable isolation stays unsupported. |
| `/rhize-devflow:review` | 3 — gate | Read-only production merge/release gate. Resolves the exact base/head comparison range, builds a risk map from actual diff evidence (deployment, data, security, authorization, billing, migration, cache, external-write), routes only relevant specialists, requires an independent skeptical reviewer for non-trivial work, returns `PASS` / `FAIL_WITH_FIXABLE_GAPS` / `FAIL_REQUIRES_HUMAN`. Never commits, pushes, merges, or deploys. |
| `/rhize-devflow:mutation-check` | overlay | Read-only data-mutation consistency check — `PATH...` (scoped file(s)), `--all` (whole codebase), or `--fix-plan` (proposed changes only, never edits source). |
| `/rhize-devflow:browser-qa` | overlay | Scenario-driven browser acceptance check (functional path, console/network errors, accessibility smoke, responsive layout, performance on request) against whichever browser tool is actually connected. |
| `/rhize-devflow:doctor` | overlay | Read-only plugin/install health check — thin adapter over `scripts/devflow.py doctor`. Manifests, canonical commands, referenced assets, duplicate bodies, stale tokens, script/hook integrity, and capability dependencies, reported independently per capability. |
| `/rhize-devflow:devflow-setup` | setup | Interview-driven wizard for the per-machine `.claude/*.local.md` tenant-file convention. |

`check` and `review` never ship. The `completed-branch-promotion` skill performs the actual
push/PR/merge/deployment-verification sequence only after the user or an auto-push repository
policy authorizes it, and always remains subordinate to repository-specific release rules.

See [Doctor, evidence, and refactor-gate CLIs](#doctor-evidence-and-refactor-gate-clis) below
for the CLI `/rhize-devflow:doctor` wraps, and for the separate `evidence` subcommand
`check`/`review` use.

### Deprecated (2.12.0 compatibility window)

These are one-line adapters — `> **Deprecated:**` plus the canonical target — not duplicated
workflow bodies. They remain until Dev Flow 3.0.0 at the earliest; see the
[Migration table](#migration-table) for the full old→new mapping.

`/rhize-devflow:` browser-debug · browser-help · browser-perf · browser-test ·
mutation-analyze · mutation-fix

## Migration table

| Old command | Canonical replacement | Notes |
|---|---|---|
| `/rhize-context-manager:impact-map` | `/rhize-devflow:impact-map` | Canonical body moved to Dev Flow; the Context Manager command is now a deprecation adapter only. |
| `/rhize-devflow:mutation-analyze` | `/rhize-devflow:mutation-check --all` | Full-codebase mode of the consolidated command. |
| `/rhize-devflow:mutation-check <file>` | `/rhize-devflow:mutation-check <file>` | Same name; now the scoped mode of the consolidated command (no behavior change). |
| `/rhize-devflow:mutation-fix` | `/rhize-devflow:mutation-check --fix-plan` | `--add-todos`/`--apply` are gone — the consolidated command never writes to source. |
| `/rhize-devflow:browser-debug` | `/rhize-devflow:browser-qa` | Console/network scenario. |
| `/rhize-devflow:browser-help` | `/rhize-devflow:browser-qa` | Tool reference now lives in the `chrome-devtools-mcp` skill and the command's own scenario list. |
| `/rhize-devflow:browser-perf` | `/rhize-devflow:browser-qa` | Performance scenario (on request or when relevant, not run by default). |
| `/rhize-devflow:browser-test` | `/rhize-devflow:browser-qa` | Functional/responsive/accessibility scenarios. |
| *(new, no predecessor)* | `/rhize-devflow:check` | Mid-implementation evidence-driven validation. |
| Claude Code's built-in `/simplify` | `/rhize-devflow:simplify` | Additive Rhize/Codex adaptation: exact diff resolution, dirty-worktree protection, verified no-op results, React/Next.js checks, migration/external-contract safety, regression evidence, and explicit authority boundaries. |
| *(new, no predecessor)* | `/rhize-devflow:review` | Production merge/release gate — the executable successor to the retired `rhize-review` skill workflow (the repo-root compatibility adapter was removed in 2.20.0). |
| *(new, no predecessor)* | `/rhize-devflow:doctor` | Thin slash-command adapter over `scripts/devflow.py doctor` — plugin/install health. |

## Skills

<!-- SKILL-MAP:BEGIN -->
| Skill | Description | Topics |
| --- | --- | --- |
| `chrome-devtools-mcp` | DevTools-protocol mechanics reference for the `chrome-devtools` MCP server, used by `/rhize-devflow:browser-qa` when that server is the act… | automation, nextjs, observability, testing |
| `completed-branch-promotion` | Promote a completed feature or task branch through Rhize's repository-governed protected-branch workflow. | testing, vercel, workflow-patterns |
| `credential-access` | Use when authenticating a CLI or retrieving a stored credential, password, token, or API key from macOS Keychain. | automation, security |
| `data-mutation-consistency` | Enforce consistent data-mutation patterns across Next.js apps on Vercel with Supabase, Sanity, and Payload CMS — so cache tags, query keys,… | data-consistency, nextjs, sanity, sentry, supabase, vercel, workflow-patterns |
| `dev-flow-foundations` | Foundational workflow patterns for large-codebase development — CodeGraph-first structural discovery paired with semantic impact mapping, c… | project-planning, workflow-patterns |
| `error-lifecycle-management` | End-to-end production error lifecycle for Next.js/TypeScript on Vercel — triage, root-cause analysis, deployment correlation, and fix verif… | nextjs, observability, sentry, vercel, workflow-patterns |
| `frontend-development` | Selects frontend design and motion skills, preserves project authority, and connects implementation to browser acceptance. | frontend, ui, visual-design |
| `sanity-development` | Rhize-opinionated best practices for Sanity Studio config, schema design, GROQ queries, TypeGen, Portable Text, visual editing, page builde… | content-authoring, nextjs, sanity, sentry |
| `scroll-craft` | Plans and verifies original scroll-driven marketing and editorial experiences. | frontend, ui, visual-design |
| `sentry-instrumentation` | Rhize conventions for instrumenting Next.js/TypeScript code with Sentry — exception capture (captureException), custom performance spans (s… | nextjs, observability, sentry, workflow-patterns |
| `simplify` | Safely simplify recent or explicitly scoped code changes by consolidating duplicated policy, removing accidental complexity, and eliminatin… | nextjs, testing, workflow-patterns |
| `test-evidence` | Classify changed regression tests as behavior, artifact, or structural contracts and produce or validate fail-closed, state-bound evidence… | evidence, testing |
<!-- SKILL-MAP:END -->

Each of these ten packaged skills carries only Rhize-specific policy or convention, not
platform API reference — `sentry-instrumentation` and `sanity-development` explicitly defer to
the official `sentry:*`/`sanity:*` plugins for SDK setup and exhaustive API docs, and
`chrome-devtools-mcp` shrinks to DevTools-protocol mechanics for `/rhize-devflow:browser-qa`
rather than general browser automation guidance. `simplify` is an additive adaptation of Claude
Code's built-in command for one shared Claude/Codex contract. `completed-branch-promotion` is an
additive specialization of Superpowers' generic `finishing-a-development-branch`: the upstream
skill supplies worktree/branch-finishing mechanics, while the Rhize skill owns explicit
authorization, dev/main PR choreography, release gates, and exact deployment verification.
Superpowers is therefore required for this skill; a missing dependency stops before mutation.
`dev-flow-foundations` is the
reference layer behind `/rhize-devflow:impact-map`/`check`/`review` — not a command surface itself.

> The `skill-refinement` meta-skill moved to the `rhize-meta` plugin (2026-06-15), then on to the
> `@rhize/skill-forge` npm package as `skill-forge refine` (2026-07-20); external-skill vetting made
> the same npm-package move earlier the same day. The `rhize-meta` plugin is retired.

### `/rhize-devflow:devflow-setup` — local-tenant-file convention

Sets up the per-machine `.claude/*.local.md` tenant store for a client repo — see the
command's own doc (`commands/devflow-setup.md`) for what the convention is and how the setup
works. `rhize-devflow/.claude/error-patterns.local.md` is a filled-in example (not tracked in
this repo — gitignored, as the convention requires).

## Doctor, evidence, and refactor-gate CLIs

Stdlib-only, installed-root-safe (works identically from a source checkout and an installed
plugin cache):

```bash
python3 "$CLAUDE_PLUGIN_ROOT/scripts/devflow.py" doctor [--json] [--plugin-root PATH]
python3 "$CLAUDE_PLUGIN_ROOT/scripts/devflow.py" evidence [--json] [--repo PATH] [--base REF]
python3 "$CLAUDE_PLUGIN_ROOT/scripts/refactor_gate.py" status --workspace PATH [--json]
python3 "$CLAUDE_PLUGIN_ROOT/scripts/refactor_gate.py" hook-prompt [--activation-policy auto|required] [--task-kind KIND]
python3 "$CLAUDE_PLUGIN_ROOT/scripts/refactor_gate.py" prepare --workspace PATH --plan PATH --query TEXT
python3 "$CLAUDE_PLUGIN_ROOT/scripts/refactor_gate.py" reconcile --workspace PATH
python3 "$CLAUDE_PLUGIN_ROOT/scripts/refactor_gate.py" dismiss --workspace PATH --reason TEXT [--if-unedited]
```

CodeGraph, referenced throughout this section, is a separate CLI that pre-indexes a target
repository's code graph (symbols, callers, call paths) into a local `.codegraph/` directory for
fast structural lookups. It is optional: every command below queries it when a healthy index is
present and falls back to `rg` when it is absent, stale, or unhealthy — see each bullet for the
exact fallback behavior. See [`docs/codegraph-setup.md`](docs/codegraph-setup.md) for how to
install and initialize it in a client repo.

- **`doctor`** validates plugin health — manifests, canonical commands, referenced assets,
  duplicate command bodies, stale tokens, Python-script importability, hook syntax, and
  capability dependencies. Reports each capability independently (a missing Chrome DevTools MCP
  server degrades `browser-qa` only, not `check`/`review`). Read-only; run it from either the
  source checkout or an installed plugin cache. `/rhize-devflow:doctor` is a thin slash-command
  adapter over this same CLI invocation.
- **`evidence`** collects a deterministic Git/repo-state packet — base/head resolution, changed
  files, protected-file matches, detected package manager and declared package-script names/text,
  repository instruction-file presence, and existing-CodeGraph-index presence/health. `/check` and
  `/review` treat this output as facts, not permission: it never executes anything (no package
  script, no shell text parsed from prose) on its own. When the CodeGraph CLI is available, its
  read-only JSON status is authoritative for freshness; the older database-vs-tracked-file mtime
  comparison remains only as a compatibility fallback, so newer unsupported Markdown/JSON does
  not create a false-stale finding.
- **`refactor_gate.py`** is the stateful Claude/Codex enforcement runtime. Its installed hook uses
  `auto`, where the existing material-change selector creates pending workspace state. A trusted
  orchestrator can invoke `hook-prompt --activation-policy required --task-kind implementation`
  to require the workflow without rewriting issue-style task prose. A benchmark `off` arm omits
  the plugin entirely instead of adding an activation-policy bypass; the separately documented
  emergency operator bypass remains unchanged. `prepare`
  validates and hashes the semantic map, discovers
  nested Git roots, runs an existing healthy CodeGraph index (or records the `rg` fallback), and
  reads/hashes any component registry. `reconcile` repeats the same structural branch and refuses
  `OUT_OF_SYNC` changed files. Re-preparing after an impact-map correction preserves the original
  Git/dirty baseline, so already-written implementation cannot be silently blessed as pre-existing.
  Context-only updates are exempt: standard context Markdown filenames at any depth and prose
  under `.planning/`, `docs/`, `claudedocs/`, and the agent report folders `.claude/analyses/`
  and `.codex/analyses/`. Executable files and MDX in those directories,
  and mixed source/documentation changes, still require evidence. This rule is shared by write,
  reconciliation, and release checks. Receipts live under
  `~/.claude/rhize-devflow/refactor-gate/`, keyed by canonical workspace path, so both harnesses
  share them. The CLI never initializes CodeGraph or invents a registry. Reconciliation stays live
  for the remainder of the turn so a late source write invalidates it; the successful Stop boundary
  closes it as `completed`, preventing an old receipt from locking an unrelated future task. The
  Stop block for an unreconciled `implementation` applies only to the receipt's **owner sessions**:
  each session whose gated source write the hooks allowed is recorded as an owner (by the hook
  payload's `session_id`), and owners carry through a re-prepare. Another session working in the
  same checkout without writing, such as a read-only Q&A session, can end its turn. Write and
  release gates stay workspace-wide for every session. A Stop with no `session_id`, or a receipt
  with no recorded owner (older receipts, or `implementation` reached only through an `OUT_OF_SYNC`
  reconcile), still blocks. A later qualifying prompt always starts a fresh pending receipt. Each new receipt stores a prompt
  hash (never raw prompt text), activation policy/fixed reason code/task kind, plugin version, source commit
  when Git metadata is present, gate-source hash, per-handler invocation counts while the receipt
  is active, and append-only timestamped
  lifecycle events/verdicts. A workspace that resolves to the
  **filesystem root is never armed** — automatic arming and `prepare` both no-op there (`prepare`
  warns on stderr and still exits 0), and the workspace-containment lookup skips any root receipt
  it finds. A root receipt contains every path on the machine, so one written by a Projectless
  context would otherwise block writes, releases, and turn end in every unrelated repository.
  `status`/`dismiss --workspace /` still read such a file directly, so a stale one can be inspected
  and cleared.

`evidence --json`'s output contract is `schemas/devflow-evidence-v1.schema.json`
(`devflow-evidence-v1`); `doctor --json`'s shape is documented in the CLI module's own docstring
rather than a separate schema, since it describes plugin health rather than repository evidence.

Invoke the CLI directly, via `/rhize-devflow:doctor`, or through `/context-doctor`
(`rhize-context-manager`) if that plugin chains into it.

### Capability-scoped dependencies (`setup/manifest.json`)

All dependencies are optional at the plugin level; each is scoped to exactly the capability it
enables, so a missing tool degrades only that capability:

| Dependency | Capability | Missing → | Command/skill it gates |
|---|---|---|---|
| Sentry MCP server | `error-lifecycle` | Can't fetch issues/events/perf data | `error-lifecycle-management` |
| Vercel MCP server | `deploy-correlation` | Can't correlate an error with its causing deployment | `error-lifecycle-management` |
| GitHub MCP server | `commit-pr-correlation` | Can't identify the causing commit/PR or auto-file a ticket | `error-lifecycle-management` |
| Chrome DevTools MCP server | `browser-qa` | The `chrome-devtools-mcp` skill can't run at all (no documented non-MCP fallback for it specifically — `/rhize-devflow:browser-qa` itself degrades gracefully across whichever browser tool is connected) | `chrome-devtools-mcp`, one candidate for `/rhize-devflow:browser-qa` |
| CodeGraph CLI | `codegraph-index` | Structural lookups fall back to `rg`-based text search (see [`docs/codegraph-setup.md`](docs/codegraph-setup.md)) | `/rhize-devflow:impact-map`, `evidence`, `refactor_gate.py` |

Full purpose/degraded-behavior/replacement text for each entry lives in `setup/manifest.json`,
read by the `/rhize-core:setup` wizard (in the `rhize-core` plugin).

MCP-kind dependencies are detected across the repo-local `.mcp.json`, `~/.claude.json`
(top-level `mcpServers` plus the per-project entry for the inspected repo), and
`~/.codex/config.toml`'s `mcp_servers` table — see `/rhize-devflow:doctor`'s command doc for
the full source list, redaction rules, and the `DEVFLOW_MCP_CONFIG_PATHS` override. CLI-kind
dependencies (currently only CodeGraph) are detected with `shutil.which()` against the
manifest entry's declared `binary` — present/absent on `PATH`, nothing further to configure.

## Hooks

Claude Code and current Codex load the plugin's `hooks/hooks.json`. Codex additionally requires
review and trust of each current hook definition; installation alone does not activate it.
Restart running hosts after updates and verify actual hook results. Both hosts use the same
host-neutral script runners and receipt formats. See the official
[Codex hook contract](https://learn.chatgpt.com/docs/hooks) and
[Claude hook contract](https://code.claude.com/docs/en/hooks).

| Runtime | Event | Matcher | Tier | Behavior |
|--------|-------|---------|------|----------|
| `scripts/credential_guard.py` | PreToolUse | `*` | T4 (blocks) | Denies explicit Keychain Access GUI targets in executable/CUA requests; directs to the `credential-access` skill for private CLI handling. Code-mode orchestration passes through to guarded nested calls. Source edits and simple source reads remain allowed. |
| `scripts/refactor_gate.py hook-prompt` | UserPromptSubmit | — | T3 | Installed hook uses `auto` to classify explicit material implementation/refactor/simplification prompts. Trusted adapters may use per-invocation `required` with task kind `implementation`; no prompt rewrite or persistent bypass is needed. Review, audit, investigation, explicit read-only, non-code, and plan-only prompts remain ungated in `auto`. Only a person's prompt arms a receipt: a prompt made only of host envelopes (`<task-notification>` hand-backs from background tasks and subagents, `<system-reminder>`, `<system-note>`, `<local-command-*>`), or one that opens with the host's own hand-back notice in its exact wording, never does. A message from a peer session still arms, because it can carry a person's request. A launcher of an unattended run (`claude -p`, a scheduled job) sets `RHIZE_REFACTOR_GATE_AUTO_ARM=off` in its own environment so the launch prompt arms nothing; receipts that already exist stay enforced. See [Unattended runs](#unattended-runs). |
| `scripts/refactor_gate.py hook-write` | PreToolUse | `Edit\|Write\|MultiEdit\|NotebookEdit\|apply_patch` | T4 (blocks) | Allows plan/instruction artifacts, **config-only paths, and `claudedocs/` prose** but blocks source writes until `prepare`; invalidates reconciliation after later edits. A config-only write never advances a `prepared` receipt into `implementation`. While a receipt is `pending`, a git-ignored file that Git does not track (runtime output such as `output/`, caches) is exempt, as on the shell path; a tracked file stays gated whatever the ignore rules say (matched without regard to letter case), and so does an untracked file that is not ignored. Tracked and ignored are asked of the repositories the receipt recorded when it was armed, and only while they still hold the commit recorded then, so a `.git` planted below one, a swapped `.git` or a redirected work tree exempts nothing; a receipt with no recorded repository and a write of more than 64 paths get no exemption. Once a map is prepared nothing is exempted: every write is allowed and moves the receipt on as before, so a file that is force-added later still meets `reconcile`. A write that would put a gate switch setting (`RHIZE_REFACTOR_GATE*`) into Claude settings, a shell start-up or env file, or a plist is denied. |
| `scripts/refactor_gate.py hook-command` | PreToolUse | `Bash\|exec_command\|functions.exec` | T4 (blocks) | Applies the same source-write gate to patch text carried through Codex/functions.exec and to recognizable shell writes (redirects, `tee`, `sed -i`/`perl -i`, `cp`/`mv`, `git apply`/`patch`, and interpreter heredoc/`-c`/`-e` writes; `rtk`-prefixed forms included). A shell target counts when it is tracked, or is a new non-ignored code file inside the workspace; scratch, ignored and out-of-workspace paths pass. It then blocks commit, push, and merge until reconciliation. A command counts as one only when a commit, push, or merge would actually run: the command is parsed into its executable simple commands (top level, subshells, `$(…)`, backticks, process substitutions, substitutions inside double quotes and unquoted heredoc bodies, `sh -c`/`bash -c`/`eval` bodies, and `rtk`/`rtk proxy`/`env`/`command`/`timeout` prefixes). Text that only mentions a release — a `grep` pattern, an `echo`, a `gh pr create --body`, a document written through a heredoc — is ignored only when every command in the string is on a short list of commands that cannot run their arguments. Anything else (interpreter bodies, scripts, variables used as commands, `case`/functions/arithmetic, unterminated quotes or heredocs, writes into `.git`/hook paths, exec-affecting variables such as `PATH` or `GIT_*`) fails closed to the text match, which also catches `git -c … commit`, `git --no-pager push`, and `['git', 'commit']` argv lists. The block applies — **unless** the receipt is still `pending`/`prepared` (no gated source write has landed) and every dirty path in the targeted repo is config or planning; a clean tree under such a receipt is also allowed. The target repo is resolved from the command itself when unambiguous — a leading `cd <dir> &&`/`cd <dir>;`, `git -C <dir>`, or `--git-dir=`/`--work-tree=` — and falls back to the payload's own cwd for anything ambiguous (a shell variable/command substitution, more than one leading `cd`, a subshell, `pushd`) or that doesn't resolve to a real Git repo. A command whose only release is `git merge --ff-only` (verdict `fast-forward`; a plain `git fetch <remote>` may sit beside it) publishes no local work, so under a `pending`/`prepared` receipt it is held only by a modified or staged tracked file, never by untracked files; `--no-ff`, a message, a dynamic ref, or any unmodelled command beside it keeps it an ordinary merge. The gate's own CLI (`python3 <installed gate path> status|dismiss|reconcile|prepare …`) is read as data, so a dismissal reason may name a release. A command that would set a gate switch (`RHIZE_REFACTOR_GATE*`) is denied: an assignment, `export`, `env`, `declare` or `launchctl setenv` of the name (after quote removal, also inside `sh -c`/`eval` bodies), or a redirect, `tee` or copy of a setting into one of the files above. A command that only mentions a switch (a search, a commit message, documentation) passes. Shell writes use the same recorded-repository rule as native writes, so a `cd` into a planted repository exempts nothing. |
| `scripts/refactor_gate.py hook-command-post` | PostToolUse | `Bash\|exec_command\|functions.exec` | T3 (reports) | While a receipt is `pending`, compares the tree against the dirty snapshot taken when it was armed (plus the files of a `git commit` run by that same command) and reports, once per file, source the static check missed (scripts, `bash -c`, `npm run …`). It uses the same tracked-or-new-code-file rule, so logs and notes are not reported. It cannot undo the write: it records `unprepared_source_changes`, and `prepare` keeps the arm-time snapshot so `reconcile` requires those files in the map. |
| `scripts/refactor_gate.py hook-stop` | Stop | — | T4 (blocks) | Prevents completion before reconciliation for sessions that wrote under the receipt (or any session when identity or owners are missing); closes a reconciled receipt so it cannot contaminate a later task. |

The hook output prints the installed gate-script path. `/rhize-devflow:impact-map` provides the
exact `prepare`/`reconcile` commands. Missing CodeGraph or component-registry artifacts are not
errors: the receipt records the documented fallback. False positives are released with `dismiss
--reason "..."`; `RHIZE_REFACTOR_GATE=off` is the explicit operator emergency bypass.

### Unattended runs

The global ECC 2.2.3 learning observer uses a fixed non-interactive analysis
prompt containing coding examples. Automatic activation ignores only that
complete template in the canonical global observer data directory outside Git.
The worker must supply both launcher markers. Claude settings cannot supply
them. Extra instructions, different templates, repository work and explicitly
required checks follow the normal rules. Existing receipts stay enforced.
A new observer template needs its own review before it can qualify.

A headless or scheduled run has nobody to prepare or reconcile a map, so its launcher, not the
session, decides that the launch prompt arms nothing:

```bash
RHIZE_REFACTOR_GATE_AUTO_ARM=off claude -p "…"    # in the wrapper script or launchd plist
```

- Values `off`, `0`, `false` and `disabled` switch arming off for the `auto` policy. Every other
  hook is unchanged: a receipt an attended session left on the checkout still blocks source
  writes and releases, so the switch gives a running session nothing to skip.
- The gate ignores the switch, and says so, when any Claude settings file it can read
  (`settings.json`/`settings.local.json` in the config directory, the workspace or a parent)
  declares it under `env`. Set it in the launcher's environment only.
- The gate denies the plain ways a session could set or persist a gate switch: shell commands
  that assign or export one (`NAME=v cmd`, `export`, `env`, `declare`, `launchctl setenv`, also
  inside `sh -c`/`eval` bodies and substitutions), and shell or native writes of a setting into
  Claude settings (`.claude/settings*.json`, `.claude.json`), shell start-up and env files
  (`.zsh*`, `.zprofile`, `.bash*`, `.profile`, `.env*`, `.envrc`, `config.fish`,
  `environment.d/*.conf`) and plists. This is a best-effort guard against drift, not a sandbox:
  a hook cannot authenticate who set an environment variable, and values built at run time,
  interpreter bodies and launcher scripts of other names are not followed. Keep the launcher
  itself outside what a session is asked to edit.
- Before launching on a shared checkout, clear a stale receipt that has no edits:
  `refactor_gate.py dismiss --workspace <repo> --if-unedited --reason "<why>"`. It succeeds only
  for a `pending`/`prepared` receipt whose tree shows no source change since it was armed, exits 0
  when there is nothing to dismiss, and refuses otherwise. It also refuses when it cannot tell:
  a local commit no remote has, a stash made since arming, a repository or worktree created
  below the workspace afterwards, or index entries marked assume-unchanged or skip-worktree
  (so a sparse checkout always needs a plain `dismiss --reason`). A fast-forward to published
  commits is fine. It reads what Git reports, so it guards against accidents; it is not proof.

### Config-only exemption

Config-only changes are excluded from the write/commit enforcement above — a rename in
`pnpm-workspace.yaml` or a new `.npmrc` line should never need an impact map. A path counts
as "config" (`is_config_path()` in `refactor_gate.py`) when, in order:

1. **A code extension wins first.** If the file's extension is one of the recognized code
   extensions (`.js`, `.ts`, `.py`, `.sh`, `.rb`, `.go`, `.rs`, …), it stays gated even if the
   basename looks like a dotfile — `.eslintrc.js` is config-shaped but is executable code, so
   it is never exempt.
2. Otherwise, a recognized config extension (`.json`, `.yaml`, `.yml`, `.toml`, `.ini`,
   `.properties`, `.cfg`, `.conf`) is config.
3. Otherwise, a known config basename (`.npmrc`, `.nvmrc`, `.yarnrc`, `.gitignore`,
   `.gitattributes`, `.dockerignore`, `.prettierignore`, `.eslintignore`, `.editorconfig`,
   `yarn.lock`, `bun.lockb`, `Gemfile.lock`, `poetry.lock`, `Cargo.lock`) is config.
4. Otherwise, a basename starting with `.env` is config.

There is no generic "any dotfile is config" rule — only the explicit list above.

`.github/workflows/*.yml` falls under the YAML exemption here because workflow files are
separately guarded by `hooks/protect-files.sh` — that dependency is deliberate; this gate does
not need to double-guard a path another hook already blocks.

The exemption reaches three places: `hook-write` never blocks a config-only write and never
advances a `prepared` receipt into `implementation` for one; `hook-command` treats a
`pending`/`prepared` receipt as a false positive when every dirty path in the release
command's target repo is config or planning (including the vacuous case of a clean tree);
and `reconcile` never lets a config path force an `OUT_OF_SYNC` verdict, though it still
appears in the receipt's `changed_files` for the record. A material prompt about a config
change can still print the evidence-gate banner (`hook-prompt` is unchanged) — a prompt
can't know file scope ahead of time — but no config-only write or commit is actually blocked.

### Document exemption

Prose extensions (`.md`, `.markdown`, `.txt`, `.rst`) are exempt in `docs/`, `.planning/`,
`claudedocs/`, `.claude/analyses/` and `.codex/analyses/`, along with named context files
such as `README.md`, `GUIDE.md`, `AGENTS.md` and `STATE.md`. Executable files and MDX remain
gated even inside those documentation folders.

Ordinary `.md` and `.markdown` notes are also exempt anywhere under a directory containing
an `.obsidian/` folder, including new notes and subfolder workspaces. This detection uses
the actual filesystem, not a hardcoded vault name. The added vault exemption stops at hidden
runtime directories, embedded Git repositories (including worktrees), and plugin package roots;
`SKILL.md` is not a vault note. Existing context/config rules remain unchanged.

The shared classification applies to writes, reconciliation and pending/prepared release checks.
A patch mixing an Obsidian note with code still requires source evidence. A material prompt may
still activate the gate, but a note-only edit does not advance it into implementation.

Four heavier specialist guards still ship bundled under `hooks/` and remain **deliberately
opt-in** through `setup/manifest.json`:

| Script | Event | Matcher | Tier | Behavior |
|--------|-------|---------|------|----------|
| `data-mutation-consistency__mutation-detector.sh` | UserPromptSubmit | — | T3 | Suggests `/rhize-devflow:mutation-check` when the prompt combines a mutation/cache keyword with a bug/error keyword. |
| `data-mutation-consistency__prewrite-check.sh` | PreToolUse | `Write\|Edit` | T3 | Warns on Supabase mutations missing error handling/revalidation, `useMutation` calls missing `onError`/`onSettled`, or Payload collections missing `afterChange`/`afterDelete`. |
| `data-mutation-consistency__sentry-stale-data.sh` | UserPromptSubmit | — | T3 | Prints a stale-data investigation checklist on Sentry URLs or stale-data phrasing. |
| `protect-files.sh` | PreToolUse | `Edit\|Write\|MultiEdit\|NotebookEdit` | T4 (blocks) | Blocks edits to CI workflows/`.env*`/billing paths and leaked `NEXT_PUBLIC_*` secrets or client-side Supabase service-role keys. Local copy of the same gate the global `~/.claude/hooks/protect-files.sh` already runs for every session — wire this one in only for environments without that global hook installed. |

Full metadata (id, exact command, description) for the four opt-in hooks above lives in
**`setup/manifest.json`**, read by the `/rhize-core:setup` wizard (in the `rhize-core` plugin) so a
project can pick which guard hooks to wire in without hand-editing `.claude/settings.json`. The
manifest also declares the capability-scoped `dependencies` array documented above.

**Fleet setup:** `/rhize-core:setup` is what actually wires opt-in items and checks
`dependencies` for you — it requires the `rhize-core` plugin. Without it, wire an item
manually per the snippet in [rhize-core/README.md § Setup manifest
schema](../rhize-core/README.md#setup-manifest-schema).

## Lineage

The credential safeguard is Rhize policy over the existing OS CLI and child-process launcher;
it adds no credential store or dependency. It inspects explicit action text, not arbitrary
encoded code, opaque app handles, or tools that omit native hooks. Hook errors, disabled or
untrusted hooks, and specialized host paths can leave coverage unavailable. It is a guardrail
against the observed workflow mistake, not an OS security sandbox. The guard does not parse
all possible CLI secret-output patterns; the skill governs private credential consumption.
The skill also covers changing a credential name: list every reader first, repoint and verify them, and delete the old item only through a guarded delete command when one is installed.
Context Manager can separately select fixed credential CLI procedure guidance in its bounded
active policy. It never clears this deterministic GUI deny or grants execution authority.
The content/general research pilot remains observational; installed activation and native
interception must be verified separately.

Migrated from `~/dev-local/CLAUDE-SKILLS` (archived 2026-06). The `skill-refinement` meta-skill
was promoted to the `rhize-meta` plugin (2026-06-15), then, along with `rhize-meta`'s external-skill
vetting, moved on to the `@rhize/skill-forge` npm package (2026-07-20 — `skill-forge refine` /
`npx @rhize/skill-forge`). `rhize-meta` no longer exists in this marketplace. Session/context
engineering (the `context-engineering` skill and its `start`/`done`/`context-hygiene` commands)
moved to `rhize-context-manager` in the 2.5.0 command migration; `impact-map`'s canonical body
moved back here in this control-plane narrowing (`rhize-context-manager` keeps only a
deprecation adapter, see the [Migration table](#migration-table)).

## Compounding Persistence Layer

From the "self-improving agent system" pattern — no run is complete until it leaves the next run better prepared.

- **`agents/verifier.md`** — independent verifier, pinned to the capable-tier model at `high` effort as the final commit gate (read-only: Read/Bash/Glob/Grep). The effort pin keeps the gate from inheriting the session's effort level. `/rhize-devflow:review` routes to it for non-trivial work; `rhize-context-manager`'s `/done` delegates to `/rhize-devflow:review` before any commit. Verdicts PASS / FAIL_WITH_FIXABLE_GAPS / FAIL_REQUIRES_HUMAN. The maker never grades its own work.
- **STATE.md contract** — `/start` (rhize-context-manager) reads `STATE.md` (Verified facts · General rules · Open failures · Lessons learned · Last session) first; `/done` requires persisting at least one fact/failure/lesson back to it.
- **`hooks/protect-files.sh`** — OPT-IN PreToolUse gate; see the Hooks section above and `setup/manifest.json` for matcher, tier, and wiring details.
- **`templates/hookify/`** — warn-level hookify rules for Next.js/Sanity repos (stop-checks, sanity-schema hint, seo hint, pr-review-on-create). Copy the relevant ones into a repo's `.claude/` as `hookify.<name>.local.md`.
- **`templates/rules/openwolf.md`** — canonical OpenWolf protocol rule (previously copy-pasted per repo, had drifted). Copy into `.claude/rules/` ONLY in repos that have a `.wolf/` directory.

Dev Flow can optionally record local Laya multi-check shadow signals at impact-map, check, test-evidence, review and completion checkpoints. The [typed checkpoint contract](docs/typed-checkpoint.md) keeps all deterministic gates and release authority unchanged; no accuracy or task-benefit claim is established.

The [typed decision pilot](../docs/typed-decision-layer.md) additionally scores source-bound tool-risk and legal browser QA candidates through `scripts/typed_selection.py`. It cannot authorize an action or change a check, review, or release gate.

### Laya advise mode and check relaxation

`scripts/typed_checkpoint.py --mode advise` (`devflow-next-action`, critical) and `scripts/typed_selection.py --mode advise`
(`browser-qa-selection`) print an advisory line only after the baseline gate earns `advise` (shadow until then); both
have an `outcome --decision-id ID --chosen X` subcommand. `RHIZE_LAYA_DEVFLOW_SHADOW` is gone: the registry mode
decides. `scripts/check_plan.py plan|verify|outcome` is the deterministic S4 planner behind `/check` Phase 3a: it may
relax only routine `test-full`, `lint`, `browser-qa` and `mutation` checks on docs-only or UI/logic-free diffs, never
protected paths, deploy, publish, credentials, approvals, security review, required CI or the production-merge review,
and Laya only chooses between the full list and the deterministic relaxed list once it has earned `advise`. See [check relaxation](docs/check-relaxation.md), the
[typed checkpoint contract](docs/typed-checkpoint.md#advise-mode), the
[advise-everywhere plan](../docs/superpowers/specs/2026-10-16-laya-advise-everywhere-plan.md) and the [decision layer](../docs/typed-decision-layer.md).

## Local inference admission

The shared Python transport keeps immediate admission by default. Background development
research may opt into at most 2,000 ms of admission waiting inside its existing request
deadline. The local service must support that header; no request is retried. Native routing
and operational deadline benchmarks retain their existing budgets and default admission.
Waiting and unavailable responses do not establish model speed, acceptance or earned authority.

## Conditional frontend development

Project briefs override upstream house styles, media/motion quotas and inspector scores.
The coordinator rechecks these constraints after skill loading and leaves unsupported facts unresolved.
Current component claims need source evidence, and disclosure motion must preserve collapsed-content accessibility.

`rhize-devflow:frontend-development` selects the relevant installed skill families for design,
UI implementation, motion and visual review. Taste supplies direction, Designlang extracts a
supplied reference, React Bits supplies current component source, Transitions handles ordinary
CSS motion, GSAP handles justified choreography, Impeccable supplies craft review, Unslop fixes one AI-looking screen in nine passes and stops, and Playwright
CLI is one browser adapter. Upstream skills remain independently installed; read their actual
host-discovered files/names, respect disabled state, and do not infer native invocation from disk presence.

For a supplied reference animation, Reanimate measures the motion and verifies the reconstructed
copy in the project's existing stack. It is an optional global skill, not bundled plugin code.
Default to motion-only; exact visual matching also requires client rights to the reference assets.
Login-walled pages, YouTube and Loom require a supplied recording. Global setup must separately
verify Bun, ffmpeg/Chromium, and actual fresh-session invocation; report failures and fallbacks.

For an original scroll-led marketing or editorial experience, choose [Scrollcraft](skills/scroll-craft/SKILL.md)
through `frontend-development` or request the bundled skill by name. It plans the story and
verifies mobile, keyboard, reduced-motion and failed-media behavior using the existing app
and browser tools. It does not install the upstream engine, scripts or paid asset services.

Keep the existing design system and framework authoritative. Backend-only and mechanical
nonvisual changes skip this workflow. Substantive UI changes enter `review`'s UI risk category;
`browser-qa` observes affected states, screenshots, keyboard/focus and reduced-motion behavior.
Its output binds URL/build, viewport, action/state and observed result. Static detectors, local
performance traces and approved visual plans do not establish rendered-product or field acceptance.

`doctor` reports optional Designlang and Playwright CLI availability independently. The command's
frontend follow-up uses native skill discovery; CLI PATH checks do not prove enabled skills or
hook execution. See `evals/rhize-devflow/frontend_cases.json` in the source repository for the
manual cross-host case matrix; source contracts and native observations are separate evidence.

Native Node evidence uses an exact `node_test` file and a trusted test-summary driver. Optional
`snapshot_files` binds an explicit tracked dependency closure, including ancestor package metadata;
empty/skipped/incomplete tests remain unsupported. See [the evidence contract](docs/test-evidence.md).
