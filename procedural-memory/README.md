# procedural-memory

An agent that re-solves the same small problem from scratch every time — the same deploy guard,
the same data-conversion script, the same tagging routine — is slow and inconsistent. This plugin
lets Claude find and re-run a previously verified script from a shared registry instead of
recomposing it, with the registry's safety checks intact on what it's allowed to touch.

For scheduled procedures, compare the recalled writer with the reader's current completion rule. The shared skill and graph builder require evidence that the consumer recognizes the intended output and that drafts stay invisible.

Wraps the `rhize-skill` CLI from `Rhize-Media/procedural-memory` — a Git-backed registry of
proven, working code (skills and CLI-library functions) indexed by description in
Postgres + pgvector, so a task similar to one already solved re-executes the code that solved
it instead of an LLM recomposing the workflow from scratch. A separate Functionize skill uses
the same CLI to mine redacted CLI shapes and compile inert proposals without registering,
approving, promoting, verifying, or running them. This plugin is a thin client: it never
reimplements the runtime's provenance, trust-gating, digest-checking, verification, or proposal
compiler logic.

Distinct from claude-mem's session-search skills: those retrieve what happened in past
conversations; this plugin executes proven code that already solves a task.

The canonical skills and launcher contracts are shared by Claude Code and Codex. Claude Code
exposes the four registry slash commands and advisory hooks; both hosts discover the natural-language
`procedural-memory` and `functionize` skills with self-relative launchers. Codex does not claim
Claude's hook lifecycle. Unified memory may
consume procedural metadata only through the versioned, recall-only
`rhize-procedural-recall-v1` contract. Supported runtimes now expose offline `recall --json`; older or missing runtimes remain
unavailable. The metadata bridge never executes an artifact. It must not parse human CLI output, query registry tables
directly, or call `run` as a fallback; similarity never grants execution authority.

## Setup

### Graph workflow authoring and native execution

The shared `graph-workflow-builder` skill defines named finished criteria, authors and validates
reusable graphs, and includes bounded dynamic node creation in V1. It runs only when requested.
The separate runtime must expose `graph validate` and `graph workflow`; the skill launcher
refuses an older installation. Existing serial graphs keep their runner. See the
[skill](skills/graph-workflow-builder/SKILL.md) and its execution/evaluation references.

Execution uses subscription-native host workers and judges, one actual worktree per parallel
thread, immutable template permissions, durable attempt identities, checked integration and
final joins. Failed required work blocks dependents while useful independent work can finish
within budget. Private recovery state and aggregate telemetry stay separate; unavailable
tokens/backend model identity/overhead are reported honestly. No API fallback or new service.
Cross-domain fixtures and independent outcome oracles live in
[`evals/graph-workflow-builder`](../evals/graph-workflow-builder/README.md). Native qualification,
source tests and matched task-benefit evidence remain distinct. Source release alone does not
install the runtime, activate an artifact or grant its approval.

### Registry CLI

The `rhize-skill` CLI is not published to PyPI — it's a Rhize-internal registry you build from
source once:

```bash
cd ~/dev-local/RHIZE/procedural-memory   # or wherever you clone Rhize-Media/procedural-memory
python3 -m venv .venv
.venv/bin/pip install -e ".[test]"
.venv/bin/rhize-skill doctor              # confirms PATH, Postgres, pgvector, migrations, Keychain
```

This plugin never assumes that checkout lives at any particular path (see "How the CLI is
resolved" below) — `doctor`'s job is entirely the registry's own readiness, not this plugin's.

Registry commands talk to Postgres at the CLI's own default DSN
(`postgresql://<user>@localhost:5432/procedural_memory`) unless you pass `--dsn` through as an
extra argument. Functionize mining/generation stays outside the registry and does not use Postgres;
it reads the explicitly selected local history or candidate manifest and writes only to the selected
proposal/ledger path. No plugin-level configuration is needed beyond having a working `rhize-skill`
somewhere this plugin can find it.

## Where your data lives

Every default is under your home directory, so Claude Code and Codex on the same machine use the same folders; nothing depends on the current directory. Nothing is created at install time. Full list across plugins: the [cross-plugin index](../START-HERE.md#where-your-data-lives); machine-readable: the [setup-artifacts inventory](../rhize-core/docs/setup-artifacts.md).

| Path | Override | Contents | Created by | Safe to delete? |
| --- | --- | --- | --- | --- |
| `~/.claude/procedural-memory/candidate-queue.jsonl` | `PROCEDURAL_MEMORY_CANDIDATE_QUEUE` (Bash hook) | Promotion candidates noticed during sessions | PostToolUse and SessionEnd hooks | Yes; loses pending candidates |
| `~/.local/share/rhize/functionize/` | `RHIZE_FUNCTIONIZE_CAPTURE_DIR`; off with `RHIZE_FUNCTIONIZE_CAPTURE=0` | Bounded capture of repeated pipelines | functionize capture hook | Yes |
| `~/.rhize/procedural-memory/runs/` | none | Per-run records | `rhize-skill` runtime via the launcher | Yes |

The verified-artifact registry itself belongs to the external `rhize-skill` runtime; see its own documentation for its store.

## How the CLI is resolved (portability)

`rhize-plugins` is distributed to more than one machine; a hardcoded path to one person's
checkout would break everywhere else. Claude Code commands call
`scripts/rhize-skill-launcher.sh` through `${CLAUDE_PLUGIN_ROOT}`. The shared skill uses its
self-relative `scripts/procedural-memory.sh`, which resolves the installed plugin root and delegates
to that same launcher from either host. The launcher resolves the binary in order:

1. `RHIZE_SKILL_BIN` env var — an exact path to the `rhize-skill` executable.
2. `rhize-skill` on `PATH` (`command -v`) — the portable case for anyone who installed it
   normally (a venv/pipx install with its `bin/` on `PATH`).
3. `~/dev-local/RHIZE/procedural-memory/.venv/bin/rhize-skill` — a convenience default for this
   developer's own machine layout. Used only if that exact file exists and is executable; never
   assumed.
4. Neither found: **refuse loudly**, exit `78` (`EX_CONFIG`), naming exactly what was checked
   and how to fix it (`export RHIZE_SKILL_BIN=...`, or build the CLI per Setup above). This
   plugin never silently no-ops and never lets a missing CLI surface as a confusing downstream
   error — see `docs/mcp-secret-launcher.md` in this repo's root for the same pattern applied to
   MCP credential delivery, which this shim's resolution order mirrors.

It then runs a **version-compatibility check**: this plugin was built against a known minimum
`rhize-skill` version (`MIN_VERSION` in the script). Since the CLI has no `--version` flag, the
shim reads the installed package version via the interpreter that owns the resolved binary's
own install (`importlib.metadata.version("rhize-skill")` against the `python3`/`python` sibling
next to the resolved binary — true for both a venv and a pipx install). If the resolved CLI is
older than `MIN_VERSION`, the shim refuses and names both versions. If no sibling interpreter is
found (an install shape the shim doesn't recognize), it prints a warning and skips the check
rather than guessing — this degrades to "unchecked," never to a false pass.

The released runtime still reports package version `0.1.0` across older and newer command surfaces,
so semver alone cannot prove Functionize support. `skills/functionize/scripts/functionize.sh`
therefore probes the selected command's real `--help` interface before each call and refuses with
exit `78` if that exact command is unavailable. It exposes `mine`, `generate`, `review`, `recipes`,
`recipe-review`, and `recipe-status`; registry staging and execution verbs remain unreachable through
that launcher. The separate procedural-memory launcher adds a `recipe-stage` convenience alias with
the same command-support probe and preserves its existing raw CLI passthrough.

## Skills

<!-- SKILL-MAP:BEGIN -->
| Skill | Description | Topics |
| --- | --- | --- |
| `functionize` | Mine repeated CLI usage and multi-call procedures into redacted Functionize candidates, compile inert proposal bundles, inspect the recipe… | automation, functionize |
| `graph-workflow-builder` | Build or revise a reusable execution graph with explicit completion checks, bounded dynamic task expansion, and worktree-isolated parallel… | automation, workflow-patterns |
| `procedural-memory` | Execute a proven artifact from the procedural-memory registry instead of recomposing a task. | automation, workflow-patterns |
| `rhize-content-engine` | Select and follow the established RHIZE Content Engine for writing, combining, regenerating, or revising resource articles and website/blog… | content-authoring, workflow-patterns |
<!-- SKILL-MAP:END -->

### Functionize proposal boundary

Use the `functionize` skill for six proposal and review modes:

- `mine` → `rhize-skill functionize`: redact and aggregate repeated CLI shapes, optionally export
  or auto-compile candidates.
- `generate` → `rhize-skill functionize-generate`: compile one exported v2 manifest into an inert
  proposal bundle.
- `review` → `rhize-skill functionize-review`: validate and append a digest-bound human decision.
- `recipes` → `rhize-skill functionize-recipes`: rank the multi-step procedures agents repeat
  inside one Bash call or adjacent calls with `--cross-call`. Each recipe gets a risk class; credential, destructive, privileged,
  upload, remote, database and publish steps are refused. Export writes a bundle
  (`recipe.json`, `REVIEW.md`, `review.json`) that is secret-scanned before it is written and
  contains no runnable script.
- `recipe-review` → `rhize-skill functionize-recipe-review`: record the human's explicit
  approve/reject/defer decision, reason code and reviewer handle for a specific exported bundle.
  Approval requires all risk acknowledgements; the decision binds the fingerprint and exact digest.
- `recipe-status` → `rhize-skill functionize-recipe-status`: read the latest decisions in the
  selected ledger, optionally as JSON. Reviewer handles are informational, not authentication.

Generated proposals are not registry artifacts. Even a proposal reporting `promotable: true` has
no trust, approval, health, promotion, or execution authority. Those later actions remain behind
the existing `procedural-memory` skill and require separate intent.

### Approved recipe staging

An explicit request to stage a human-approved recipe uses the **procedural-memory** skill's
`scripts/procedural-memory.sh recipe-stage <bundle> --ledger <path> [--name <slug>]`. It delegates
to the reviewed runtime, which requires the latest approval and matching recipe digest and stages
documentation-only `SKILL.md`, draft provenance and a review marker. It refuses conflicts and does
not write a runnable script, promote, approve execution or run anything. Follow with
`recipe-stage --check <slug> --ledger <path>` to verify the stage/ledger binding.

Promotion is a separate request using `scripts/procedural-memory.sh promote <reported-staged-path>
--recipe-ledger <path>`. A recipe decision never substitutes for registry trust/health or execution
gates. Neither wrapper authenticates human intent: agents must not invent approvals, reviewer
identity or risk acknowledgements. Native evaluation cases for this lifecycle use isolated synthetic
fixtures; static validation and deterministic dispatch tests do not establish model routing accuracy.

## Commands

### `/promote`

Verify, classify trust, write provenance, commit, and index a staged artifact
(`rhize-skill promote <path>`). Commits and indexes unconditionally (write-through) but does
**not** run the smoke test — a freshly promoted artifact is `health=unverified`, not
`health=ok`. Run `/verify` next for a real health signal.

**Invoked as:** `/procedural-memory:promote`

### `/recall`

Ranked semantic recall for a task description (`rhize-skill recall "<task>"`), reporting each
hit's similarity score, trust tier, health, last-verified date, and success rate — never just
the name. A high-similarity hit that's `unreviewed` or `degraded` is not a safe recommendation
on similarity alone.

**Invoked as:** `/procedural-memory:recall`

### `/run`

Execute a registry artifact by name (`rhize-skill run <name> [args] [--offline]`) —
registry-only resolution, content-digest check (transitive over anything it pins), trust gate,
health gate. Never adds `--approve-unreviewed` on the user's behalf; a refusal is surfaced
verbatim, not retried with a bypass.

**Invoked as:** `/procedural-memory:run`

### `/verify`

Re-run a promoted artifact's sandboxed smoke test, or every function under a CLI namespace
(`rhize-skill verify <name> | --cli <cli> [--offline] [--fixture <path>]`). The only command
that ever sets `health=ok`/`health=degraded` with a real `last_verified` date.

**Invoked as:** `/procedural-memory:verify`

## Not implemented: `/prune`

An earlier handoff for this plugin proposed a fifth `/prune` command. It was deliberately
dropped — see `docs/decisions/0001-no-prune-command.md` for why. `rhize-skill stale` (a
read-only 90-day decay report) is reachable directly via
`scripts/rhize-skill-launcher.sh stale` if you want it without a dedicated command.

## Architecture

```
procedural-memory/
├── .claude-plugin/plugin.json
├── .codex-plugin/plugin.json               # Codex skill discovery and UI metadata
├── commands/{promote,recall,run,verify}.md   # thin wrappers — no reimplemented logic
├── skills/functionize/                       # compile-only mine/generate/review boundary
│   ├── SKILL.md
│   ├── agents/openai.yaml
│   └── scripts/functionize.sh
├── skills/procedural-memory/
│   ├── SKILL.md                              # natural-language trigger, same 4 verbs
│   ├── agents/openai.yaml                    # Codex skill presentation metadata
│   └── scripts/procedural-memory.sh          # self-relative cross-host launcher
├── scripts/rhize-skill-launcher.sh           # portable CLI resolver + version gate
├── hooks/
│   ├── hooks.json                            # SessionStart + PostToolUse/Bash (x2) + Stop, wired
│   ├── post-bash-candidate-queue.sh          # Tier 1 — cheap, every Bash call
│   ├── functionize-capture.py                # async — live Functionize agent-source capture
│   └── session-end-scan.py                   # Tier 2 — heavier, on Stop
├── docs/decisions/                           # recorded scope decisions (e.g. no /prune)
├── evals/                                    # claude plugin eval suite + validate-suite.py (see evals/README.md)
├── README.md                                 # this file
└── GUIDE.md                                  # user-facing walkthrough
```

Tests live at the repo root, not under this plugin: `tests/procedural-memory/test-launcher.sh`
(launcher resolution/version-gate tests, real+runnable) and
`tests/procedural-memory/test_codex_discovery.py`.

## Hooks: capturing promotion candidates during a session

Four hooks, all advisory-only (never block, never write to the registry). The first is a
one-line environment bridge, the next two are the candidate-capture pair (deliberately split by
cost), and the fourth is an unrelated capture feed for the separate Functionize skill — see
below.

**`session-start-env.sh`** (SessionStart) appends
`export PROCEDURAL_MEMORY_PLUGIN_ROOT='<plugin root>'` to `$CLAUDE_ENV_FILE`, the per-session
script Claude Code loads into every later Bash tool call. It exists because Claude Code
substitutes `${CLAUDE_PLUGIN_ROOT}` into plugin *config text* (commands, hooks) at load time but
never exports it to the shell — measured 2026-09-15 both inside `claude plugin eval` and in an
ordinary session — so a shell command that names the launcher through the variable expands to
`/scripts/rhize-skill-launcher.sh` and fails with 127. The slash commands never had this problem;
prose guidance and eval prompts that reach the launcher from Bash did. With the export in place:
`"$PROCEDURAL_MEMORY_PLUGIN_ROOT/scripts/rhize-skill-launcher.sh" recall "<task>"`. The name is
plugin-specific on purpose (several plugins load at once), the root falls back to the script's own
parent directory if the runner ever withholds the variable, and the hook exits 0 in every case
and forks only one `sed` (plus `dirname` on the fallback path). Tested under `/bin/sh` and dash
(`tests/procedural-memory/test_session_start_env_hook.py`).

**`post-bash-candidate-queue.sh`** (PostToolUse, matcher `Bash`) fires on *every* Bash call in
*every* session. It pattern-matches `tool_input.command` against known test/build invocations
(`pytest`, `npm test`/`npm run build`, `yarn`/`pnpm` test/build, `cargo test`, `go test`/`go
build`, `vitest`, `jest`, `tsc`) and, on a match, appends one JSONL line to
`~/.claude/procedural-memory/candidate-queue.jsonl` (override with
`PROCEDURAL_MEMORY_CANDIDATE_QUEUE`). It never reads or derives an exit code — see "What was
wrong in the brief" below for why that's correct, not a shortcut. Pure POSIX shell, no
`rhize-skill`/CLI invocation, no network. Real measured latency on this machine (macOS, `/bin/sh`
= bash 3.2.57): **~6ms** for a non-matching command (the overwhelming majority of Bash calls —
essentially the platform's fork/exec floor, since this hook adds zero extra subprocess forks on
that path), historically **~15ms** for a matching command (before the shared Python queue lock), and ~120ms on a
pathological ~1MB-stdout command (still fast, no hang — see the script's own "SUBPROCESS BUDGET"
comment for why that distinction took real debugging to get right). Matching candidates now also
use a stdlib Python lock shared with Stop; those historical matching timings do not include it.

**`session-end-scan.py`** (Stop) is the heavier half. It fast-exits immediately unless the queue
has `pending` entries for the current `session_id` — most Stops in most sessions never touch a
transcript read at all. When there are pending entries, it reads the transcript once, confirms
each one's tool call really did complete without error (cross-referencing `tool_use_id` against
the Claude transcript's `tool_result.is_error`, or Codex's session-bound
`event_msg/item_completed/CommandExecution` terminal status and integer `exit_code`). A completed
exit-0 command becomes `surfaced`; an explicit terminal failure becomes `rejected`. Missing,
nonterminal, conflicting or foreign-session evidence stays pending. Duplicate queue identities
are held. The scanner prints an
advisory naming what passed its test/build command this session — plus any files the session
wrote or edited — with a pointer to `/procedural-memory:promote`. It never says "verified"; that
word is reserved for `/procedural-memory:verify`, the only thing that ever sets a real
`health=ok`.

Status updates and matching-command appends share a local lock. Stop patches only proven pending
entries into the latest queue; malformed, blank, non-object and unrelated lines retain their exact
bytes. Repeated scans do not repeat an already surfaced advisory. Candidate status is an observation,
never registry approval, promotion or health verification. Hooks must be enabled/trusted by the host;
already open sessions may retain a previous cache until reloaded.

**`functionize-capture.py`** (PostToolUse, matcher `Bash`, `async: true`) runs alongside
`post-bash-candidate-queue.sh` in the same matcher group but serves an unrelated purpose: it is
the live-capture half of the `functionize` skill's `--source agent`, not the promotion-candidate
pipeline described above. On each successful Bash call it appends exactly one JSON line —
`{"v":1,"host":"claude","ts","session_id","tool_use_id","command"}`, six keys only — to
`${RHIZE_FUNCTIONIZE_CAPTURE_DIR:-~/.local/share/rhize/functionize}/agent-bash.jsonl`. It never
reads `tool_output`, `tool_use_result`, `tool_response`, `tool_input.description`, `cwd`, or
`transcript_path`. The `command` is stored raw, the same exposure as the Claude Code transcripts
already on disk; Functionize redacts it when mining. Because it is `async`, Claude Code runs it in the background, discards its
output, and does not enforce its timeout — so it also never prints anything and always exits 0,
even on a malformed payload. The capture directory is created at `0700` and the file at `0600`;
either being a symlink is a silent refusal to write, and the file rotates once to
`agent-bash.jsonl.1` past 50 MB (override with `RHIZE_FUNCTIONIZE_CAPTURE_MAX_BYTES`, mainly for
tests). Opt out entirely with `RHIZE_FUNCTIONIZE_CAPTURE=off` (also accepts `0`/`false`/`disabled`,
case-insensitive). Tested in
`tests/procedural-memory/test_functionize_capture_hook.py`.

**Queue file, not `rhize-context-manager`'s.** `~/.claude/procedural-memory/candidate-queue.jsonl`
follows the same JSONL shape as `~/.claude/context-manager/refinement-queue.jsonl`
(`id`/`ts`/`source`/`repo`/`pattern` fields, a `status` lifecycle) but is a separate file — that
queue is scoped to skill-refinement signals and triaged by `/skill-refine`, the wrong tool for
"code that passed a test this session, maybe worth promoting to this registry."

**Append safety.** Matching capture calls append through `candidate_queue.py`, using the same
stdlib `fcntl` lock file as Stop's atomic update. Stop re-reads the latest queue under that lock
before patching statuses, so cooperative concurrent appends are retained. Reload older sessions
to load the matching writer and scanner versions together. The non-matching path stays shell-only.

**What is recorded, and what is redacted.** Each queue line stores the matched `pattern`, the
Bash command (redacted, then truncated to 300 characters), the `cwd` (rewritten `~`-relative
when it falls under `$HOME`, left absolute otherwise), the `session_id`, and a generated
`tool_use_id` — never an exit code (see below) and never the command's stdout/stderr. Before
truncation, the full command text passes through a redaction pass that replaces the *value* of
any `password=`/`passwd=`/`token=`/`secret=`/`api_key=`/`apikey=` assignment (`=` or `:`
separator, quoted or bare, case-insensitive), any `Bearer <token>`, any
`[A-Z_]*(KEY|TOKEN|SECRET|PASSWORD)[A-Z_]*=<value>` environment assignment, and standalone
vendor secret shapes (`AKIA…`, `sk-…`, `ghp_…`, `xox[abp]-…`, `sntrys_…`) with `[REDACTED]`. This
is heuristic pattern-matching, not a secrets scanner: a key or token shape is redacted even when
it wasn't actually sensitive, and a secret that doesn't match one of these shapes is not caught.

**What was wrong in the brief.** The original wiring brief assumed the post-Bash hook could
check whether a command "exited 0." Empirically, two things are true instead: the Bash
`tool_response` payload delivered to hooks carries no exit-code field at all (`{stdout, stderr,
interrupted, isImage, noOutputExpected}`, confirmed against the shipped `sdk-tools.d.ts` and real
transcript data), and — the more load-bearing fact — **PostToolUse for Bash does not fire at all
when the tool result is an error**, confirmed with a live probe (a 3-command pass/fail/pass
sequence in an isolated scratch session produced exactly two PostToolUse events, for the two
passing commands). So by the time this hook runs, the command has already succeeded; there was
never anything to check. Full writeup: `docs/decisions/0002-post-bash-hook-exit-code.md`.

## Trust model this plugin never bypasses

Every artifact in the registry carries a provenance contract: input schema, required
environment as parameters (never a baked-in path), declared secrets (Keychain references only),
a verification spec, and a trust tier. `run`/`run --offline` refuse if the on-disk content
digest no longer matches what was verified, or if trust/health don't clear the gate. This
plugin's commands report those refusals verbatim rather than working around them — see each
command's `.md` file and the skill's "trust/health gate is not optional" section. Full model:
the registry's own `README.md` and `STATE.md` at `Rhize-Media/procedural-memory`.

## Governance & integrations

Three facts worth stating precisely, since an earlier handoff for this plugin got them wrong
or left them undocumented — this section is the corrected, plugin-facing record; the engine
repo's `STATE.md` carries the fuller evidence for each.

**The skill-forge dedupe gate is already built — nothing here needs it added.**
`/procedural-memory:promote` (`rhize-skill promote`) runs the skill-forge dedupe gate
(`@rhize/skill-forge`'s `scan`/`add` gate pipeline) before writing provenance, and it *blocks*
a near-duplicate promotion rather than merely flagging one. Confirmed live in the registry:
`sanity-upsert-draft`'s first promote attempt was refused this way (lexical-overlap score
0.497 against `sanity-upload-asset`, above the 0.45 strong-match threshold) and only promoted
after its description was trimmed to cut the shared boilerplate. There is no separate dedupe
mechanism for this plugin to add on top — `promote` already has one, and it has already fired
for real.

**`skill-monitor` cannot write success rates back to an artifact's provenance — this is a
structural limitation, not a missing feature.** The standalone `rhize-skill-monitor` tool's
`monitor.py` works by
scanning session transcripts for **Skill-tool invocations**. A registry artifact's `scripts/`
runs as a plain Bash subprocess when `/procedural-memory:run` executes it — it never appears
in a transcript as a Skill-tool call, so skill-monitor structurally cannot see it, score it,
or write anything back about it. Success rates come from the registry CLI's own `runs` table
(what `/procedural-memory:recall` and `rhize-skill digest` read from), which is authoritative
on that question already and needs no help from skill-monitor. **What plugin-ization DOES
newly enable:** now that `/procedural-memory:recall` and `/procedural-memory:promote` are
themselves Skill-tool calls (this plugin's own commands, not the registry artifacts they
invoke), skill-monitor's transcript scan sees *those* two invocations — usage telemetry on
this plugin's commands, never on what the artifacts they execute actually do, and never a
success/fail correlation written into any artifact's provenance. Don't conflate the two when
reading a skill-monitor snapshot that mentions this plugin.

**The `ai-stack-version-drift` blast-radius integration is live, not proposed.** The scheduled
routine (`~/Documents/Claude/Scheduled/ai-stack-version-drift/SKILL.md`) calls
`scripts/blast-radius-check.sh <pkg>` in the registry repo after every safe CLI/library bump
and folds its `BLAST_RADIUS_OK`/`BLAST_RADIUS_BROKEN`/`BLAST_RADIUS_SKIPPED` verdict into the
same drift report — real, exact function names that broke, not a guess. Full diff and rollback
record: `docs/integrations/ai-stack-drift.patch.md` in `Rhize-Media/procedural-memory`.

## Eval coverage

`claude plugin eval` is **enabled for this organization** (measured 2026-09-14, Claude Code
2.1.270) and the suite under `evals/` has run for real: 8 cases, 46 agent sessions, both
positive-trigger cases fired in every with-plugin run and all four negative/routing cases
stayed silent in every run (2026-09-15, first run; detail and the per-case table in
`evals/README.md`). The earlier "organization-gated" text in this section is history now.

Two machine-level prerequisites for the Bash-granting cases, both documented in
`evals/README.md`: the sandbox refuses a Bash grant while `~/.docker` holds a symlink outside
the directories it skips (on this machine, Docker Model Runner's dylib links in
`~/.docker/bin/lib`, replaced with hard links), and the two fixture-driven cases need
`--scaffold`.

**Pre-run check:** `python3 evals/validate-suite.py` statically validates every case and grader
(exit 1 on any error); it stays the free gate before spending on a run. It proves schema
conformance only.

Also real, and free: `tests/procedural-memory/test-launcher.sh` runs the launcher's
resolution-order and version-gate logic directly (no Claude session) and includes a proven
deliberately-broken-case-that-goes-red.

## Workflow discovery and content drafting

The `rhize-content-engine` skill is the canonical RHIZE article entrypoint on both hosts,
distinct from ECC content-engine. It selects local-draft or explicitly authorized CMS-draft
scope, uses fresh offline registry metadata, and requires validation plus canonical benchmark
capture. Full public publishing is unsupported. Changed graphs retain normal live-review,
health and digest-bound approval gates. The authored `content-engine-local` graph is staged
through `rhize-skill graph stage`; staging is not promotion or execution approval.

The skill requires a reader brief before outlining: audience, natural-language question,
practical outcome and evidence limits. Titles, opening answers, examples, SEO metadata and
requested social derivatives must serve that question. Its bundled
[reader-focused workflow](skills/rhize-content-engine/references/reader-focused-workflow.md)
includes framing examples and a pass/revise/hold review before handoff. Editorial correction
history stays in the private packet; material caveats and necessary disclosure remain visible.
This coordinator gate applies to manual and graph outputs without altering frozen registry graphs.

Context Manager records opportunities and explicit workflow decisions before composition.
Failed/partial outcomes remain separate from successful article benchmarks. Future manual
rows use `run bench-append --offline` through the launcher; never replay an existing legacy row
merely to obtain a newer receipt.
