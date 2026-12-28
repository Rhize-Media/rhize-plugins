# rhize-context-manager

## Routing scope

Tool-design routing uses its specific `tool-design` topic; generic `context-engineering` no longer contributes a declared match. Skill instructions and explicit-name routing are unchanged. This precision candidate passed the static routing harness; prospective paired real-traffic evaluation must still check false fires and legitimate recall.

Long AI coding sessions get messy: context fills up, background tooling starts repeating
itself, and nobody remembers where a decision or a lesson learned was supposed to be
recorded. This plugin gives a session one place that watches for that, tells you when
something's off, and keeps a running memory of decisions so they survive between sessions.
In practice that's a handful of commands — check session health, open/close a session
cleanly, capture what was learned — plus a quiet background layer that keeps the tools
already installed for your stack from stepping on each other. Start with `/context-doctor`
to see how your current setup is doing, or `/start` to begin a session with full context of
where you left off.

Under the hood, this is a context engineering and optimization plugin covering
**compression, management, retrieval, and storage**. It orchestrates the external context
tools already in the Rhize stack (rather than forking them) and ships a curated,
safety-gated skill library.

## Design: orchestrate, don't vendor

Weekly doctor optional coverage was [reviewed November 12](docs/context-doctor-review-2026-11-12.md),
with the next review due February 15, 2027. The nine required checks include the
Headroom CLI, offline table verification, MCP discovery, routing and weekday harvest.
Warnings flag partial harvests and preventive quota pauses. A sign-in
that ends within eight days is now a visible notice; only an ended sign-in fails the check.
The doctor identifies active capture authentication failures and quota pauses with fixed,
private-data-free reason codes. Failed monitor start or completion delivery remains an
operability failure, including when configuration validation prevents a report.
The doctor can also send a signed heartbeat to the n8n monitoring intake, beside or instead of
the Sentry check-in: `"heartbeat": {"mode": "advisory"|"required"}` in its monitor config. The
signing secret stays in Keychain `claude-code:MONITOR_HEARTBEAT_SECRET`; an advisory heartbeat
failure is visible without failing the run. See [Independent monitor](docs/context-doctor.md#independent-monitor).

Headroom, claude-mem, Serena, OpenWolf, RTK, and CodeGraph are living external
tools with their own release cycles. This plugin owns the *decision layer* — which tool
to use when, how they coexist, and how to health-check the stack — while the binaries
and their own hook plugins stay externally installed and updated.

## Install

Install `rhize-devflow` alongside this plugin. Dev Flow owns the executable `/impact-map` command
(`/rhize-devflow:impact-map`); this plugin keeps a deprecation adapter at `/impact-map` for the
2.12.0 compatibility window only.

**Claude Code / Cowork:**

```text
/plugin marketplace add https://github.com/Rhize-Media/rhize-plugins
/plugin install rhize-devflow@rhize-plugins
/plugin install rhize-context-manager@rhize-plugins
```

**Codex:**

```bash
codex plugin marketplace add https://github.com/Rhize-Media/rhize-plugins
codex plugin add rhize-devflow@rhize-plugins
codex plugin add rhize-context-manager@rhize-plugins
```

Start a new session after an install or update. CodeGraph itself remains optional:
`/rhize-devflow:impact-map` uses an existing healthy index when available and otherwise falls
back to `rg`.

## Where your data lives

Every default is under your home directory, so Claude Code and Codex on the same machine use the same folders; nothing depends on the current directory. Nothing is created at install time. Folders marked `XDG_DATA_HOME` move with that variable; set it identically for both hosts or not at all. Full list across plugins: the [cross-plugin index](../START-HERE.md#where-your-data-lives); machine-readable: the [setup-artifacts inventory](../rhize-core/docs/setup-artifacts.md).

| Path | Override | Contents | Created by | Safe to delete? |
| --- | --- | --- | --- | --- |
| `~/.claude/context-manager/` | `RHIZE_CONTEXT_MANAGER_DIR` | Skill maps, suggestion log, refinement queue, harvest logs, doctor history, refine runs | hooks, `/context-doctor`, `/skill-refine`, `scripts/build_local_skill_map.py` | Yes; maps regenerate, logs and queues are lost |
| `~/.claude/context-manager/suggestion-log.jsonl` | `RHIZE_SUGGESTION_LOG` | One line per routing suggestion | routing hooks | Yes |
| `~/.claude/rhize-context-manager/stack.config.json` | none | Per-machine stack enable/disable list | `/context-setup` | Yes; rerun `/context-setup` |
| `~/.claude/rhize-context-manager/context-experiments.json`, `experiments/` | `RHIZE_CONTEXT_EXPERIMENT_DATA_DIR` (data) | Context-experiment config and run records | `/context-experiment` | Yes |
| `~/.local/share/rhize/typed-decisions/` | `RHIZE_TYPED_DECISIONS_ROOT` | Typed-decision records, receipts, labels (shared with devflow, ops, launcher) | skill-router hook, `scripts/typed_decisions/*` | Yes; loses decision history |
| `~/.local/share/rhize/workflow-selection/` | `XDG_DATA_HOME` (base) | Opt-in `config.json` and selection receipts | you create `config.json` ([workflow selection](docs/workflow-selection.md)); `scripts/workflow_selection.py` | Yes; deleting `config.json` turns it off |
| `~/.local/share/rhize/skill-router/config.json` | `XDG_DATA_HOME` (base) | Opt-in switch for the packaged skill router | you | Yes; turns it off |
| `~/.local/share/rhize/skill-advice-study-v2/` | `RHIZE_SKILL_STUDY_ROOT` | Opt-in study config and assignments | `node scripts/skill_study_admin.js start` | After `stop`, yes |
| `~/.local/share/rhize/codex-skill-advice-study-v1/` | Validation only | Codex assignments, feedback and independent reviews | `node scripts/skill_study_admin.js --codex start` | Preserve through review |
| `~/.local/share/rhize/context-manager/memory-context/` | `RHIZE_CONTEXT_HOME` (uses `<dir>/memory-context`), `XDG_DATA_HOME` | Private previews, hook health, paired measurements (0700) | `/memory-context`, memory hooks | Yes; use the command's purge first |
| `~/.local/share/rhize/context-manager/context-packs/` | `RHIZE_CONTEXT_PACK_DATA_DIR`, else `RHIZE_CONTEXT_HOME` | Explicit context-pack previews | `/context-pack` | Yes |
| `~/.rhize/decision-previews/` | `RHIZE_STATE_ROOT` (uses `<dir>/decision-previews`) | Single-use decision previews (0600) | `/graph-decision` | Yes |

Most of these hold text derived from your own sessions: treat them as private and never commit them.

## Skills

### Rhize-authored (orchestration layer)

<!-- SKILL-MAP:BEGIN -->
| Skill | Description | Topics |
| --- | --- | --- |
| `context-engineering` | Systematic context, session, and memory management for Claude Code development sessions: start/resume/close a working session, preserve and… | context-engineering, project-planning, workflow-patterns |
| `context-pack` | Build or verify a private, deterministic source-bound code context preview for a specific implementation, diagnosis, impact-analysis, or re… | context-engineering, search |
| `context-stack` | Routing and coexistence brain for the Rhize context stack. | context-engineering, obsidian, workflow-patterns |
| `graph-memory` | Govern Graphify graph.json artifacts for a Rhize Neo4j projection. | knowledge-graph, memory-systems, neo4j, provenance, security |
| `graphify` | Use for any question about a codebase, its architecture, file relationships, or project content — especially when graphify-out/ exists, whe… | knowledge-graph, memory-systems, obsidian, search |
| `graphiti-memory` | Historical design reference for Graphiti concepts. | knowledge-graph, memory-systems |
| `learning-curation` | This skill should be used when deciding whether a session learning, correction, or rule deserves persistent storage — and where to put it s… | context-engineering, memory-systems |
| `memory-context` | Assemble, verify, or explicitly purge a private bounded preview across authorized Rhize memory sources while preserving source authority, c… | context-engineering, memory-systems, provenance |
| `refinement-pipeline` | Operate and reason about the gated skill-refinement pipeline: headroom learn + claude-mem + skill-monitor signals flow into a human-triaged… | memory-systems, workflow-patterns |
<!-- SKILL-MAP:END -->

### Curated third-party (ingested via skill-forge, safety-gated, provenance in [skills/SOURCES.md](skills/SOURCES.md))

From **muratcankoylan/Agent-Skills-for-Context-Engineering**: `context-fundamentals`,
`context-degradation`, `context-compression`, `context-optimization`, `memory-systems`,
`filesystem-context`, `tool-design`.

Per the marketplace curation rule, context/token budgeting, iterative retrieval, and
strategic compaction are NOT re-shipped here — `ecc@everything-claude-code` owns them.

Coverage per feature goal: compression (context-compression), retrieval/budgeting
(ecc's skills, by design), memory (memory-systems, memory-context), degradation
(context-degradation), refinement (refinement-pipeline, learning-curation).

## Commands

| Command | Purpose |
|---|---|
| `/context-doctor` | Deterministic, bounded context-stack probes with current-run evidence, explicit `OK` / `WARNING` / `PROBLEM` / `NOT_RUN`, and script-owned headline/delta. [Operations and verification](docs/context-doctor.md). A failed Sentry check-in names its reason, such as a missing, locked or denied Keychain item, with the configured service name. |
| `/context-setup` | Repo-level setup wizard: scans the repo (`config_generator.py`), probes which stack layers are actually active, proposes a tailored per-repo enable/disable list with reasons, and on confirmation writes `~/.claude/rhize-context-manager/stack.config.json`. Owns stack **config** only — hook wiring is `/rhize-core:setup` (rhize-core). |
| `/start` | Session bookend — resume from `STATE.md` with real memory (moved from rhize-devflow) |
| `/done` | Session bookend — delegates code-change review to `/rhize-devflow:review` when Dev Flow is available, else runs a disclosed local fallback checklist, then updates `STATE.md` before commit (moved from rhize-devflow) |
| `/context-hygiene` | Mid-session context cleanup when a session gets heavy (moved from rhize-devflow) |
| `/impact-map` | **Deprecated adapter** — use `/rhize-devflow:impact-map`. The executable workflow (CodeGraph-first discovery plus a semantic change/invariant map, synced and reconciled after implementation) moved to Dev Flow; this adapter remains only for the 2.12.0 compatibility window |
| `/learn-harvest` | Harvest refinement signals (headroom learn dry-run, claude-mem, skill-monitor) into the pending queue — never writes skills or CLAUDE.md. Step 7 runs `scripts/harvest_noise_filter.py` so rephrased-but-known facts don't accumulate |
| `/skill-refine` | `review`: human triage of queued signals, ordered by the read-only `scripts/refinement_backlog.py report` backlog ranking · `run`: gated skill-forge evolve pass with auto-promote for SKILL.md-only ALLOW verdicts |
| `/context-experiment` | Disabled-by-default local retrieval, mgrep, and compiled-context control: backward-compatible one-shot canaries or continuous allowlisted local mode, provider health, evidence-backed terminal receipts, and Arm A/B reports. |
| `/context-pack` | Build and inspect a deterministic private pack. Native v2 supports parser-backed Python/JavaScript/TypeScript contracts, mixed targets, healthy-CodeGraph-first discovery, deterministic `rg` fallback, optional hash-only impact-map hints, FULL/INTERFACE roles, and stale-pack verification; preview mode never arms or injects. |
| `/memory-context` | Assemble and verify a private scoped preview over explicit supported adapters, or use opt-in `catalog` → `expand` for source-bound topic awareness and selected details. Combined budgets include catalog metadata; revision, digest, authority, scope, TTL and purge remain enforced. [Input/usage contract](skills/memory-context/references/awareness.md). No automatic injection or write-back. |
| `/graph-memory` | Thin Claude adapter to the shared `graph-memory` CLI (`scripts/graph_memory/cli.py`). Defaults to `validate`, then offers a private `preview`. Never invokes `graphify export neo4j`, arbitrary Cypher, a Neo4j driver, or a live database this release; a live canary and restore rehearsal are deferred to a future release (tracked internally as EXAMPLE-159). |
| `/graph-memory-review` | Thin Claude adapter to the shared `graph-memory hygiene` capability CLI. In-process contracts enforce actor-effective ACL lanes (`review ∩ actor`) so broader actor grants cannot widen a narrow review; every stateful operation remains structured `unavailable` until the hygiene domain owns a private-state adapter. |
| `/graph-decision` | Thin Claude adapter to the shared `graph-memory decision` CLI. Offline preview is available; durable record/query/correction remains explicitly unavailable until a future release (tracked internally as EXAMPLE-161). |
| `/suggestion-report` | Read-only acceptance-rate report over the shared suggestion log: per-hook suggested/accepted/ignored/ext-unjoin counts and accept%, router silence samples, and the agent-dispatch named-rate/candidate-miss-rate section (with a `by_agent_type` breakdown). Thin adapter over `scripts/suggestion_log_report.py`. |

`/start`, `/done`, `/context-hygiene`, and `/impact-map` are registered only under
`commands/` — the `skills/context-engineering/commands/` copies were removed
2026-08-04 (they had drifted behind: `commands/` had gained frontmatter, a verifier-
subagent step in `/done`, and a `STATE.md` update step that the skill-side copies
lacked). `skills/context-engineering/SKILL.md` now links to the `commands/` originals.

### Scripts shipped with the plugin (`rhize-context-manager/scripts/`)

Three scripts ship with the plugin instead of depending on a dev checkout (the first two moved
in from the repo root on 2026-09-02, R3 task 8 of the portability-readiness plan; the third
replaced a prose step the same day):

- **`harvest_headroom.py`** — the `/learn-harvest` collector for captured `headroom learn`
  reports. Parses every `###`/`####` block into one refinement-queue entry with the pattern
  stored **verbatim** (title, savings estimate, full body), ids as `sha1-12(source + pattern)`,
  and duplicate-safe re-runs; `--audit` lists pending entries that still look truncated. Written
  after the 2026-08-26 run cut seven entries at exactly 550 characters mid-word.
- **`suggestion_log_report.py`** — the acceptance-rate report behind `/suggestion-report`
  above; also runnable directly (`python3 rhize-context-manager/scripts/
  suggestion_log_report.py`).
- **`build_local_skill_map.py`** — builds the machine-local overlay and resolved skill
  map (`skill-map.local.json`, `skill-map.resolved.json`, `skill-map.indexes.resolved.json`
  under `~/.claude/context-manager/`) from the committed static artifact plus optional
  machine-local inputs (enabled plugins, stack config, skill-monitor co-occurrence data,
  third-party plugin inventory). It also reports `nameCollisions`: bare skill names shared by
  skills from more than one origin, such as a rhize skill and an installed third-party skill
  with the same name. A host that resolves by bare name can let one silently shadow the other,
  and the MCP Skills extension (SEP-2640) forbids that for MCP-served skills. This is a report
  only; decide on a rename or an `extends` declaration through `learning-curation`. Skills synced from
  your claude.ai account (`~/.claude/skills/synced/`, shown as `anthropic-skills:<name>`) are included
  in this check, and only in this check: they never enter the resolved map or the router. Pass
  `--synced-skills-root none` to leave them out.
  `/rhize-core:setup` installs the compiled skill map for this machine via `setup_orchestrator.py install-skill-map`, which calls this script
  to build the overlay whenever it's available at the discovered source root (a dev
  checkout; reported as unavailable from an installed marketplace clone); see
  `docs/skill-map.md` for the artifact shapes.

Both scripts keep a two-line compatibility shim at their old repo-root `scripts/` path,
so `python3 scripts/suggestion_log_report.py` and `python3 scripts/
build_local_skill_map.py` still work — the shims forward to these copies unchanged.

### Harvest noise filter (`scripts/harvest_noise_filter.py`, repo root)

Step 7 of `/learn-harvest` runs a content-based dedupe filter before anything reaches the
queue, so a reworded restatement of an already-known fact doesn't count as a new signal —
on 2026-08-14 this caught 3 of 5 candidate entries that were just rephrasings of facts
already in CLAUDE.md. It scores each candidate against existing queue content and four
reference files (`CLAUDE.md`, `~/.claude/CLAUDE.md`, `docs/session-guardrails.md`, and the
project's auto-memory `MEMORY.md`) and either suppresses it, flags it for human triage, or
keeps it; every decision is logged to `~/.claude/context-manager/harvest-logs/<date>-filter.txt`
so a quiet harvest is never ambiguous. Covered by
`tests/rhize-context-manager/test_harvest_noise_filter.py`. See
[docs/harvest-noise-filter.md](docs/harvest-noise-filter.md) for the scoring algorithm,
thresholds, and calibration data.

## Hooks

The three Claude-only skill-study lifecycle hooks are declared separately by the Claude plugin manifest in `hooks/claude-skill-study.json`. Codex loads `hooks/hooks.json` only, with the active shared hook declarations unchanged. Study scripts and existing study records remain available; no study is started by this packaging change.

| Hook | Event | Purpose |
|---|---|---|
| `credential-workflow-prompt.js` | `UserPromptSubmit` | Selects fixed credential CLI guidance only in explicitly activated bounded mode; shadow observes without injection. |
| `credential-workflow.js` | `PreToolUse` (`*`) | Checks later credential substeps using enum-only signals; never executes commands, grants permission or clears Dev Flow's independent GUI deny. |
| `context-window-monitor.js` | `PreToolUse` (`Edit\|Write`) | Warns once per 10% band past 75% of the **real** context window |
| `session-disclosure.js` | `SessionStart` | Fingerprints the CWD against a small set of cheap file/dir checks (`next.config.*` → nextjs, `sanity.config.*` → sanity, `vercel.json` → vercel, `.obsidian/` → obsidian), maps any detected stack to its stack-tag edges in the compiled skill-map artifact, and surfaces up to 8 relevant skills. Silent when no stack is detected. |
| `remediation-suggester.js` | `PostToolUse` (`Bash`) | On a failing Bash command, matches `stdout`+`stderr` against the compiled skill-map's remediation-condition patterns (`build-failure`, `type-error`, `test-failure`, `lint-failure`, `merge-conflict`) and suggests the top remediating skill/agent via `additionalContext`. Silent when nothing matches. |
| `next-step-suggester.js` | `PostToolUse` (`Skill`) | After a skill invocation, looks up the invoked skill's succession entry and suggests exactly one next step — the declared `precedes` successor, or the mined `follows` successor if no `precedes` exists. Silent when there's no successor. |
| `context-experiment-selector.js` | `UserPromptSubmit` | Fail-silent Claude Code selector. Strict disabled-by-default config, allowlist, task, clean-repository, provider, snapshot, duration, and single-flight gates decide whether to emit an accepted local pack/evidence command. |
| `context-experiment-finalizer.js` | `Stop` | Writes one evidence-backed terminal receipt. Completed continuous attempts remain enabled; failed, incomplete, stale, or malformed evidence freezes further claims. |

`memory-opportunity.py` additionally handles SessionStart, UserPromptSubmit, PostToolUse and Stop
for Claude and current Codex native hooks. Its bounded producer executes **both A and B** for each
eligible configured opportunity; an isolated answer worker also runs **both arms** on the same
question/model. Older Codex clients can use the explicit host-neutral CLI. Plugin installation,
native hook trust, configuration and observed capture are separate states. Existing provider
experiments keep their own authorization gates. See the
[paired measurement contract](skills/memory-context/references/paired-evaluation.md).
These passive commands return success without blocking or requesting a Stop continuation.
Normal capture and intentional skips stay quiet. Missing entrypoints, failed children and failed
answer drains produce a fixed `systemMessage` warning and private bounded diagnostics under
`memory-context/hook-health-v1`. One warning is emitted per active incident per event/host/install;
repeated failures remain visible in status. Foreground success cannot clear a worker failure.

Run `python3 scripts/memory_context/hook_runtime.py status` from the plugin root for diagnostics
even when the measurement engine cannot import. It exits 1 for degraded/unavailable diagnostics;
`opportunity-status` also includes additive `hookHealth` while retaining its existing exit behavior.
`operational` describes the runtime, **not complete A/B measurements**; inspect pair receipts.
No records means `not_run`. Oversized payloads record `payload_too_large` without warnings.
If Python/the reporter is unavailable, its static warning can repeat. Broken private storage
warns at SessionStart or on an actual capture failure; durable deduplication is unavailable. Transient diagnostic lock contention alone stays quiet.
See the [health and recovery contract](skills/memory-context/references/paired-evaluation.md#hook-health-and-recovery).

The five map-reading hooks above (`session-disclosure`, `remediation-suggester`,
`next-step-suggester`, plus opt-in `skill-router` and `agent-brief-router`) all resolve the same
compiled skill-map artifact and fail silently on any missing/corrupt input, and the first four
also write a privacy-preserving suggestion log (ids/hashes only, never prompt text) so
acceptance/ignore rates are measurable. Installed third-party skills carry no topic/stack tag
edges, but the resolved router index gives each of them a name signal plus up to three
half-weight *inferred* tag signals (written by `scripts/build_local_skill_map.py`, never into the
static artifact); an inferred-backed match can never outrank a declared one, and the map-scan
fallback path has no inferred signals at all — see `docs/skill-map/edge-semantics.md`. Router
matching folds plurals (`-ies`/`-s`) on prompt and label alike and adds a half-weight partial
signal for a 3+-word skill name missing one word (suppressed whenever any full name matched);
see `docs/skill-map/query-layer.md`'s "Router matching rule". Beyond the auto-wired six, nine more hooks are declared
in `setup/manifest.json` for opt-in per-repo use and Claude-plugin migration bookkeeping —
`/rhize-core:setup` wires them for you if that plugin is installed, otherwise see the
snippet in [rhize-core/README.md § Setup manifest schema](../rhize-core/README.md#setup-manifest-schema).
Two of those nine are refinement-pipeline hooks that detect "this skill doesn't work" style
phrasing or a substantial session ending, and suggest capturing it via `/learn-harvest` →
`/skill-refine review`.

The `context-window-monitor.js` hook exists because ECC's equivalent hook sizes the context
window by sniffing the model id for a literal `[1m]` marker — Opus 5 has a 1M window and no such
marker, so ECC's hook reported 97% usage when the real figure was 20% (verified 2026-07-28).
This hook instead resolves in strongest-signal-first order (env override → `[1m]` marker →
verified known-model table → observed-usage evidence → 200k default). **Both hooks will fire
unless you disable ECC's** — add to `~/.claude/settings.json`:

```json
"env": { "ECC_DISABLED_HOOKS": "pre:edit-write:suggest-compact" }
```

See [docs/hooks-reference.md](docs/hooks-reference.md) for the full hook catalog (including the
nine `setup/manifest.json` entries and the refinement-pipeline hooks with their wiring snippet),
skill-map resolution order, suggestion-log schema, and how to extend the known-model table. See
[docs/context-experiment-internals.md](docs/context-experiment-internals.md) for what the
context-experiment selector/finalizer hooks actually gate: the dogfood retrieval providers, the
live P4 selection gate, and how evidence receipts are recorded and verified.

## Skill-map frontmatter conventions

Every Rhize-authored skill in `skills/*/SKILL.md` declares its skill-map identity under a
`metadata.rhize` block in frontmatter, e.g.:

```yaml
metadata:
  rhize:
    topics: [context-compression, context-engineering]
    stacks: []
    extends: [context-fundamentals]
```

| Field | Meaning |
|---|---|
| `topics` | Topic tags — what the skill is about; drives `skill-router.js`/`session-disclosure.js` topic-tag matching. |
| `stacks` | Stack tags — which detected project stack (nextjs, sanity, vercel, obsidian, …) the skill is relevant to; drives `session-disclosure.js`'s stack fingerprint match. |
| `extends` | Names an existing skill this one deliberately deepens/specializes (chains capped at depth 2 by the compiler). Also the declaration `skill-forge`'s `--skill-map` overlap gate checks for its exemption. |
| `augments` | Names a topic (not a skill) this skill should run alongside/after — a cross-cutting modifier, distinct from `extends`. |
| `remediates` | Names a `tag:condition/<slug>` this skill fixes when detected in failed tool output — feeds `remediation-suggester.js`. |
| `dependsOn` | Runtime dependencies, e.g. `["mcp:codegraph"]` — mints an `mcp-server` node in the compiled map. |

`docs/skill-map.md` (repo root) is the authoritative schema/tagging reference; this table
is the quick-lookup version for anyone editing a `SKILL.md` here.

## Querying the compiled map

`python3 scripts/query_skill_map.py --list` (run from the `rhize-plugins` repo root)
prints the named, declarative queries available over `catalog/queries.json` — the
second tier of the two-tier query layer (the first tier is the materialized
`generated/skill-map.indexes.json` the hooks above read directly). Use it instead of
hand-writing a traversal when you need something the hooks don't already answer, e.g.
`python3 scripts/query_skill_map.py what-follows context-engineering --resolved` (the
`--resolved` flag reads the installed, third-party-merged
`~/.claude/context-manager/skill-map.resolved.json` instead of the repo-local static
artifact — required for anything touching `follows` edges or third-party nodes).

## The stack this plugin orchestrates

| Tool | Layer | Install (external) |
|---|---|---|
| Headroom | offline lossless tables, MCP tools and weekday harvest | github.com/chopratejas/headroom (own hooks plugin) |
| RTK | CLI output compression | `brew`-installed `rtk` |
| claude-mem | global session memory (:37777) | github.com/thedotmack/claude-mem (own plugin) |
| OpenWolf | per-repo file intel (`.wolf/`) | `openwolf` binary, per-repo opt-in |
| Serena | semantic code navigation | MCP server (user scope) |
| CodeGraph | code knowledge graph | `codegraph` CLI + MCP, `codegraph init` per repo |
| graphify | vault knowledge graphs | skill (vendored here) |
| Neo4j | governed semantic projection | ontology, fake-adapter, and in-process identity-review contracts available; shared review state and the credentialed live canary/restore remain deferred to a future release (tracked internally as EXAMPLE-159) |

### Per-repo stack config

`skills/context-stack/references/stack.config.schema.json` (`schemaVersion: 2`) is the
schema for `$HOME/.claude/rhize-context-manager/stack.config.json` — read by the
`context-stack` skill's routing logic, written by `/context-setup`. v2 added
`repoOverrides` (per-repo enable/disable decisions with reasons) alongside the original
`layers` catalog, so one repo's setup run never has to mutate the shared inventory other
repos also read. `skills/context-engineering/scripts/config_generator.py --scan <path>`
(used by `/context-setup` Step 1 to infer project type) had a bug where scanning `.`
produced an empty project name (`Path(".").name == ""`); fixed 2026-08-04 to resolve the
path first.

## Maintenance

- Third-party skill drift: `npx @rhize/skill-forge watch` reads [skills/SOURCES.md](skills/SOURCES.md)
  and reports upstream movement.
- New intake: always via `npx @rhize/skill-forge add -y -t rhize-context-manager/skills <source>`
  so the gate + provenance ledger stay authoritative.


Explicit skill requests also work for name-only entries: start with `Use ecc:accessibility` or
`Use accessibility` when that bare name is unique in the loaded inventory. The router checks
exact identity in both index and map modes; conflicting names abstain. This is an advisory hook,
not automatic execution. Natural task descriptions still use the conservative existing signal
thresholds; inferred tags alone do not prove correct invocation or improved task outcomes.

## Targeted refinement activation

`/skill-refine capture` bridges a human-triaged failure to Skill Forge 0.19+
`refine capture` and `refine activate`. It creates a uniquely named project skill
for Claude or Codex, keeps the installed source unchanged, and returns a backup and
project-scoped rollback command. Review the dry-run diff, pass the safety gate,
and verify the exact loaded path and original failure scenario in a fresh host task
before marking the queue entry consumed. A written capture or filesystem read-back
is not proof of host use. See [the command](commands/skill-refine.md) for the complete
workflow, pending-verification state and supported patch/extend boundaries.

## Paired measurement evidence quality

Claude model identity is taken from explicit hook metadata, a bounded matching session transcript
tail under `~/.claude/projects/`, or previously observed session metadata, with its provenance
recorded. Stop events cache the resolved model for later prompts, including turns without a
measurement pair. A known mismatched turn is ignored; hosts without explicit turn identifiers
cannot provide that stale-event check. Replayed prompts do not create another pair merely because
the model became known. Stop-only completion metadata records that event's provenance (which may
be a cache lookup); original prompt-time identity and answer status are never rewritten.
Interrupt/SessionEnd do not add this optional completion identity. A first prompt can still have
unavailable identity. No transcript content is retained. Both hosts label tool/action requests
separately from candidate questions before starting tool-free answers.
Natural answer correctness remains `unavailable_rubric`; successful execution is not a grade.

The answer worker checks subscription auth before reserving daily budget. Auth failures defer
the whole pair without consuming budget; the existing one-hour queue expiry still applies.
Existing private scope, source-freshness, no-API-fallback and whole-pair limits remain enforced.

The curated gauntlet supports a confirmed `--baseline-commit`, `--repetitions`, a call ceiling,
`--empty-control`, and explicit `--retain-review`. Review packets are private, use opaque response
labels, and contain full answers only for the deliberately selected corpus. Versioned term/source
checks expose individual failures and a rubric digest. Human review stays pending until performed.
The runner persists reservations and every completed trial as it goes; repetitions do not count
as additional unique tasks. See `evals/memory-context/README.md` in the marketplace checkout.

## Workflow selection before composition

The separate bounded credential workflow hook also checks later tool calls. In explicitly
activated `credential-procedure` cosign mode it selects fixed CLI procedure guidance, without reading
credentials, sending raw commands/prompts to Laya, executing commands or granting permission.
Its shadow default and existing audited activation path are described in the same reference.
The content/general measurement pilot remains in shadow; it does not cap separately activated
credential guidance or provide evidence that a credential operation succeeded.

The registry JSON schemas apply the common required-field and unknown-field checks to named
decisions as well, including credential-specific earned-state constraints.

See [workflow selection](docs/workflow-selection.md) for the opt-in shared Claude/Codex
UserPromptSubmit selector, private opportunity/decision/outcome receipts and explicit local
skill-source allowlist. Metadata recall uses the supported procedural-memory launcher and
never executes registry artifacts. Recommendation, selection, execution, validation and capture
are separate events; no-match and unfinished opportunities remain in the denominator.

`memory-context preview --procedural-launcher /absolute/installed/launcher.sh` opts into the
bounded offline metadata bridge. It refuses mixed procedural snapshots; missing or old runtimes
remain unavailable. The existing preview-only injection/write-back policy is unchanged.

## Host attribution

Workflow host attribution uses native host signals and reports conflicts as `unknown`. An inherited `CODEX_THREAD_ID` alone does not identify the child host. Native canary harnesses must clear inherited host/session markers before launching either CLI; unknown attribution is never counted as Claude or Codex evidence. The advisory labels its opportunity ID explicitly.

Skill-router suggestions can be co-signed by the local Laya server under the earned-authority registry: `shadow` by default, `cosign` only after a passed statistical gate, automatic demotion, fail-open on any Laya failure — see [skill fit](../docs/typed-decisions/skill-fit.md). The router ships in `hooks/hooks.json` for Claude and Codex as an opt-in entry, off by default (`~/.local/share/rhize/skill-router/config.json`). Codex runs it on user threads only and stays in shadow. Companion tools: a Laya keep-warm agent, a learn-harvest feed, and a prospective weekly router evaluator. The optional local Laya shadow scorer ranks verified Context Pack candidates without changing inclusion. Set `RHIZE_LAYA_GRAPH_SHADOW=1` and pass `--decision-task` to a native pack preview; see [Context Pack](commands/context-pack.md). No real relevance or task-benefit result is established.

The [typed decision pilot](../docs/typed-decision-layer.md) also scores bounded skill and workflow shortlists, governed graph query results, and source-bound retention candidates. All scores remain private shadow evidence; existing selectors and protected context continue to decide.

The [development benchmark](../evals/typed-decision/README.md) versions critical-decision
accounting, reports class support and uncalibrated reliability by candidate count, and freezes
its majority comparator on tuning data. Separate deadline replay retains late/timeout/busy/invalid
attempts; grouped menu rotations test order sensitivity without inventing independent samples.
Task-trial reports add task-cluster uncertainty and optional digest-bound cost/exposure evidence.
These measurements do not change a live deadline, registry mode, credential policy or acceptance.

Compression scores now identify their heuristic basis and leave semantic fidelity unverified;
an exact structured-field helper checks supplied frozen constraints separately from prose scores.
Workflow reports expose latest execution/validation/capture statuses and bounded terminal reasons,
with malformed receipts excluded before aggregation. Worker-packet conformance tests preserve
explicit constraints, failure evidence and source identity while excluding unrelated context.

## Laya advise mode

The registry (`catalog/decision-registry.json`) now holds nine decisions and a fourth mode, `advise`: a labelled,
uncalibrated Laya recommendation shown next to the incumbent path, which stays authoritative. Every decision
ships in `shadow` and moves only through the baseline gate (a paired Clopper-Pearson test against the majority
baseline on at least 30 promotion cases; critical decisions also need at least 10 critical cases and zero critical
misses) or an operator pin. The 200-label floor no longer applies to workflow fit. Nothing is in `advise` until it
is earned. `credential-procedure` is manual-only and never reaches `advise`.

- `scripts/workflow_selection.py context` adds a `layaAdvice` object for `workflow-fit`; `recommend-procedure --id ID`
  (recall hits as `{"hits":[...]}` on stdin) asks `procedure-pick`; `decide --decision reuse|adapt --procedure ID`
  records the outcome. Details: [workflow selection](docs/workflow-selection.md).
- `hooks/skill-router.js` appends one `advise` line for skill fit when Laya disagrees; the cosign branch is unchanged.
- `scripts/typed_decisions/choice_labels.py run [--decision D] [--max-cases N] [--dry-run]` labels choice records
  and applies critical-miss demotion; `evals/typed-decision/decision_cycle.py run` dispatches on `gateKind` and runs
  the advise pass (`--no-advise` skips it); `scripts/typed_decisions/scoreboard.py render` shows one row per decision.
- The shared stdlib client `scripts/typed_advice.py` is byte-identical in Context Manager, Dev Flow, Ops and
  Project Launcher (drift-tested). Plan: [advise everywhere](../docs/superpowers/specs/2026-10-16-laya-advise-everywhere-plan.md); matrix and gates:
  [typed decision layer](../docs/typed-decision-layer.md#earned-authority-registry).

## Workflow decision measurement pilot

The opt-in [workflow pilot](docs/decision-pilot.md) connects existing workflow opportunities to
background local Laya scores, a human review queue and evidence-bound task outcomes. Reports count
missing capture and usage explicitly. The bounded research coordinator waits for reviewed labels,
freezes development candidates for review, and never promotes live behavior or runs holdout.

Richer labels use the versioned taxonomy importer, `scripts/pilot_labels.py`: family, phase,
areas, risk stratum and routing choice, with `human_adjudicated` or `ai_model_reviewed` basis. A
private, revocable label policy decides which bases research may use; the default is human only.
Current v3 research defaults to 30 explicit accepted labels (bounds 20..10000), replays sealed
requests through one versioned envelope, and records collection-source provenance. Frozen v2
runtimes retain their own 200-label and coverage gates. The majority-baseline promotion gate is
separate from development search; `pilot_cycle.py --shadow-only` prepares a candidate without
evaluating promotion, spending an attempt or changing a registry mode. Results that include
model-reviewed labels are marked exploratory. See [taxonomy
labels](docs/decision-pilot.md#versioned-taxonomy-labels).

`scripts/pilot_autolabel.py` is the daily AI labeling step: two independent no-tools annotators
(Claude and Codex, subscription CLIs only, no API-key fallback) classify eligible v2 decisions from
redacted local transcript context, a Claude reviewer settles the agreed cases, and the result is
imported with supersession, which replaces family-derived AI choices with explicitly judged ones and
archives the old record (never a human label). The streaming reader admits regular transcripts up
to 512 MiB; larger files stay unavailable, and exact prompt/session bindings remain mandatory.
Transcript context is redacted whole and limited to
user-typed turns, Codex runs in a private `CODEX_HOME` with only its login, and `import-run` imports
a saved run. Credential suffix patterns retain anchored runtime matches and reject whitespace
restarts and overlong first segments before backtracking during diagnostic searches. The adversarial
regex timing limits remain unchanged. Known residual: Codex still receives the names and descriptions of the skills under
`$HOME/.agents/skills` (about 15K characters). The definitions it embeds are in
[workflow-taxonomy.md](docs/workflow-taxonomy.md). See [daily AI labeling](docs/decision-pilot.md#daily-ai-labeling).
The subprocess transport retries temporary nonblocking pipe backpressure within the existing
deadline, preserving partial writes, stream guards and output limits.

Case preparation runs in a separate read-only process bounded by the run's remaining deadline.
A stalled transcript scan is killed and reported as `selection_deadline_exceeded`, with no model
calls, labels or attempt-ledger writes. Native authentication probes share the remaining run budget;
probe timeout, malformed response and launch errors are distinct from a verified missing subscription
login. Existing completed cases and original failed runs remain preserved; source qualification does
not establish a future scheduled run's completion.

Failed model calls retain bounded, redacted stdout/stderr in private `call-*/failure.json` receipts. Both labelers report `callFailures` by error tag; skill-fit archives only these receipts under `skill-fit/labeling/failed/` before removing transient CLI files. A fresh successful probe does not erase an earlier failure or establish label acceptance.

The default loopback skill-fit client uses Node's direct HTTP transport, avoiding cold global-fetch initialization inside the 800 ms deadline. It retains identity-before-prompt, redirect refusal, capped responses, abort cleanup and proxy checks, and rechecks the monotonic deadline after decoding.

The separately enabled v2 cohort uses bounded task intent instead of prompt keywords. Context
is sealed before the incumbent consultation/selection; background events and continuations have
explicit dispositions, while missing or conflicting context remains visible. Catalog consultation,
catalog match and actual execution are separate facts. Reports preserve v1 results and add v2
coverage plus a deduplicated daily review packet. The explicit `decision_measure.py` check wrapper
records real exit status, duration and output hashes without turning a passed check into task
acceptance. Human adjudication and native host reload/trust remain separate requirements.

Fresh shadow-v2 receipts record whether the request came from a native hook, a direct
submission, or a failed capture. A direct submission may be a scheduler summary. Its private
copy can verify a scheduled reference but never supplies user text for scoring or labeling.
An incomplete historical link preserves the new turn's own context and defers measurement.
See [request provenance and recovery](docs/decision-pilot.md#source-bound-request-context-and-capture-errors).

Fresh v2 hooks also seal a bounded, redacted original request in a private snapshot before
consultation. Add up to four `--context-id EARLIER_OPPORTUNITY_ID` flags to the enum `context`
command when an earlier user request supplies material context; links require verified earlier
requests in the same session and do not change routing ancestry. Missing material context stays
deferred. Recognized ECC observers require launcher flags plus canonical session/transcript
bindings; prompt text or a working directory alone cannot trigger exclusion. Native transcript publication may follow the
hook; the labeler allows this only within the existing 60-second observation window, with exact
session and request bindings still required. Codex multipart text (including screenshot captions) is concatenated exactly as the native hook captures it; Claude text blocks retain newline separation. Image bytes never enter label packets.

Reports add a collection funnel by host, event kind and immutable source cohort, with bounded
capture error codes and explicit event/task denominators. Labels report source partitions;
research still validates the exact collection source. Retain frozen runtimes for historical
cohorts rather than pooling labels across releases. Capture and review readiness do not establish
routing accuracy or task benefit.


### Local development and operational diagnostics

Keep scheduled workflow research in `--shadow-only` when execution must remain shadow. This does
not change skill-fit's separately earned Claude cosign mode or Codex's shadow-only evidence.
The scoreboard preserves cumulative host metrics and adds live counts since the validated
keep-warm epoch; small samples and post-epoch rates do not prove causal recovery. It never resets
counters. The AI labeler keeps exact known no-tools Code Mode startup notices as
`codexLockdownNotices`; unexpected Codex warnings reach both the call record and run summary.
Tools remain disabled, and auth write-back warnings still require operator attention.

## Local inference admission

The shared Python transport keeps immediate admission by default. Background development
research may opt into at most 2,000 ms of admission waiting inside its existing request
deadline. The local service must support that header; no request is retried. Native routing
and operational deadline benchmarks retain their existing budgets and default admission.
Waiting and unavailable responses do not establish model speed, acceptance or earned authority.

Fresh terminal and local macOS Claude Code Desktop sessions can participate in the opt-in skill trial. Half see ordinary routing alone. The working agent can challenge Laya or choose neither. [Study and measures](../docs/typed-decisions/claude-skill-advice-study.md).

New study sessions exclude Claude metadata, relay and wake prompts and Codex follow-ups within an open task from first-task selection. The private turn records the reason. Ordinary suggestions still work. A completed Codex turn containing multiple user messages stays ungraded.

Codex can join a matching trial in fresh interactive Desktop or CLI threads. Both hosts keep their usual recommendations and shadow authority. An optional alternative can appear only in the live group. Codex records stay separate and require completed native turns for outcome review. [Codex setup and evidence](../docs/typed-decisions/claude-skill-advice-study.md#matching-codex-trial).

[Compare relationship hints](docs/skill-advisor.md) on reviewed development tasks for Claude and Codex. The separate command holds the candidate list constant and reports host coverage. It has no live hook or study writer. Newly built local indexes also keep observed next steps in chronological order.
