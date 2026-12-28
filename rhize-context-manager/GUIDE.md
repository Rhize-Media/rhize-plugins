# rhize-context-manager — User Guide

## Routing scope

Tool-design routing uses its specific `tool-design` topic; generic `context-engineering` no longer contributes a declared match. Skill instructions and explicit-name routing are unchanged. This precision candidate passed the static routing harness; prospective paired real-traffic evaluation must still check false fires and legitimate recall.

## What problem does this solve?

Long agent sessions degrade: context fills up, the same knowledge gets injected twice by
competing tools, and nobody remembers which memory layer a fact lives in. This plugin
makes the context stack *legible* — one place that knows every layer, routes knowledge to
the right one, and health-checks the whole thing.

## When to reach for what

The weekly doctor's [optional coverage review](docs/context-doctor-review-2026-11-12.md)
is current through February 15, 2027; unavailable optional checks remain visible. A sign-in
near its end shows as `refresh_expiry_soon` without failing the weekly check.
The weekly check can report to Sentry, to the n8n heartbeat intake, or to both; each prints its
own line per phase. Start with the heartbeat in `advisory` mode, then switch it to `required`
and turn the Sentry monitor off ([rollout and rollback](docs/context-doctor.md#rollout-and-rollback)).

- **"Which tool should hold this knowledge?" / "set up context tooling for this repo"**
  → the `context-stack` skill answers routing questions.
  *Example: "Where should the client's evolving pricing decisions live, and what may be previewed?"*

- **"Is the context stack working?"**
  → `/context-doctor` runs bounded, read-only checks and preserves its calculated report.
  Headroom checks the installed CLI, exact offline table output, MCP tool discovery,
  retired proxy settings and the latest weekday harvest. An idle port 8787 is expected.
  A preventive quota guard is a warning until its reset. Afterward, look for a new
  session and persisted observation. Missing activity leaves recovery unknown.
  It distinguishes a measured problem from a check that could not run. Its capture check
  reads actual observation timestamps against session activity; a quiet week is unknown.
  `capture_auth_invalid` calls for supported Claude Code sign-in; `capture_quota_paused`
  preserves the quota guard and buffered work until allowance recovers. Historical errors
  and expired cooldown flags alone do not establish a current authentication/quota hold.
  Expiry checks distinguish refreshable access tokens from login expiry. Each run is
  saved privately; only a compatible completed run can supply the next delta.
  Optional OpenWolf, unsupported adapters, and the host harness audit remain explicit
  coverage gaps. The scheduled pilot has a separately configured external watchdog.
  [What each check proves and how monitoring works](docs/context-doctor.md).

- **"Set up context tooling for this repo" / "which layers should this repo actually run"**
  → `/context-setup` — scans the repo to infer its type, checks which stack layers are
  actually active (via the same probes as `/context-doctor`), proposes a tailored
  enable/disable list with one-line reasons (e.g. "disable Serena — CodeGraph is already
  indexed here"), and on your confirmation writes the decision to
  `~/.claude/rhize-context-manager/stack.config.json`. It only touches that config file —
  it won't install a tool or wire a hook for you; for hook wiring across plugins, run
  `/rhize-core:setup`.
  *Example: "Run /context-setup on this repo — I want to know if OpenWolf is worth it here."*

- **"Start / where were we / begin a new session"**
  → `/start` — the session-opening bookend. Surfaces `STATE.md`, sprint/registry
  freshness, active work, and (Step 0) any skills the compiled skill-map flags as
  relevant to this repo's stack, before suggesting a next action.
  *Example: "Let's start — where did we leave off?"*

- **"Context is getting heavy / session feels slow / where were we mid-session"**
  → `/context-hygiene` — mid-session cleanup: assesses what's stale vs. active,
  proposes what to drop, and writes a checkpoint summary so a soft/hard reset
  doesn't lose the thread.
  *Example: "This session's dragging — run /context-hygiene."*

  Both bookends, plus general session/memory/hygiene questions, are also covered by
  the `context-engineering` skill (moved here from rhize-devflow; all prior triggers
  still work).

- **"Done / finished / ready to commit / wrap up"**
  → `/done` — the session-closure bookend. If this session changed code **and**
  `rhize-devflow` is installed with its `/review` command available, `/done` delegates to
  the fully qualified `/rhize-devflow:review` (Dev Flow's production merge/release gate,
  which routes to its independent verifier subagent for non-trivial changes) rather than
  grading its own work. Without Dev Flow installed, or when no code changed this session,
  `/done` runs — and explicitly discloses — a minimal local fallback checklist instead; it
  never silently skips review or blocks session closure on Dev Flow's absence. Either path
  ends with a `STATE.md` update before commit.
  *Example: "I'm done with this fix — wrap up the session."*

- **"What will this change affect?" / "map this before implementing"**
  → `/rhize-devflow:impact-map` (Dev Flow owns this command; install `rhize-devflow` alongside
  this plugin) — when the repository already has CodeGraph, it queries that first for current
  symbols, callers, tests, and dependency paths. It then creates a semantic impact map for the
  intended behavior, invariants, planned code, operational effects, acceptance tests, and
  explicitly unaffected paths. After implementation it syncs CodeGraph and reports whether the
  graph, diff, and map are in sync. Without `.codegraph/`, it falls back to `rg`; it never indexes
  a repository without the owner's decision. This plugin's own `/impact-map` command is
  deprecated — it just points you to the command above (see the
  [README](./README.md#commands) for why).
  *Example: "Run /rhize-devflow:impact-map for this sponsor lifecycle change, then reconcile it
  after the fix."*

- **"Build a compact source pack for this task" / "inspect compiled context"**
  → `/context-pack` — a local-only preview for Python, JavaScript, TypeScript, and mixed targets.
  Give it one or more target files, or a task query; it uses CodeGraph first only when an existing
  `.codegraph/` is healthy/current, otherwise uses deterministic `rg`, records why each
  FULL/INTERFACE entry was selected, and fails closed
  on dynamic or stale dependencies. `verify-pack` must receive both the manifest and its private
  prompt and pass their identity/content checks before reuse after any edit. The
  optional `--impact-map .claude/plans/<name>.md` bridge adds semantic terms and source-file seeds
  while recording only hashes/counts. Claude Code auto-wires the selector/finalizer hooks; Codex
  exposes the same host-neutral runner through the `context-pack` and `context-experiment` skills
  and must invoke it explicitly. Strict config disables all providers by default. Canary mode stays one-shot; explicitly enabled
  continuous local mode stays live only after evidence-backed success and freezes on every
  incomplete/failed/stale/malformed terminal state. No network provider is enabled by this command.
  *Example: "Run /context-pack for the account sync target, inspect the reasons, then verify it
  before using it in review."*

- **"Assemble context from several memory sources" / "show memory conflicts"**
  → `/memory-context` — a private, explicit preview that preserves source authority, scope,
  conflicts, TTL, and unavailable adapters. It never scrapes host transcripts, executes recalled
  procedures, writes back, or injects automatically. Verification requires an explicit current
  source-ID/revision map; omission is a non-reusable failure, not a skipped freshness check.
  To discover what is available first, ask: *"Show a small topic catalog from these approved
  sources, then expand only the records relevant to this task."* The opt-in catalog shares the
  existing private store and counts its overhead in the context budget. Prefer direct preview
  for short/known sources; skip memory for self-contained tasks. The initial synthetic comparison
  found both savings on long bodies and overhead on short ones, so automatic use remains disabled.
  See the [catalog walkthrough and limits](skills/memory-context/references/awareness.md).

- **"Turn this into a knowledge graph"** → `/graphify` (now served from this plugin —
  remove any stale copy at `~/.claude/skills/graphify` to avoid double-loading).

- **"We need queryable long-term memory with relationships and time"**
  → use the `graph-memory` ontology and bounded offline hygiene contracts (`/graph-memory` runs
  `validate`, then offers a private `preview`); the `graphiti-memory`
  skill is historical design context only. Graphiti was not implemented and must not be installed
  or routed as a fallback. Live Neo4j projection isn't turned on yet — today you get validation
  and private previews, not a queryable live graph.

- **"Review these possible duplicate graph entities" / "reverse this SAME_AS decision"**
  → use `graph-memory` (`/graph-memory-review` in Claude) to inspect capability. The in-process
  lifecycle tests enforce proposal-only consolidation, leases, previews, CAS, enumerated rationale,
  reversal blockers, and actor-effective ACL lanes (`current review ACLs ∩ authenticated actor
  ACLs`). An actor authorized for several lanes cannot widen a narrower review or observe hidden
  members/dependencies through its preview or ledger. Shared state is not configured yet, so Claude
  and Codex receive the same structured unavailable response and must not invent a ledger or claim
  acceptance.

- **"Preview why we approved this release/experiment/task effect"**
  → use `graph-memory` (`/graph-decision` in Claude) with a typed adapter from the owning workflow.
  The offline release validates private, source-bound previews but does not record or publish them.
  Record/explain/impact/precedent/correction operations report `unavailable` until that durable
  projection ships — never invent a local fallback ledger in the meantime. Claude and Codex use
  the same CLI and
  [adapter contract](skills/graph-memory/references/typed-decision-adapters.md).

- **Deep context-engineering questions** (why does quality degrade at 100k tokens? how
  should I compress? where should a learning be stored?) → the curated library:
  `context-fundamentals`, `context-degradation`, `context-compression`,
  `context-optimization`, `memory-systems`, `filesystem-context`, `tool-design`,
  `learning-curation`. (Budgeting/retrieval/compaction live in ecc by design.)

- **"Harvest what we learned" / "refine our skills from real sessions"**
  → the refinement pipeline: `/learn-harvest` collects signals (headroom learn dry-run,
  claude-mem observations, skill-monitor snapshots) into a queue; `/skill-refine review`
  is your triage pass (it starts from the read-only `scripts/refinement_backlog.py report` ranking);
  `/skill-refine run` drains triaged entries through skill-forge
  `evolve` — gate-passing SKILL.md edits auto-promote, anything touching scripts/hooks
  HOLDs. The `refinement-pipeline` skill documents the trust model.
  *Example: "Run /learn-harvest across all sources, then let's review the queue."*
  (The `all` argument means all three **sources** above. Headroom stays scoped to the
  current project — it is never passed `--all`, which would sweep every discovered
  project and take minutes instead of seconds.)

  **Why the queue doesn't fill up with the same lesson twice.** Entries are de-duped by a
  hash of their text, so a fact reworded slightly used to sail through as "new" — on
  2026-08-14, 3 of 5 headroom findings were restatements of things already written into
  CLAUDE.md. `/learn-harvest` now runs a content filter before it appends: anything whose
  substance is already in CLAUDE.md or in an existing queue entry gets dropped, and
  anything that *looks* like a repackaging of known facts is kept but tagged so you see it
  at triage. Every decision it makes is written to
  `~/.claude/context-manager/harvest-logs/<date>-filter.txt`, so a quiet harvest is never
  ambiguous — you can always read back exactly what was dropped and why.
  *Example: "Why was today's harvest only two entries?" → open that day's filter report.*

## Where your data lives

Context Manager stores what it learns about your sessions in your home folder. It can contain prompt text, so keep it private.

| Folder | What's in it | Safe to delete? |
| --- | --- | --- |
| `~/.claude/context-manager/` | Skill maps, suggestion log, refinement queue | Yes; maps rebuild |
| `~/.claude/rhize-context-manager/` | Your stack settings and experiments | Yes; rerun `/context-setup` |
| `~/.local/share/rhize/` | Opt-in pilots: typed decisions, workflow selection, memory previews | Yes; turns history off |

Override variables and the commands that create each folder: [README](README.md#where-your-data-lives).

## Tips

- After installing a plugin, run `python3 rhize-context-manager/scripts/build_local_skill_map.py`
  and read the `name collision` lines. Each one is a skill name shared by two origins, such as a
  rhize skill and a third-party skill. The host may pick either one when you name the skill
  without its plugin. Settle it in `learning-curation` by renaming the skill or declaring
  `extends`. The report never renames or hides anything itself. It also covers skills synced from
  your claude.ai account. A clash with one of those, such as `context-compression`, is usually two
  unrelated skills that happen to share a name; hosts keep them apart by prefix (`anthropic-skills:` vs
  the plugin name).
- Run `/context-doctor` when adopting a new repo or after installing/removing any stack
  tool — overlap problems appear at those boundaries. Follow up with `/context-setup` to
  act on anything it flags.
- The three generalized hooks under `skills/context-engineering/hooks/`
  (`session-init`, `duplicate-check`, `pre-commit-guard`) are opt-in — listed in
  `setup/manifest.json`, not auto-wired. They need `COMPONENT_REGISTRY.md` /
  `CURRENT_SPRINT.md` to be useful, so they're per-repo, not global-default.
- `context-experiment-selector.js` and `context-experiment-finalizer.js` are auto-wired for Claude
  Code and no-op while capabilities are disabled. Current Codex supports native plugin hooks;
  older versions use the same host-neutral runner through explicit skill invocation. Remove older manually wired
  Claude entries when updating; duplicate calls are state-safe but waste local provider work.
- `skill-router` (`hooks/skill-router.js`, also opt-in via `setup/manifest.json`) ranks the
  prompt against the compiled skill-map's topic/stack tags, so a newly tagged skill routes
  without a hook edit. Matching folds plurals on both sides ("Obsidian Base" meets
  `obsidian-bases`), and a 3+-word skill name missing one word adds a half-weight partial
  signal unless some skill's full name matched — see `docs/skill-map/query-layer.md`'s
  "Router matching rule". It needs `scripts/build_skill_map.py
  --install` to have run at least once (installs the artifact to
  `~/.claude/context-manager/`); with no artifact present it fails silently and suggests
  nothing. Installed (third-party, non-rhize) skills get no real tag edges, but can still
  surface a suggestion via half-weight, best-effort `tag-inferred` router signals (those live
  only in `skill-map.indexes.resolved.json`, so they need `scripts/build_local_skill_map.py`
  to have run on this machine, which the weekly skill audit does) — see
  `docs/skill-map/edge-semantics.md`'s "Inferred router signals for third-party skills" for
  how those are inferred and why they can never outrank a declared match.
- `session-disclosure` (`hooks/session-disclosure.js`, auto-wired — not opt-in) is the one
  hook that prints a stack-aware skill banner at session start: it fingerprints the repo (a
  `next.config.*`, `sanity.config.*`, `vercel.json`, or `.obsidian/` on disk) and lists up
  to 8 skills tagged for that stack — silent in repos with none of those markers, same map
  dependency as `skill-router`. It replaced four separate per-plugin banners (seo-aeo-geo,
  obsidian-second-brain, project-launcher, rhize-devflow); see the
  [README's Hooks section](./README.md#hooks) for that lineage.
- `remediation-suggester` and `next-step-suggester` (`hooks/remediation-suggester.js`,
  `hooks/next-step-suggester.js`, both auto-wired — not opt-in) are the runtime layer that
  acts on the skill map's relationship data. After a failing `Bash` command, the first hook
  matches the output against the skill map's `remediates`/`condition` data and suggests a
  fix (e.g. "Build failed — the ecc:build-error-resolver agent remediates build-failure", or
  "Tests failed — the superpowers:systematic-debugging skill remediates test-failure"). After any
  `Skill` invocation, the second hook suggests the usual next step from that skill's
  `precedes` (or, absent one, a mined `follows`) edge — e.g. after `write-prd`, "the usual
  next step is grill-prd". Both need `scripts/build_skill_map.py --install` to have run at
  least once, same as `skill-router`; with no artifact present they fail silently.
- All five map hooks (`skill-router`, `session-disclosure`, `remediation-suggester`,
  `next-step-suggester`, `agent-brief-router`) log each fired event to
  `~/.claude/context-manager/suggestion-log.jsonl` — ids/hashes/lengths only,
  never prompt or brief text — so "was this suggestion actually followed?" is
  measurable. The first four share one row shape (`{hook, suggested, ...}`);
  `agent-brief-router` logs a different one (`source: "agent-dispatch"`, no `hook` key — see
  below). Run `python3 scripts/suggestion_log_report.py` (repo root) for per-hook
  acceptance/ignore rates plus the agent-dispatch section (named-rate, candidate-present,
  candidate-miss rate); the skill-graph eval suite (`evals/skill-map/`) builds on the same log.
- `agent-brief-router` (`hooks/agent-brief-router.js`, opt-in via `setup/manifest.json`,
  matcher `^(Agent)$`) measures, per outgoing subagent dispatch, whether the brief already
  named a skill (via "Invoke `<plugin:skill>` first") that the router index would also have
  suggested for its content. It's a measurement instrument, not a router — a PreToolUse hook
  fires only after the brief is written, so it can't fix the dispatch it's observing, only
  inform the next one. Read the numbers via `suggestion_log_report.py`'s agent-dispatch
  section (above). Enable it the same way as `skill-router`, via `/rhize-core:setup` or a manual
  `.claude/settings.json` entry keyed `agent-brief-router`; a one-line next-dispatch advisory
  exists behind `RHIZE_AGENT_BRIEF_ADVISORY=1` but stays off until the logged data has been
  reviewed. See `docs/skill-map.md`'s "Agent-dispatch surface" section for the spike verdicts
  and known limitations (Workflow `agent()` calls and scheduled tasks bypass this hook
  entirely — by design, no hook covers them).
- Two more opt-in hooks live directly under `hooks/` (moved here from
  `rhize-devflow`): `refinement-pipeline__refinement-detector.sh` (prompt-keyword
  detector) and `refinement-pipeline__session-end.sh` (Stop-hook session-stats prompt).
  Both are now also in `setup/manifest.json` (ids `refinement-detector` /
  `refinement-session-end`), so `/rhize-core:setup` can wire them the same as the others —
  see README.md's Hooks section for the manual `.claude/settings.json` snippet if you're
  wiring without `rhize-ops`.
- The third-party skills are safety-gated snapshots; `npx @rhize/skill-forge watch`
  tells you when upstreams have moved.
- Graphiti was not implemented. Neo4j is available, but its live semantic-memory adapter isn't
  turned on yet, even though the ontology and private offline hygiene contracts already exist;
  `memory-context` is preview-only in the meantime.

## Troubleshooting

- **Codex reports a missing `memory-opportunity-*.py` hook or repeats the error at Stop** →
  Codex runs marketplace plugins from a versioned cache root. Start a fresh task after the plugin
  update so it loads the current hook definition. Failed measurement entrypoints now emit a bounded
  warning and retain private health diagnostics, while allowing your task to finish. From the plugin
  root, run `python3 scripts/memory_context/hook_runtime.py status` to distinguish a failed capture,
  failed answer worker and unavailable diagnostics. Successful runtime health alone does not prove
  A/B capture; inspect receipts with `opportunity-status`. Review and trust the hook definition after an update;
  installing a plugin does not grant hook trust.
- **`/impact-map` is unknown, or only shows a deprecation notice** → the executable command is
  `/rhize-devflow:impact-map`; install/update the `rhize-devflow` plugin, then start a new session.
  This plugin's own `/impact-map` is a deprecated adapter that only points you to the command
  above.
- **/graphify fires twice or behaves oddly** → you still have the old user-level skill;
  delete `~/.claude/skills/graphify`.
- **Doctor says a layer is "dead" that you expect alive** → check the tool's own logs
  first (the Headroom phase in the latest weekday harvest, claude-mem dashboard `localhost:37777`, `.wolf/`
  ledgers) before reconfiguring; the doctor is read-only and only reports.
- **Duplicate context injection** → per the coexistence policy, prefer dropping the
  per-repo memory layer (OpenWolf) over the global one (claude-mem) unless the repo
  actively uses OpenWolf's correction hooks.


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

## Learn faster from paired measurements

Configure memory opportunities once for the workspaces you want to measure. Claude and Codex
then collect paired retrieval results when a prompt concerns prior context, procedures, source
verification or similar work. Every measurable test requests Arm A and Arm B; missing or failed
arms stay incomplete. The isolated answer worker answers the same bounded question twice without
replaying your real edits or deployments. Default automatic allowance is 12 whole pairs per host
per UTC day, with one worker and a bounded queue. This consumes existing subscription quota.

Run the ten-case personal-work gauntlet for quicker feedback; it covers your recurring work
patterns but is curated, not recorded historical performance. Natural task completion is not a
correctness grade. See [setup, commands and interpretation](skills/memory-context/references/paired-evaluation.md).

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

For credential work, the separate `credential-procedure` decision can select a fixed CLI procedure at
task intake and later tool calls. It defaults to shadow; active guidance requires explicit,
audited activation bound to the current policy, instrument and known local checkpoint.
It also has fixed procedures for renaming or deleting a Keychain item, which say to list every reader before the change. It never authorizes a tool call or clears Dev Flow's Keychain GUI deny. See the reference below
and `docs/handoffs/credential-workflow-activation.md` in the marketplace checkout.

See [workflow selection](docs/workflow-selection.md) for the opt-in shared Claude/Codex
UserPromptSubmit selector, private opportunity/decision/outcome receipts and explicit local
skill-source allowlist. Metadata recall uses the supported procedural-memory launcher and
never executes registry artifacts. Recommendation, selection, execution, validation and capture
are separate events; no-match and unfinished opportunities remain in the denominator.

`memory-context preview --procedural-launcher /absolute/installed/launcher.sh` opts into the
bounded offline metadata bridge. It refuses mixed procedural snapshots; missing or old runtimes
remain unavailable. The existing preview-only injection/write-back policy is unchanged.

## Host attribution

For the local Laya pilot, Context Manager can score bounded workflow shortlists,
authorized graph results and source-bound retention candidates. Enable only the
specific shadow flags in [the pilot matrix](../docs/typed-decision-layer.md); the
incumbent selector, ACL and protected context remain authoritative. Use private
receipts and adjudicated decisions before calling a routing hit an improvement.

For development comparisons use the [typed benchmark guide](../evals/typed-decision/README.md).
Critical abstentions and wrong decisions are separate counters under versioned metric semantics;
they do not prove an unsafe action occurred. Check class/label/group support and the frozen
tuning-majority comparator beside recorded Arm A. `operational.py run` accepts the actual caller
deadline and pinned runtime evidence, keeps every failure in its denominator, and measures the
shared loopback client rather than native-host scheduling. `menu-panel` preserves menu-order
identity and connected groups. Keep these replays off locked holdout/promotion data. Task-trial
intervals cluster fixture variants by task; unknown costs, exposure and acceptance stay unknown.

`workflow_selection.py report` includes latest stage-status and terminal-reason counts without
echoing private evidence text. Invalid receipts do not partially update valid aggregates. The
compression evaluator's `scoring_basis: heuristic` and `semantic_verified: false` apply even to
high scores. Use `check_structured_constraints` only to compare separately supplied frozen scalar
fields; exact equality does not establish natural-language instruction following or permission.

Skill fit is different: the skill router's Laya co-sign is governed by the earned-authority
registry (`catalog/decision-registry.json`, state under `~/.local/share/rhize/typed-decisions/`),
not an environment flag. It ships in `shadow` (the router's output is unchanged; one private
decision record per eligible prompt), and only a passed frozen cohort gate promotes it to
`cosign`, where a router suggestion is shown only when Laya independently picks the same skill.
Any Laya failure emits today's output byte for byte. The hook needs a host timeout of at least
8 s. Inspect, pin or roll back with `scripts/typed_decisions/decision_registry.py`; the operator
guide is [skill fit](../docs/typed-decisions/skill-fit.md).

Registry JSON-schema validation includes the common entry shape for named decisions and requires
a known revision and null cohort for credential-procedure cosign state.

**Advise mode.** Laya can now also give one labelled recommendation (not a decision) for workflow fit, procedure
pick, skill fit and the other registry decisions, but only once a decision has beaten its majority baseline in the
gate; everything starts and stays in `shadow` until then, and nothing is in `advise` today. To see it: run
`scripts/workflow_selection.py context` (look for `layaAdvice`) or pipe procedural-memory recall hits into
`recommend-procedure --id <opportunity>`, then record what you did with `decide --procedure`. The daily labeler
(`choice_labels.py run`) and cycle (`decision_cycle.py run`) feed the gate. See the
[advise-everywhere plan](../docs/superpowers/specs/2026-10-16-laya-advise-everywhere-plan.md) and the [typed decision layer](../docs/typed-decision-layer.md#earned-authority-registry).

The router is wired into `hooks/hooks.json` for both Claude and Codex as an opt-in packaged entry. To enable it, write `{"schemaVersion":1,"enabled":true}` to `~/.local/share/rhize/skill-router/config.json`. If you previously added the router to `~/.claude/settings.json` by hand, remove that entry: until you do, the packaged copy defers to it, so the router still runs only once. Codex asks you to trust the new hook through its own trust prompt. Codex runs the router only on your own threads, never on guardian reviews, subagents or automations, and keeps skill fit in shadow until a Codex-specific gate exists. Skill fit also has three companion tools:
- `laya_keepwarm.py` keeps the local Laya model warm while you work;
- `harvest_signals.py` turns decision evidence into `/learn-harvest` review candidates;
- `evals/skill-map-routing/real_traffic.py` proves a router change on traffic recorded after the change was frozen, before anyone merges it.

Workflow host attribution uses native host signals and reports conflicts as `unknown`. An inherited `CODEX_THREAD_ID` alone does not identify the child host. Native canary harnesses must clear inherited host/session markers before launching either CLI; unknown attribution is never counted as Claude or Codex evidence. The advisory labels its opportunity ID explicitly.

For a measured graph/code relevance pilot, the native Context Pack command can add an opt-in local Laya shadow score after source verification. It keeps all deterministic pack entries and records a private Arm A/B score receipt. See [Context Pack](commands/context-pack.md).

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
Temporary pipe backpressure is retried within the existing call deadline. It does not change
the no-tools policy, output limits, label acceptance or scheduled-run authority.

Read-only case preparation runs in a separate process bounded by the remaining run deadline.
A stalled transcript scan is stopped with `selection_deadline_exceeded` before model calls, labels
or attempt-ledger writes. Native authentication probes share the remaining run budget; timeouts,
malformed responses and launch errors are reported separately from a verified missing login.

Failed model calls retain bounded, redacted stdout/stderr in private `call-*/failure.json` receipts. Both labelers report `callFailures` by error tag; skill-fit archives only these receipts under `skill-fit/labeling/failed/` before removing transient CLI files. A fresh successful probe does not erase an earlier failure or establish label acceptance.

The default loopback skill-fit client uses Node's direct HTTP transport, avoiding cold global-fetch initialization inside the 800 ms deadline. It retains identity-before-prompt, redirect refusal, capped responses, abort cleanup and proxy checks, and rechecks the monotonic deadline after decoding.

For v2, follow the prompt checkpoint in order: record the bounded task context, consult the
appropriate catalog, record the consultation, then select or decline an actual workflow. A catalog
search with no matching graph is still a consultation. Link a continuation to its existing task;
do not create another independent routing trial for a status update or background callback.

Wrap an already-required check with `decision_measure.py --id OPPORTUNITY_ID --timeout 300 --
COMMAND ...` to collect its real exit status and duration once. The command's result remains
authoritative even when capture is unavailable. This records a check, not user acceptance or
unavailable coding-agent token counts. Use the daily packet to inspect distinct cases, and use
explicit human adjudication only after reviewing the original task. See the [v2 lifecycle and
evidence contract](docs/decision-pilot.md) before opting in.

For scheduled work, submit the request once through the shared recorder and record
`scheduled` on that same opportunity. A later `requestContextStatus` of
`scheduled_submission` means the scheduler reference was verified. Only the current
native request can be scored. If the status is `incomplete`, continue the task with the
saved enum and leave that turn unscored. Keep every original link on a retry. A missing
historical request cannot be recreated. Investigate a binding error against the original
files before proceeding with measurement. Never rerun a job to repair a measurement.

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

The opt-in trial admits new Claude Code terminal or local macOS Desktop conversations. The private report breaks down assignments, suggestions and verified answers by surface and group. For activation and rollback, see the [Claude skill-advice study](../docs/typed-decisions/claude-skill-advice-study.md).

For a new trial, start a fresh request and let it finish before adding another instruction if you want a separately reviewable outcome. Claude relay and wake envelopes and detected Codex follow-ups are excluded from first-task selection. Earlier trial records retain their original eligibility.

The Claude-only lifecycle study hooks are packaged separately (and are not loaded by Codex). The existing Codex study CLI and saved evidence are unchanged.

With a matching Claude trial open, use `node scripts/skill_study_admin.js --codex start live END_IN_UTC` from Context Manager. Use the Claude end time. Run `python3 scripts/codex_study.py` to join completed local turns and return a review queue without group labels. To end Codex participation early, run `node scripts/skill_study_admin.js --codex stop`. Compare results separately. Neither an emitted suggestion nor a completed turn establishes task success.

To test whether skill relationships help, use the [standalone advisor comparison](docs/skill-advisor.md). Check eligibility on both hosts and inspect the common menu before scoring. The comparison uses separate inputs and cannot change trial assignments. Keep the installed version and resolved map fixed until trial closeout. When you next rebuild your local map, learned next steps follow the observed order and declared steps still take precedence.
