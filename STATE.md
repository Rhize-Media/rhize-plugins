# Project State

## Verified facts

- 2026-12-28 Eastern. The December 27 skill-fit host refusal matches the clean-main gate. Start features in linked worktrees. The optional post-checkout warning cannot detect later edits or protect an ongoing run from HEAD changes.

- 2026-12-28. Scheduled direct submissions can bypass native prompt hooks. Context Manager
  0.58.2 binds the origin at receipt creation and records historical gaps explicitly.
  An incomplete turn keeps its own enum for the next link. Verify adoption on a natural
  scheduled run after host reload. Preserve prior receipts and frozen research runtimes.

- 2026-12-27. A watchdog that matches filenames can miss a valid closeout and accept an incomplete file. Verify the exact same bytes under the canonical and alternate names using the actual reader. Check publication safety at the writer and record business outcomes separately.

- 2026-12-22. A Claude relay can reach the prompt hook before the native metadata flag is available. Codex can send several prompt events before a single completion. Filter prospective study inputs at submission and keep ambiguous completed turns out of independent review.

- 2026-12-18. On macOS, an exited Git group can return EPERM until the child is reaped. Confirm absence with a signal-zero probe. A denied probe or surviving group still fails.
- 2026-12-18. ICM is an authoring check shared by both hosts. Keep the authoritative record in its owning workflow. Source publication and each host's installed version require separate checks. A retained successful review can survive a later failed attempt.

- 2026-12-17. Weekly doctor 0.56.0 checks offline Headroom tools, routing and
  weekday receipts. The retry timer can expire before the preventive quota reset.
  Keep those clocks distinct. Confirm persistence after new session activity.
  Release the matching five-file scheduler pin alongside probe and test edits.

- 2026-12-15. Monitor ordered pairs store earlier then later. The previous resolved
  builder inverted the relationship consumed by the next-step hook. The producer-to-hook
  regression now checks forward order, silence in reverse and declared precedence.
  The relationship experiment compares identical options on common host inventories.
  Hold the live study and its installed sources stable. A dry run establishes input
  coverage only. Use separate independent task reviews before drawing benefit conclusions.
  Require an identical menu on each host before scoring. A common subset can hide host-only
  options. Keep resolved indexes fixed through closeout and verify 1.2.1 on the later rebuild.

- 2026-12-15. A Codex exec rollout can carry `thread_source=user`. The optional
  advice trial also checks creation time, originator, surface and session identity.
  Native UserMessage and task_complete evidence can join a completed task. Only
  a separate review can establish its quality. Package installation and first
  native exposure must be verified separately from source tests.

- 2026-12-15. ECC 2.2.3 global analysis looked like a material refactor because
  its template includes code examples and file-writing instructions. An isolated
  hook comparison with the observer launcher markers reproduced 59 instructions
  on the prior Claude hook and zero on the scoped fix. Required, mixed-prompt and
  existing write protections still apply. Recheck the whole normalized template
  if upstream changes it. Activation requires a separate closed-host update.

- 2026-12-07 Wave loan reconciliation skill candidate (rhize-ops 0.41.0, rhize-core 1.1.4): the 2026-10-23
  skill was re-applied onto main unchanged, with the published-skill count 76 -> 77, an eval entry
  (one positive, two near-miss negatives, three quality contracts) and a provenance entry. The four
  distributable files hold synthetic examples only. Source checks do not prove live browser behaviour
  in Wave; no live run was made for this candidate. The branch is stacked on the native Node evidence
  branch, so it merges after that one.

- 2026-12-07 native Node test evidence candidate (rhize-devflow 2.36.0): the unreleased 2026-11-17
  work was re-applied onto main. `node_test` invocations and optional `snapshot_files` scope are covered
  by unit tests on the host Node (pass, empty, early exit, skip, todo, fail, cancel, syntax error) and by
  scope and packet binding tests. The live Docker acceptance (`evals/test-evidence/run_acceptance.py
  --node-image`) was not run for this candidate, so no isolated native Node packet is claimed.

- December 4, 2026. A private impact map in its original linked worktree remained readable
  while the index lookup exited 1, the HEAD lookup exited 128, and the Git diff was empty.
  Dev Flow directs agents to read persisted plans from their owning checkout before preparation.

- 2026-12-04 readable agenda canvas (rhize-ops 0.39.1, marketplace 2.133.3): the first live run on a real Slack canvas worked (lock, plan, write, verify, empty rerun) and showed two things: the connector rejects an unanchored `append` (fixed before 0.39.0 merged) and the visible `[agenda:<hex>]` codes hurt readability. `meeting_agenda.py canvas` now carries each key as the whole fragment of one small linked dot after the text (new required `canvasUrl`), still counts legacy visible tags, and Jira recap rows lead with ✅ / 🆕 plus 🔧 for a Bug issue. Codex review through rhize-bridge agreed with changes (count in one representation, exact whole-fragment match, keep the row's own URL untouched, gate the hand conversion on a zero-insert rerun); all adopted. Not verified: how the dot renders in the Slack client (read back through the connector only).
- 2026-12-02 decision-memo follow-up (same unreleased rhize-ops 0.39.0; `bump_version.py --check --since origin/main` passes without a second bump): the skill now routes on any mention of a memo, except stress-testing (`decision-premortem`) and teammate handoff or agendas (`delegate-to-teammate`); new `/rhize-ops:memo [write|share|record|huddle]` alias; huddle mode reads only configured sources (optional top-level `memo.huddleSources`/`lookbackDays` in the delegate config) through the stdlib `scripts/huddle_notes.py` (`select` before opening, `parse` after; channel, exact participant set, or both). Checks: 12 new helper tests and 1 new schema test pass; the ops eval runner reports 7 skills, 33 cases, routing precision and recall 1.0 and 25/25 quality contracts; the targeted suites (rhize-ops, rhize-core, skill-map, config-lint, bump_version) pass 870 with 3 skips; config, skill-map staleness, setup-artifacts and render checks pass. Not verified: live model routing (the eval is a phrase proxy), the Codex picker spelling, and the parser against a live Slack canvas beyond one observed layout. Lesson: an unquoted `: ` inside a SKILL.md `description` breaks YAML and silently drops the skill's topic tags from the skill map; check with a strict YAML load.
- 2026-12-01 decision-memo candidate (marketplace 2.133.1): rhize-ops 0.39.0 adds `decision-memo` (adapted from an internal `wafm-memo` skill; one memo per decision, markdown note authoritative, Slack canvas pre-read for huddles, one linked agenda row, single Decision block) and the Slack-huddle venue rule for shared meeting agendas. `meeting_agenda.py` gains `canvas` (append/prepend-only plans with visible `[agenda:<32 hex>]` tags derived exactly like the Docs named ranges), `canvas-verify` and `canvas-lock` (local O_EXCL lock file, exit 3 when held, stale break only after 900 s with confirmation); the existing `window`, `jira` and `docs` behaviour is unchanged. The delegate config schema adds optional `venue`, `slackChannelId` and `canvasWriter`; a ready canvas agenda now requires `canvasWriter`. rhize-core 1.1.1 lists the skill in the shared evaluation catalog (76 skills). Checks: 13 new canvas tests and the schema venue test pass; the ops eval runner reports 7 skills, routing precision and recall 1.0 and 24/24 quality contracts; the targeted suites (rhize-ops, rhize-core, skill-map, config-lint, bump_version) pass 857 with 3 skips; the full suite passes 5,049 with 8 skips and 3 failures that also fail on an untouched checkout of the base commit in this shallow cloud clone (a missing baseline commit for two memory-context tests and a viewer cache test). Not verified: the canvas path against a live Slack canvas, including whether Slack's markdown read returns the tag brackets escaped (the helper accepts both forms). Lesson: `git stash` refuses intent-to-add entries, so prove a pre-existing failure from a separate worktree of the base commit.

- December 2, 2026. Delegate to Teammate reviews past delegations with a paginated Jira keys,
  summaries and statuses pass, then reads descriptions by selected key. A read-only connector
  check returned two distinct pages of two issues with no descriptions, then returned a
  description only for the selected issue. Treat an unfinished search as partial coverage.

- December 1, 2026 candidate: the sealed operational reader fixed receipt enumeration but the
  pinned research fingerprint still independently failed above 10,000 receipts. The reviewed
  adapter binds the research fingerprint to the same sealed cohort and bounds all seven sibling
  inventories. The pre-implementation audit counted 10,986 receipts and 9,348 snapshots; a later
  read-only sealed compatibility check covered 10,991 receipts in 7.31 seconds; sibling bytes
  totaled about 37.6 MB against the new 128 MiB aggregate limit, so byte growth can exhaust
  headroom before 100,000 files. The per-phase 30-second budgets also limit throughput.
  Fingerprint failure codes now survive the frozen coordinator catch; unknown runtime hashes
  and root overrides are refused. Historical missing/held coverage is not processing backlog
  (legacy zero pending, v2 one historical-source hold at inspection). Source publication does
  not activate this adapter; the explicit private operational binding and scheduled qualification
  remain separate. Lesson: verify every consumer's fingerprint and downstream reads, not only
  the shared inventory. `coordinator_contract_failure` masked `input_inventory_ceiling`.


- November 30, 2026. Claude Code Desktop marks both interactive and background activity with the same entrypoint. The local macOS worker also publishes a per-process registration with its birth time, session UUID and interactive kind. The amended skill-advice trial checks these fields before assignment and reports each surface by arm. In isolated real Desktop sessions, control showed only the incumbent. A live session offered a distinct SEO skill and captured “neither / wrong_question”. The original 512 KiB transcript window missed a 1.5 MiB single-turn transcript. The 8 MiB bound preserved same-turn verification.

- A native Claude verification captured a voluntary neither/wrong-question response to a genuine distinct Laya skill suggestion. Verification sessions are separate from trial data. The trial uses a session-level concurrent control and independent outcome reviews.

- The live Docs connector returns tab content with nullable named ranges and rejects legacy body fields in a tab query. The agenda helper accepts the flattened connector and native single-tab formats and refuses ambiguous multi-tab documents.

- Shared delegation agendas use the resolved recipient’s configured recurring series and shared document. Jira recaps use the previous eligible occurrence across those series, exact creation and Done-transition timestamps, and issue-level visibility for both editors. Release publication and live access checks are verified separately.

- 2026-11-23 combined evening release (marketplace 2.128.1): rhize-ops 0.36.0 adds `ghl-csv-import` (offline stdlib converter `rhize-ops/scripts/ghl_csv_convert.py`, consent-gated canary-first import guidance); rhize-core 1.0.15 lists it in the shared evaluation catalog (74 skills). The converter prefixes `'` to cells starting with = + - @ tab or CR, exempting only its own E.164 phones and declared-numeric negatives, and treats nan/inf in max/min columns as non-numeric (they previously crashed number formatting). The CI preflight candidate from 2026-11-17 and the Dependabot setup-python 7.1.0 / pytest 9.2.0 bumps ship in the same PR. skill-forge against the pre-release skill map: CAUTION, one MEDIUM `skillspector-partial` (one unresolved reference), top overlap 0.077; the earlier HIGH `skill-map-overlap` 0.974 matched `skill:rhize-ops/ghl-csv-import` itself because the scan used a map that already contained the skill. Independent Codex review: no HIGH; three MEDIUM fixed (formula-leading labels, merge index, exponent negatives); open follow-ups: phone fallback when a new row has an unseen email (design choice), float precision above 2^53, spreadsheet resave dropping the + on E.164 phones. Lesson: scan a new skill against the base branch's map, not its own branch's map.

- 2026-11-17 Ad Research telemetry candidate: default-off shared CLI measurement, fixed operational enums, private atomic local store with stable lock and rotating generation; no research content, raw errors, uploads or human acceptance inference.26 privacy/concurrency/status tests and200 affected tests pass (3 conditional skips/118 subtests). Both native hosts persisted two offline test events in isolated HOME directories and preserved collector provenance. Fable plan and four medium implementation findings resolved with regression tests; final attested Fable36bd5a87 closure has no must-fix issues; release checks pending. Both native-host source probes repeated successfully on corrected code. Lesson: Meta journal imports, repeated terminal inspections and stdout rendering are distinct invocation outcomes; none establishes native retrieval, saved delivery or human usefulness. Real operator homes remain disabled/unverified.

- 2026-11-17: Local-only `codex/ci-cost-preflight` candidate adds a 16-test generated-input preflight after Python/Node setup, before the static manifest validator and full suite. All previous validation/release commands, order, permissions, timeouts, cancellation and publisher remain unchanged. Every PR to main now reports validation, adding cost for narrative-only PRs; main-push filters are unchanged. Three historical source-head archives fail in 2.75–3.57 local seconds versus 296.68–328.78 seconds in the recorded hosted pytest steps; different trees/toolchains prevent treating that difference as measured savings. Final focused tests: 35 pass; actionlint, 14 strict manifests, config/map/setup and render checks pass. The native version/release gate passes 938 Dev Flow tests, seven impact contracts and repository checks; no plugin bump is needed. The initial full-suite run was interrupted near 75% without a terminal summary. On the user-requested follow-up, the complete native suite at d21dd61 passed 4,930 tests and 130 subtests with nine unchanged conditional skips (1,006.14 seconds); JUnit has zero errors/failures. No failure reproduced and no code fix was needed; the earlier cause remains unknown. Only verification documentation changes afterward. The user authorized local main integration and deferred pushing until the next deployment; hosted Linux validation remains pending. Independent code/report review found no blocker. No package/version/runtime, Laya authority, source-binding, host installation, schedule or other repository changed. Evidence and remaining publication gates: `docs/ci-cost-preflight-2026-11-17.md`. Lesson: run existing cheap stale-input assertions before expensive validation, retain full successful-run coverage, and account for green-run overhead plus newly admitted documentation PRs. Realized savings remain zero while unpublished.

- 2026-11-17: Dev Flow 2.34.1 pins `rhize-devflow/agents/verifier.md` to `effort: high` (marketplace 2.126.1). Without the pin the final commit gate inherited the session's effort: the maintainer's local transcripts for the prior 14 days show 93% of Opus 5.5 subagent requests ran at `xhigh`, with `rhize-devflow:verifier` spawned 33 times. A live check the same day confirmed that frontmatter effort overrides session effort (a user-level agent pinned to `medium` ran at `medium` inside an `xhigh` session). `tests/rhize-devflow/test_plugin_integrity.py` fails if the pin is removed; its pattern was run against the pre-change file and did not match. Model, tool allowlist and verdicts are unchanged, and Codex hosts see a version change only. Not measured: the token saving on real verifier runs, and behavior on a host that has not yet installed 2.34.1. Lessons: (1) on this host `scripts/bump_version.py --check` needs `python3.14`; bare `python3` resolves to Homebrew 3.15 without pytest or PyYAML, which reads as a failed release gate. (2) A `BLOCKED` vault-context status on `main` can mean another session's release is in flight with the vault already updated ahead of `main`; find the reviewed commit's branch before touching any note. (3) `bump_version.py` writes a second `### Added` heading in the root changelog when `### Fixed` comes first under `[Unreleased]`.

- 2026-11-17 Agent Reach public successor: seven pinned MIT pure parsers run only inside a no-network/read-only/no-mount container; first-party broker seals at most two public requests.69 plugin tests/103 subtests pass including real concurrent isolation controls. User-required scanner repair is installed and independently approved; normal full candidate gate CAUTION, no HIGH/CRITICAL, malicious control BLOCK. Live Reddit detailing/coating, web, Jina, GitHub and V2EX cases succeeded; Exa reader429 retained as unavailable without fallback. Fable broker findings fixed; both native-host collection/fixture checks and937 release contracts pass; Fable75cd26df approves with no must-fix; exact-head hosted publication remains pending. Full upstream session reuse and telemetry remain excluded. Lesson: distinguish the exact adopted closure, actual container isolation, provider utility and host/operator acceptance.

- 2026-11-17: Scheduled labeling spent its deadline during packet preparation before checking authentication. Selection now runs in a bounded read-only child, killed and reaped before models, labels or the attempt ledger on timeout. Subscription probe errors retain their actual class rather than claiming a missing login; native probes share the remaining run budget. Collection identity and authority are unchanged. A later passing auth check does not explain an earlier timeout or prove natural scheduled recovery.
- 2026-11-16: Ad Research 0.3.0 adds a shared bounded public research brief over existing tools, with an offline closed-schema validator and JSON/CSV/Markdown rendering. No Agent Reach code, browser/session access, network execution or telemetry added. Three comparison scenarios found useful public evidence; Reddit direct JSON and one manufacturer HTTP endpoint returned 403 while web retrieval worked; GitHub API returned structured metadata. Agent Reach benefit remains unproven and installation held. Focused tests: 47 pass; nine offline instruction cases. Native Claude scoped-plugin and Codex source checks preserve cross-host run identity and ignore an instruction canary. Full Claude profile exceeded its context limit; scoped retry passed without installed changes. Fable review cdce0f6e-d214-4c61-aac1-99a4d0ed7d18 found no high/critical; both medium findings fixed (private numeric-host spellings and unsupported operator-access statement), with regressions. Full local validation found a missing mirrored setup-catalog entry; registered the new skill in both copies and updated the exact inventory assertion. Other local failures were nested interpreter selection. Authored routing corpus refreshed against original control: all 319 historical outcomes unchanged, three added cases silent, thresholds and inferred signals unchanged. Full suite/hosted release status is recorded in the release PR. Lesson: provider labels and parser validation are not provenance or consuming-agent isolation; removing provider execution from the shipped capability avoids importing its session risks.

- 2026-11-16 Meta replacement candidate: official MCP returned TAG and competitor samples in both native hosts. No cursor/offset/page exists; limit 2 to 5 repeated prefixes and estimated counts drifted. The candidate now uses host-native OAuth/search and a shared no-network evidence journal; Apify execution retired, historical files/ledger preserved. Attested Fable plan review reproduced misleading empty status and unverified exports; fixes initially passed 27 critical regressions, including immutable capture, missing evidence, export integrity, run/query/host/time binding and crash recovery. Final native import/export/repeat-resume and Claude inspection of the Codex run passed; actual payloads/IDs/titles match. Second attested Fable review found no critical/high defects; remaining conditions fixed and 35 core tests pass. Affected suites 255 passed/two existing skips; 937 Dev Flow release tests and strict validators pass. Trace review caught an incorrect tool_serialized label on an otherwise exact Codex capture; original sealed evidence retained, instructions clarified, and a fresh host_transcribed native case passed exact payload comparison and import/export/resume. Full skill-map suite also passed 216 tests. Exact-head CI/promotion remain pending. Operator and installed activation remain unverified. Agent Reach 1.6.1 inspected at c70ae6da5d39bc90e09ad2ae0575ccc89f31e284: WATCH as optional external research dependency, no installation; SkillForge safety BLOCK reflects incomplete external scanner, not malware.

- 2026-11-16 (candidate; release tracked in PR83): `codex/ad-research-core` adds a shared Python CLI and Claude/Codex skills for bounded Meta Ads Library collection. Public and authenticated Apify checks passed for actor `JJghSZmShuco4j9gJ`, build `vx9ZhrSrrahpCBZrI` / `0.0.410`. Rhize organization access and Keychain enrollment are verified. Live extraction failed qualification: the provider reported SUCCEEDED but billed a `no_items` error row after Meta BLOCKED retries; zero usable ads, actor charge $0.0058. The collector now records provider_error and holds paid follow-up jobs. Twenty offline collection tests and 129 setup/catalog compatibility tests pass. Claude Code discovered the local plugin skill and ran CLI help; Codex ran direct skill-path CLI help and installed/listed the candidate in a disposable native profile; active host caches stayed unchanged. No operator-machine acceptance or installed cache update. Two Fable implementation reviews completed; finalization and empty-result corrections are regression-tested. Cold review also bound runs/workspaces to client/account. 937 Dev Flow release tests passed. Initial hosted CI passed4869 tests and failed three shared-corpus freshness checks; refreshed the expanded319-row corpus against the original control, preserving all313 prior control outcomes and every prior candidate route. Thresholds/inferred signals are unchanged; new hook-router positives remain silent, so the guide specifies explicit invocation. Publication and exact-head CI are tracked in https://github.com/Rhize-Media/rhize-plugins/pull/83. Muse subsequently reported browser access but a consent-blocked ads_library_search CLI call. Provider selection/rollout stays unresolved: no successful native US-commercial response or portable operator installation has been demonstrated. Standard Meta archive-API coverage differs from the website; do not assume consent alone resolves it. Lesson: provider SUCCEEDED, billed item count, usable ads, coverage and billing are independent facts; billed error rows must not become research successes or trigger automatic paid retries.

- 2026-11-10: rhize-bridge accepts Muse Code as an origin (ops 0.35.0; targets stay claude|codex), verified live in a trusted Muse workspace; `install_bridge.py` re-points the Muse entry too (0.35.1). Devflow 2.34.0 routes one AI-looking screen to globally installed Unslop under the maintainer's manual skill-forge override. skill-forge's `skillspector-unavailable` is not the missing LLM key (the gate runs `--no-llm`): it fires on any partial SkillSpector report whose exceptions are not all `reference_unresolved` (images = `opaque_content`, large scripts = `static_parse_limit`), so every skill with images or bundled scripts BLOCKs under block-high. Details: `.claude/analyses/design-skills-gate-2026-11-10.md`.

- 2026-11-09: Updater hooks intermittently denied prompts/tools with "Rhize update metadata unavailable". Captured live cause: sysctl `KERN_PROCARGS2` returns `EINVAL` for live `node`/`claude` processes mid-spawn or exit (MCP server churn); `owners()` re-raised and the hook catch-all turned it into a block. The same error latched the live Claude worker queue to `held` with `mutationStarted:false`. Dev Flow 2.33.2 kept last-known owners on failure; independent review then reproduced a Codex fail-open (a fresh conversation with empty owners was invisible to `idle()` while an earlier stopped conversation claimed the shared owner). 2.33.3 replaces that with the unclassified-lineage fallback plus an `ownersUnknown` hold, retries pre-mutation worker inventory failures instead of holding, hardens `hook-errors.jsonl` (safe path, O_NOFOLLOW, 0600, bounded) and stops a test leaking into the real log. Lessons: a single unreadable process must not fail a whole scan on the conversation path; a fallback that stores "no owners" is fail-open for shared-owner idle checks; pipe-to-`tail` hides pytest exit codes, so check counts, not exit status.

- 2026-11-09: Headroom v7 exact function/graph approvals were signed through the native registry CLI and merged in procedural-memory PR37. Source check and graph preflight passed without admitting or replaying a harvest; 1,436 macOS tests and 10 subtests passed. Native updater verification exposed untrusted Stop/SessionEnd hooks; native review activated those hooks and restored an unchanged hook shifted by installation. A fresh native Codex tool turn then recorded `active:false`, `restartRequired:false`. The installer now preserves existing hook positions, and explicit reconciliation archives obsolete unstarted queues without bypassing active publication or repair holds. Open-cache and historical evidence preservation remain required activation readback.

- 2026-11-06: Integrated the reviewed Reanimate frontend route onto published PR76 main, preserving the later per-host updater and outreach routing changes. Reference animations defer to the independently installed upstream skill with motion-only defaults, bounded capture/compare, reference-asset rights and existing-stack constraints. The frontend family inventory gains Reanimate while retaining backend and unavailable controls. Source publication and installed activation remain separate; the prior synthetic-square smoke proves only its bounded native capture/compare scope. Reused supported version/map/document generators for Dev Flow 2.32.1 and marketplace 2.117.2. Lesson: reconcile historical candidate versions and rebind test evidence to the exact integrated source before release. Completed weekly artifacts, installed maps/caches, frozen experiments and both existing monitors are outside this release.

- 2026-11-04: Outreach repair D was integrated with published PR75 baseline f32e366. Fresh control and candidate runs on identical 313 authored rows reproduce the earlier comparison exactly: email hits 5/10 to 10/10, package hits 2/4 to 4/4 and email false fires 5/10 to 0/10. All 289 older outcomes and inferred signals are unchanged; 32 focused tests, strict gates and map/document freshness pass. The final delta retains the same 22 intended paths and preserves PR75 implementation. Completed weekly artifacts, monitoring, installed maps and prior experiment evidence remain unchanged. Real-world benefit and live activation are separate from source publication.

- 2026-11-03: Outreach routing repair D replaces the shared audit-package signal with accepted-audit context, booking-link and sender/recipient phrases. On unchanged 313-row coverage, all 10 email positives and four package positives select their exact target; all 10 email negatives avoid that skill. Baseline scores are 5/10, 2/4 and five false fires. The original 289 non-outreach outcomes, third-party inference, package skill and all approval instructions are unchanged. Strict gates pass, and a dedicated harness assertion protects every outreach label. This is development-tuned coverage, not a real-world benefit claim. Source release validation is separate from installed activation; completed workflow, existing monitor, installed maps and frozen arms remain unchanged.

- 2026-11-03: Fresh validation blocks publication of the local audit-package outreach phrase candidate a2e4e11. Eight new requests produce twelve paired assertions; four package requests require the package skill and forbid email selection, while four email requests vary the prior missed intents. The unchanged candidate regresses one correct package request to email and one correct email request to package. Package hit totals stay 2/4 but hide a regression/gain; email hits fall 2/4 to 1/4. Strict gates fail at two target false fires and nine wrong positives (baseline eight). All old 301 outcomes remain unchanged within each arm. The original development pass remains historical evidence, not release qualification. Lesson: verify sibling intent and new natural phrasing before publishing; aggregate hit totals can hide swapped failures. No candidate retuning, publication, activation, original-workflow replay or monitor change occurred.

- 2026-11-03: A local narrow outreach candidate replaces the generic review routing signal with audit package while preserving all skill instructions. On the same locked synthetic cases, Arm A has 3/6 positive hits and 3/6 target false fires; candidate C has 4/6 and 0/6 with no baseline-hit loss. Bare removal B remains rejected at 1/6 hits. All 289 older outcomes and A/C inferred signals are unchanged, and strict harness gates pass. The phrase-inventory contract caught the new missing expected declaration; adding that exact entry preserves all assertions and the 20 phrase checks pass, alongside 11 previously passed harness checks. This is post-outcome development tuning, not held-out benefit. Two positive misses and sibling/package-only ambiguity remain limits. No activation, release, freeze or monitor change occurred. Lesson: preserve task-specific routing evidence and measure recall alongside target false fires; an unchanged broad harness cannot replace focused coverage.

- 2026-11-03: Local outreach routing coverage adds six synthetic positives and six negatives, independently labeled before measurement. Unchanged routing source 846ba7a selects three of six positives and falsely selects the target on three negatives; all prior 289 main outcomes are unchanged. Existing thresholds remain unchanged, so newly exposed false fires keep the shared gate red. This is a local experiment baseline, not an accepted fix or real-world improvement. The original workflow, queue, frozen candidates, installed maps and existing monitor remain untouched.

- 2026-11-03: Combined routing candidate removes context-engineering from tool-design and review from test-evidence, preserving skill instructions and router code. Both isolated candidates and their combination pass the 289-case static harness with unchanged top routes and scores. A clean baseline and combined candidate are frozen before rollout for paired future-traffic evaluation. The original completed weekly run and 515-row refinement queue remain unchanged. Release and compiled-map activation require separate readback; no false-fire reduction is claimed yet. Lesson: aggregate error counts prioritize experiments but cannot identify a causal tag or prove benefit; track legitimate recall alongside false fires. Release qualification must preflight both pytest and PyYAML in its exact interpreter: the registry venv lacked PyYAML (839passed/13dependency failures), while the existing system Python3.14 has the pinned pytest9.1.1/PyYAML6.0.3. Keep that failed run separate from the corrected-runtime result.

- 2026-11-03: Ops 0.34.0 adds `rhize-ops/scripts/install_bridge.py`, which replaces the
  hand-run bridge release ritual (0.25.0, 0.28.1, 0.33.4). It copies a version from a git
  ref only after checking that ref's plugin version, probes the new copy in both origins
  before any host edit, and changes only `rhize-bridge` `args[0]` in each host, carrying
  each host's own arguments forward (they differ on purpose). Any other Codex TOML or Claude
  MCP-entry change restores both hosts. Installed versions re-activate from their pinned
  copy after a SHA-256 check; `--rollback` follows `previous_release`. The fake-HOME tests
  caught a restore bug before release: after a failed `add-json` the entry is already gone,
  so the restore must not `remove` first. Dry runs against the live 0.33.4 install: re-activation
  is a no-op, rollback plans 0.28.1 with its hash verified, and a wrong version is refused.
  Host config hashes were unchanged. Not run live: a real install (the next bridge release
  is the first) and the fresh-parent delegation check, which stays manual.

- 2026-11-02: Ops 0.33.4 reports Codex served-model identity as unattested. Codex
  0.163.0 `exec --json` carries completion usage but no served-model field, so Codex jobs
  keep `observed_model` null and record source `unavailable`, status `unattested` and a
  reason; `requested_model` and usage are unchanged and the requested model is never
  copied into `observed_model`. Claude jobs stay `attested` from native `modelUsage`. A
  Codex session wrote the change on 2026-10-25 but its sandbox could not commit; the
  orchestrating Claude session committed it, rebased it onto main (which had meanwhile
  used 0.33.2 and 0.33.3) and re-bumped to 0.33.4. Host checks: 424 rhize-ops/config-lint
  tests (two existing parity skips), the 852-test Dev Flow release gate, strict plugin
  and marketplace validation, config lint, skill-map freshness, setup artifacts and
  documentation idempotence pass. One live Codex probe failed before a turn with
  app-server EPERM; its empty output is a fixture, not served-model evidence. Lesson: a
  completion event and token usage cannot attest a served model; keep the uncertainty.

- 2026-11-01: Conditional frontend integration adds one Dev Flow coordinator for the seven
  optional upstream skill families, with Launcher PRD/handoff and host-side Outreach review
  consumers. UI risk review and browser QA now require affected-state, screenshot, keyboard,
  reduced-motion and async backpressure evidence. Browser mechanics defer to active schemas;
  lab traces do not establish field Web Vitals compliance. Core/Ops catalogs and exact guards
  retain byte-identical 70-skill coverage. A 289-row resolved-router comparison against unchanged
  main changes only the new frontend positive; all existing predictions and thresholds remain.
  Separate source review passes. Local Chrome assertions cover pending/re-entry/recovery,
  keyboard, reduced motion and mobile overflow; Designlang extraction, both host-specific
  Impeccable detector controls, Taste CLI entrypoints and a GSAP core/timeline/media smoke pass.
  User-approved subscription-native trials now qualify all 18 cases (seven families and two
  controls per host), with failed attempts, targeted reruns and one Claude Taste review repair
  retained. The coordinator reapplies project authority after upstream loading, keeps unsupplied
  facts/current component behavior unresolved, and preserves disclosure focus semantics. Browser
  QA separates held-request UI backpressure from actual handler re-entry evidence. A shared GSAP
  priority explanation and accordion padding/accessibility reference were corrected locally for
  both hosts; the corrected accordion passes seven real-browser assertions. Codex explicit reads
  worked despite skill-context truncation; two interrupted wrappers have recovered successful
  host terminal events but unknown process exits. These are bounded qualification results, not
  unchanged-candidate first-pass rates or rendered-product benefit. Loaded plugin caches remain
  unchanged; activation requires a closed-host update and fresh-session verification. Local qualification passes 4,648 tests and 27 subtests with seven declared skips;
  the separate Dev Flow release gate passes all 852 tests. Strict marketplace/all-plugin
  validation, doctor, config lint, map/setup freshness and documentation idempotence pass.

- 2026-10-30: Laya reliability investigation found the exact overnight skill-fit demotion
  was operational 10/98 above 10%, with timeouts 4/98 reported separately. Existing MPS
  timing shows slow forwards as well as admission contention; the private diagnostic log
  stopped at its 8 MiB cap on October 28. Native 800 ms budgets, shadow authority, original
  captures and failed experiments remain unchanged. Python transport now supports bounded
  opt-in background admission; only development research CLI opts in, with no request retries.
  Operational benchmarks retain default immediate admission. Private admission leases survive
  caller cancellation, pending background work is bounded, and timing uses two private 8 MiB
  segments while preserving the original trace. Source fixtures and service activation do not
  establish natural recovery from hardware forward stalls. Lesson: separate demotion causes
  and bounded capture availability from timeout rates and health probes.

- 2026-10-27: The private-evidence enhancement adds opt-in exact-source completeness reports to
  memory preview, separate private task/grading inputs to the existing paired gauntlet,
  hash-bound blind reviewer imports and an offline full-admissible-source control. The
  incumbent assembler, native answer driver, ranking and runtime authority are unchanged.
  The 112-test memory suite passes. A frozen private twelve-case email-evidence pilot
  exposed budget omissions: incumbent full/partial/zero source coverage 4/1/7 cases;
  selected-memory full/zero 3/9. Checklist diagnostics identify five selected and nine
  excluded source requirements. These are mechanism findings, not answer-quality gains.
  All twelve full-source controls fit the existing native prompt ceiling. Private model
  calls were initially approval-held; the maintainer subsequently authorized the exact 24-call pilot.
  Final model outcomes, independent review and source release evidence are recorded in
  the associated vault implementation handoff. Installed activation remains separate.
  Final qualification: 112 memory-context tests, 846 Dev Flow release-contract tests,
  map/setup/config/version checks and strict plugin/marketplace validation pass. Astra
  independently reran eighteen focused context tests. The first release-gate attempt
  passed 844 tests but two real process-cleanup checks could not execute /bin/ps inside
  the workspace sandbox; the unchanged full gate passed under normal host permissions.
  Lesson: a completed retrieval operation can still omit all required evidence; distinguish
  operation status, declared-source coverage and answer correctness.

- 2026-10-27: Combined branch qualification reproduced named JSON-schema entries bypassing
  common constraints: `additionalProperties` excludes names declared in `properties`.
  Three local references now retain the common shape for registry `skill-fit`/
  `credential-procedure` and credential state. The fixture targets the actual credential
  decision and rejects missing/unknown fields and invalid earned bindings. All 168 affected
  schema/setup/memory tests pass. Setup smoke needs its dependency-complete interpreter in PATH;
  injected PYTHONPATH is intentionally removed by isolation. Canonical runtime validation,
  live authority and registry state are unchanged. Earlier 7ebd5b6 qualification (4,619 tests)
  is retained separately. After integrating published Context Manager0.50.0, candidate0321edc
  (0.50.1/marketplace2.114.1) passes 4,637 tests and 27 subtests with four existing skips.
  All 846 Dev Flow release tests, seven impact-map contracts and map/setup/config/version
  checks pass. Independent integration review found no actionable findings; upstream runtime,
  skill, eval and generated bytes are preserved. Installed activation and natural task benefit
  remain unverified.
  Lesson: named JSON-schema refinements must explicitly retain their common object schema.

- 2026-10-24: Runtime source PR #22 merged as fb887358de0b7d758d9fbacca042723bd4b6c8d4
  after signed correction `1711b6a` passed exact-head portable CI. Three real-macOS lifecycle
  cases received only their missing platform markers; production bytes retain the 1,436-test
  macOS qualification, and all five CLI cases passed again on the actual sandbox.
  Final coordinated plugin contracts pass 840 Dev Flow tests, 418 consumer checks with two
  existing parity skips, 117 Core/coverage checks and all required map/setup/config/version
  checks. This checkpoint changes state prose only. Installed activation, additional-host
  fault qualification and matched task benefit remain separate and unverified.
  Lesson: mark real platform dependencies explicitly while retaining real-host acceptance.

- 2026-10-23: Graph workflow builder adds build-only validation, subscription-native host
  handoffs, actual per-thread worktrees, bounded atomic dynamic expansion, sealed required-child
  barriers, checked integration, recovery and private/aggregate telemetry separation. Explicit
  objective evidence and rubric thresholds control completion; current decision authority stays.
  Companion runtime frozen-source macOS acceptance passes 1,436 tests/10 subtests; two real
  native worker threads passed isolated checkpoints, combined output checks and safe cleanup.
  This is source/observational evidence; serving backend identity and complete usage are unknown.
  The first runtime portable CI exposed three real-macOS lifecycle tests incorrectly classified
  as portable; only those three platform markers were corrected. All five CLI cases pass on
  the real macOS sandbox again, with every assertion/guard retained.
- Required plugin release qualification passes 840 Dev Flow tests, all seven impact-map contracts,
  config lint and map/setup freshness. Strict manifests pass for root/all 12 plugins; doctor is
  healthy and docs regeneration is idempotent. Affected suites passed 425 checks with one exact
  phrase inventory failure; the corrected mirror then passes all 20 phrase checks. Two existing
  parity skips apply to project-launcher/rhize-cowork, which lack Codex manifests. All 15 native
  eval case schemas and four-skill/18 static contracts pass; these do not prove model quality.
- Shared routing corpus refresh uses immutable unmodified 369627d control on 286 rows. The new
  builder positive alone changes to a hit; added negatives remain silent. All 283 prior row IDs
  remain; two credential gains already in current main are attributed upstream. Third-party
  inference and every threshold are unchanged. Lessons: update the shared corpus and exact
  declarative inventories when adding a skill; distinguish native nonselection from global
  static silence. The fuller native Obsidian knowledge negative is preserved.
- Shared evaluation setup initially rejected the fourth Procedural Memory skill because its
  Core/Ops catalog and exact published total still covered 68. Reproduced the failure, then
  synchronized both catalog/validator mirrors and their 69-skill test. All 117 Core/coverage
  checks pass. The authoring benchmark is manual with natural capture disabled; a pre-existing
  component-level registry baseline cannot confirm this distinct comparison. Core1.0.10 and
  Ops0.33.1 patch bumps use the normal helper; marketplace candidate is now2.113.2. No setup,
  baseline, capture or model trial was executed. Final-ref release validation remains required.
- Cold coordinator self-review covered scope, trust/lifecycle callers, frozen execution,
  dynamic joins, reconciliation, independent final-state oracles and protected files. It caught
  a research oracle accepting numeric 1 as JSON true; reproduced and fixed with a rejecting check.
  Existing JSON formatting was preserved. No installed update, registry approval, schedule or
  authority change occurred. Additional-host fault behavior, calibrated matched benefit and
  installed activation remain unqualified; unknown usage and subscription USD stay null.

- 2026-10-24: The workflow research coordinator discarded a failed child's stderr,
  leaving only evaluator_failed/exit1. Synthetic child HTTP503, timeout and invalid-output
  tracebacks reproduced the missing diagnostic artifact before the fix. Failed and timed-out
  searches now preserve a private write-once receipt with output fingerprints and allowlisted
  exception/HTTP metadata; unknown details stay unknown and raw output is omitted. The parent
  status binds the receipt hash. Neither partial candidate rows nor diagnostics can turn a
  failed search into a winner or permit a replay, promotion or mode change. The actual old
  exception is unrecoverable; this repair does not establish native latency recovery.
  Lesson: preserve bounded child-failure evidence at the subprocess boundary without retaining
  request-bearing exception text, and never infer a historical cause from a synthetic reproduction.

- 2026-10-23: Required qualification exposed an existing forked-cleanup fixture assuming
  a real Python child and descendant would write their PID file within the operation's
  .5-second deadline. A deliberate .75-second startup reproduced the missing-file failure.
  The fixture now waits for both real PIDs before its unchanged cleanup interval, with a
  bounded ten-second readiness wait and failure cleanup. A separate uninstrumented case
  retains startup deadline coverage. Production sandbox code/deadlines are unchanged.
  Lesson: prove descendants existed before asserting their termination; an early startup
  timeout proves a different cleanup case. Process inspection requires its normal OS access.

- 2026-10-23: The earlier native update completed on both hosts (Context Manager0.49.1,
  Dev Flow2.30.1), but removed the old Dev Flow2.30.0 cache while this session retained its
  Stop command. That produced repeated identical synthetic prompts until the user interrupted
  and reloaded. This resumed session's new hook paths and source-bound checkpoint work.
  Candidate prevention adds a pre/post installed-package guard plus shell-resident Dev Flow
  missing-file handling: deny tools and stop for restart, never request repeated continuation
  or bypass the substantive guards. Close all hosts before updates; agent warnings and idle
  chats do not establish unloaded hooks. Native activation of the new safeguard remains
  separate from source checks and will not be hot-installed in this session.
  All 88 focused update/credential/manifest checks pass, including removed-cache execution,
  partial required-script loss, independent sessions, preserved restart holds and parallel hooks.

- 2026-10-23: Full local qualification at frozen source `0624fcf` passes **4,557 tests
  and 27 subtests**, with seven unchanged optional/host-applicability skips, in 711.45s.
  Required release checks pass **800 Dev Flow tests** plus impact/static-map/setup/config/
  version contracts on identical production source. Root and all 12 plugin manifests pass;
  generated docs are idempotent. Both the original 43-failure run and later parity timeout/
  redaction timing failure remain preserved. All 351 redaction tests and the final complete
  suite pass serially without changing their timing limits or security code. Lesson: do not
  run competing qualification suites when evaluating strict wall-clock performance gates.
  Local cold review is the maintainer's explicit substitute for Fable for this release. Installed caches,
  hook definitions, runtime pins and live decision authority remain unchanged; source checks
  do not establish native activation or natural task benefit.

- 2026-10-23: Full-suite qualification exposed three platform failures beyond the original
  interpreter fixture: a one-second real RSA startup wait, macOS nonblocking pipe EAGAIN
  treated as a fatal labeler launch failure, and EPERM when signaling an unreaped process
  group. The latter reproduced in 30/30 disposable children; 500 reaped adapter controls
  passed. Regressions reproduced both pipe readiness races and cleanup failure before fixes.
  The transport now retries EAGAIN within its existing deadline; Skylos reaps an exited
  leader and retries the same group once, retaining fail-closed persistent denial. The auth
  fixture gives real RSA startup ten bounded seconds. No live labeler, cache update or hook
  removal was used. Lesson: selector readiness is advisory, and macOS zombie signaling is
  distinct from a persistent permission denial. All 338 affected-module tests now pass;
  final broad qualification subsequently passed at `0624fcf` as recorded above.

- 2026-10-23: Fresh qualification also exposed a synthetic Node/Python parity fixture
  blocked in stdin readall until its enclosing 300-second test deadline. A one-second
  native stack sample confirmed input wait; a bounded standalone control passed, so no
  validator defect is inferred. The fixture now reuses its existing temporary JSON writer
  and passes an explicit file to the same Python validators, with a 30-second child bound.
  Live decision registry code and state remain unchanged. Preserve the original timeout
  separately from any later passing qualification; do not count a narrow rerun as full proof.

- 2026-10-23: The interpreter-symlink regression fixture now creates a disposable venv
  and exposes the runner's installed site-packages without pip or network access. The old
  bare temporary link lost pyvenv.cfg and venv-only cryptography; the unchanged snapshot
  builder correctly refused it. All 27 package tests pass with the real isolated import.
  Local review also reproduced and fixed order-only variants accepting changed input
  semantics, cache identity omitting menu order, and group deduplication hiding a sibling's
  context gap. The combined package/lab check passes 67 tests (40 lab contracts). Source
  merge does not update installed caches or remove hook paths. The maintainer explicitly authorized
  local review instead of Fable for this release; no Fable request was retried.
  Lesson: a symlink's Python environment is part of the fixture, and missing-case
  diagnostics must survive independent-group representative selection.

- 2026-10-23: PR53 review exposed a pre-existing authentication cleanup race: auth_worker saved a
  terminal session before unlinking payload.json, so polling could observe failed while cleanup was
  pending. The isolated fix unlinks before terminal publication and always closes the worker fd;
  interrupted-worker recovery follows the same ordering. Synthetic save-boundary tests reproduced
  all three old paths (stored, failed, interrupted) before the change. No live auth, query, Keychain
  write or installed-plugin update occurred. Lesson: terminal status must follow cleanup it promises.

- 2026-10-23: Development-only `benefit_lab.py` candidate freezes separately preserved
  prospective protocols and audits bounded private task evidence without executing tasks,
  importing labels or changing live authority. Byte references bind inputs, policies, menus,
  rubrics, outcomes and mandatory controls; explicit acceptance reuses the existing outcome
  gates. Unknown timing and unattributed wall time remain visible. Related cases stay in
  one group, challenge pools remain separate, and missing cases cannot improve paired means.
  Context gaps are separate from regret/correction review candidates. Judge/cache checks
  and logged-policy diagnostics make no causal, verified-blindness or permission claim.
  The 36 synthetic contract tests pass, including the CLI freeze/audit round trip,
  retroactive-freeze refusal and foreign acceptance rejection. Acceptance answers bind the
  exact case/arm/protocol/artifact and distinguish declared human/model/fixture bases;
  consistency checks do not authenticate a reviewer. These are not real task labels or benefit.
  Requested Fable review job d6d85993-322e-42e2-aed2-dd7307e8cfdd failed with first-party
  weekly usage exhaustion (no model usage or opinion); the maintainer subsequently authorized local
  review instead for this release, with full-suite verification required before publication.
  Lesson: a frozen input digest alone does not establish prospective collection; preserve
  the freeze timestamp and reject earlier trials, while disclosing operator chronology.

- 2026-10-22: Decision benchmark measurement candidate versions critical misses consistently
  across generic choice/Noul and workflow routing: abstentions are unresolved critical decisions,
  with separate wrong-answer/abstention/false-negative diagnostics and unsafe actions unknown.
  Search does not mix prior metric definitions. Development deadline replay retains every
  attempt and shares the loopback identity/timeout boundary; grouped menu rotations preserve
  order identity and independent task groups. Class/reliability diagnostics, tuning-frozen
  majority comparison and task-cluster intervals remain descriptive. Optional cost/exposure
  packets are digest-bound and missing values stay null. Synthetic regressions reproduced the
  former accounting discrepancy before the fix; no live model, holdout, mode or runtime change.
  Lesson: a valid response, a timely correct decision, and an accepted task need separate metrics.

- 2026-10-22: Architecture lane integrated as a candidate: compression reports declare heuristic
  scoring and provide exact frozen-scalar checks; workflow reports validate before aggregating
  latest stage/terminal statuses; worker-packet fixtures preserve constraints and source/failure
  identity. The opt-in Docker evidence lane executes declared Python test files or package-script
  oracles from a read-only snapshot with no network/ambient credentials and verified cleanup. Writer/adapter
  hashes bind local receipts; actual assertion failures differ from import/setup/empty-suite
  failures. Package-script failures cannot establish killed mutants; unavailable isolation remains
  unsupported. Independent review corrected those distinctions before six live acceptance cases
  passed and all 14 containers
  were removed. No runtime mode, credential, approval or protected-file policy changed.
  Verification environment lesson: use Python with the declared YAML/test dependencies. A
  Python without PyYAML produced a misleading dangling skill-map tag, not a missing catalog node.
  Register every new suite directory in evals/README.md; the full-suite index contract caught
  the initially omitted Docker acceptance entry.

- 2026-10-19: Procedural Memory Stop candidate scanner now recognizes session-bound
  native Codex CommandExecution terminal status plus integer exit code. It surfaces
  completed exit-0 results, rejects explicit failures, and holds missing, nonterminal,
  conflicting, foreign-session or duplicate-identity evidence. Claude tool_result behavior
  remains supported. Shared append/update locking and lossless status patches preserve
  opaque/unrelated queue bytes and concurrent captures. Regression tests reproduce the
  old parser failure and malformed-line loss; native installed automatic execution remains
  a separate activation check. No registry approval, promotion, health or Laya mode change.
  Lesson: an advisory hook's exit0 proves process liveness, not successful evidence parsing.

- 2026-10-18: Content Engine 0.9.1 candidate makes reader intent explicit before outlining
  and adds a required bundled workflow plus coordinator review for all article variants and
  requested derivatives. Titles/metadata describe the reader's task; openings answer it;
  revision history stays private while material caveats and necessary public disclosure remain.
  Frozen registry graphs and approval records are unchanged. Five new static contracts fail
  on the old skill and pass on the update; these prove instruction coverage, not future prose
  quality. Fable 5.1 reviewed both revisions and confirmed the identified gaps resolved
  (jobs 9ffcd932 and e9235f52); remaining notes are optional clarity only. Required release
  contract passes 779 Dev Flow tests and seven impact contracts; strict root/all-plugin
  manifests, config lint, doctor, generated map/setup and doc idempotence pass.
  Broader suite and installed verification are tracked in the private release evidence.
  Lesson: evidence audits belong in editorial records; public copy should help the reader act.

- 2026-10-17: Perplexity response-size fix installed and same Research report recovered through
  actual chat MCP without submitting another query. Job 4f40bde9-478e-40cd-9377-96df324d6d87
  is completed via GET; original identity/source hash and stream_too_large error preserved.
  Result: RESEARCH/pplx_alpha, 24,834 report characters, 243 report citations, 3,274 summary
  characters and 21 summary citations. MCP result/export and CLI formatter parity pass;
  repeat recovery unchanged and no new job IDs. New CLI SHA begins 8e28ac6797f8.
  Thread JSON and SSE event caps are 4 MiB; cumulative SSE 64 MiB; session/model JSON remains
  512 KiB and state 16 MiB. Oversize state is refused before replacement; event overflow is
  sse_event_too_large, total remains stream_too_large. Strict identity/citation/secret/deadline
  checks remain, with no automatic retries/recovery. All 121 focused tests passed; four selected
  regressions failed before fix. Cold self-review checked callers, byte boundaries, invalid
  mappings and preservation. Final local 0.1.0 snapshot and docs installed, all ten hashes match,
  plugin enabled and health ready; rollback retained. An unrelated required-suite test first
  failed (test_source_bound_drift_and_unrelated_repository_rejected); isolated rerun passed and
  the original saved fixture verified unchanged. Initial reason unavailable; no tests disabled.
  Full required rerun passed: 534 Dev Flow tests, seven impact-map contracts and static/config/
  setup checks. No unrelated source/test changes. Larger SSE budgets are synthetic-tested,
  not a new live POST; factual/browser/quota checks
  remain unverified. Workflow context and source-bound pilot observation unavailable.

- 2026-10-17: Investigated oversized Research job 4f40bde9-478e-40cd-9377-96df324d6d87.
  Installed MCP recovery reproduces response_too_large after stream_too_large. GET uses the
  512 KiB SSE event limit for the entire thread response; measured response is 1,892,470 bytes.
  A diagnostic GET bounded at the existing 16 MiB state ceiling passed unchanged query/thread/
  model/mode/citation validation in memory: server COMPLETED, 24,834 report characters,
  243 report sources, 21 summary citations, normalized result 104,306 bytes. Raw HTTP body
  and credentials were not persisted; no query POST, job-state mutation or installed-code
  change. Original SSE event-vs-total trigger cannot be distinguished from its stored error.
  Root issue: transport metadata size is conflated with answer size; thread GET needs its own
  bounded budget, with large-event/total-stream handling tested separately. Installed job
  remains incomplete pending that fix; report is available on the same remote thread.
  Existing stream/recovery-focused tests pass (11); they do not cover this live payload size.
  Workflow context unavailable; bounded recall found no suitable existing procedure.

- 2026-10-17: Perplexity Search citation completion fixed at the shared thread GET. Broad
  Research capabilities returned explicit source rows but omitted ask_text; Search now requests
  answer_modes/unified_assets, retaining the existing strict citation checks and full Research
  capabilities. Original failed job 6e386acb-8386-45dc-a470-e67dd1c494ae recovered by GET only.
  One fresh direct-chat MCP Search 2eb52984-0655-481d-a484-b7b1ed39a9e7 completed as
  SEARCH/pplx_pro with 572 answer characters, two numbered citations and 24 reviewed sources;
  result/export/replay passed without manual recovery. The initial worker_busy refusal created
  no job; the same ID was reused after the unrelated worker exited. Runtime SHA begins
  99fe7213570f; recovery and fresh-job metadata match the installed CLI. Local plugin 0.1.0
  and final docs rebuilt/reinstalled with rollback snapshots; all ten installed hashes match,
  enabled status and MCP health verified. Regression reproduced before fix; 109 focused tests,
  534 Dev Flow tests, seven impact-map contracts and static/config/setup checks pass. Cold
  self-review covered shared callers, strict negative checks, evidence, docs and protected
  boundaries; no auth/adapter/manifest/dependency changes. Lesson: request capabilities can
  omit the answer independently of citation rows; do not infer numbering from reviewed sources.
  Browser parity, factual correctness and quota were not verified; one returned citation uses
  a rolling Python /3/ URL. Follow-up/cancellation not rerun. Workflow context capture and a
  source-bound pilot outcome observation remained unavailable; no acceptance was fabricated.

- 2026-10-17: Local Laya serving now explicitly uses launchd Interactive scheduling for
  native prompt latency. The model/checkpoint, 800 ms client deadline and decision modes
  are unchanged; temporary timing instrumentation was removed after diagnosis. Fresh native
  Codex execution verified the installed Context Manager 0.48.0 router at its current trust
  index without bypass or approval-data edits. Claude 0.48.0 source was observed in natural
  records. These establish loading/trust and bounded diagnostics; natural timeout recovery
  remains unverified: the first normal-service probe retained a timeout. The maintainer then approved
  reloading the existing keep-warm job with Interactive scheduling and archiving its complete
  prior counter epoch. The 10-second cadence and activity gate are unchanged. Prior experiments,
  failures, the archived epoch and notification state remain private.

- 2026-10-17: Perplexity tools are active directly in this restarted chat. Live health/models
  passed. Three new IDs exercised standalone Search, a Search follow-up to the completed
  Research parent, and cancellation after Research entered running. Follow-up passed with
  matching parent thread, distinct backend UUID, 637-character answer, export and replay.
  Cancellation reached cancelled_local, refused export and stayed cancelled on replay;
  remote stop/refund remains unknown. Standalone Search failed incomplete_answer_or_sources:
  server COMPLETED/SEARCH/pplx_pro returned numeric markers but no explicit citation mapping;
  GET recovery failed identically. Do not guess source positions or call the full suite green.
  Source runtime unchanged; three durable IDs and direct MCP evidence are preserved privately.
  Documentation records actual outcomes. A second host reload cleared stale hook paths to
  removed Dev Flow 2.28.0 and Context Manager 0.47.3 caches. The documentation snapshot was
  rebuilt and installed with the previous snapshot retained; all ten installed hashes match,
  the three runtime files are unchanged, the plugin remains enabled and MCP health is ready.
  Cold self-review matched the docs against saved MCP outcomes, parent/child thread IDs,
  exports and replay; git diff --check passed. Runtime tests were not rerun for these Markdown
  changes. Workflow context capture returned request_context_unavailable and consultation
  recording was refused; the actual bounded lookup found no matching end-to-end procedure.
  After reload, the measured repository check passed: 534 Dev Flow tests, seven impact-map
  contracts and static/config/setup checks. No source-bound pilot observation was available
  for outcome recording. A stale zero-byte Git index lock was removed only after confirming
  its age, unchanged identity, no open owner and no active Git process; unrelated work is preserved.

- 2026-10-16: Perplexity local plugin 0.1.0 is installed and enabled as
  perplexity-research@perplexity-local. Native Codex 0.162.1 discovery found all 11 tools;
  its tools/list progress metadata exposed a rejection fixed with an exact regression.
  The snapshot builder uses the supported .agents/plugins marketplace path, copies only
  runtime/docs/license and pins the interpreter plus private authorization-file path.
  Installed browser-to-Keychain refresh, health/models and one fresh MCP Research submission
  passed. Job 7290aedb-2445-482f-8565-0476cdfc7341 completed without manual recovery; observed
  RESEARCH/pplx_alpha, 8,410 report characters, 16 sources and six summary citations.
  MCP result/export equal the installed CLI; replay returns the same completed job.
  Native app-server calls used an ephemeral context without a model turn. The current chat's
  tool catalog was not hot reloaded. Quota, fresh browser parity, Search/follow-up POSTs and
  live cancellation remain unverified. All 107 focused checks pass; final installed hashes and
  native discovery/result/export were rechecked after documentation refresh. Required release
  checks pass: 534 Dev Flow tests, seven impact-map contracts and static/config/setup checks. Cold self-review;
  see the guide for installation and update/uninstall semantics. Lesson: synthetic stdio tests need real host discovery metadata.

- 2026-10-16: Perplexity native session setup/refresh now uses auth-start/auth-status and two
  no-argument MCP tools, plus a shipped host-side browser adapter. Only scoped secure session
  cookies are selected; five-minute RSA/AES-GCM handoff keeps the private key in memory and
  ciphertext in owner-only OS temporary storage, writes the fixed Keychain item via stdin,
  verifies readback and cleans up. Core querying remains stdlib; setup requires cryptography.
  Synthetic transfer passed in the actual Codex browser host. A live native refresh then passed
  Keychain storage/readback and GET-only health (Pro / pplx_alpha / ready), with no new query.
  The browser sandbox refused home-directory writes with EPERM; a private temporary handoff
  fixed that without broader permissions. All 100 focused tests pass. Cold self-review; installed host activation remains
  untested. The final repository check had one unchanged Dev Flow process-cleanup failure
  (533 passed); the failing test and its full 43-test module passed on recheck without edits.
  Preserve that failed run; do not call the full final suite green. Lesson: test the shipped
  adapter in its host, including writable-path boundaries.

- 2026-10-16: The Perplexity CLI live proof submitted exactly one Research query via stdlib HTTPS.
  The original parser refused reviewed sources without citation IDs; GET-only recovery now handles
  explicit main-answer citation rows and separate full-report assets. Same-thread UI comparison
  matched all 7,908 Markdown characters and 37 source URLs in order; backend mode RESEARCH and
  UI Deep research agree. Approved scoped cookies are in Keychain; no password was used. Quota
  use stays unknown. The CLI now adds recovery, paginated jobs, health/models, Markdown export,
  Search/model selection and completed-parent follow-ups with identity checks before POST. A thin
  nine-tool stdio MCP adapter calls the actual CLI; live saved-result/export parity passed without
  another submission. Default Research ID fingerprints remain replay-safe. Focused checks pass
  86 tests; repository contract passes 534 Dev Flow tests, seven impact-map contracts and static
  map/setup/config checks. Cold self-review, not an independent review. Live Search/follow-up
  submission, a fresh uninterrupted final-parser stream and installed host activation remain
  untested. Lesson: reviewed sources, summary citations and report citations are distinct mappings;
  do not reject an early source list or substitute a second query for same-thread recovery/parity.
  See `docs/research/perplexity-local-bridge.md`; all public source is preserved locally only.

- 2026-10-16: The experimental `scripts/perplexity_research.py` CLI adds durable submit/status/
  result/cancel, one-worker admission, no-replay request IDs, Keychain-only credentials, bounded
  HTTPS/SSE, strict completion/citation validation and process-group cleanup. All 43 synthetic
  checks pass, including detached workers and HTTP-to-durable-result flow. No Perplexity account,
  credential, quota or web-parity proof was exercised. The user explicitly chose to finish and
  preserve the local bridge without live access; full features remain conditional on a permitted
  live Research proof. `completed` means protocol validation; actual mode, quota and UI parity
  stay null. See `docs/research/perplexity-local-bridge.md` for commands and limitations.

- 2026-10-16: Perplexity Pro feasibility review pinned upstream `anxkhn/perplexity-mcp`
  `356f7d0e7c8d146dce0105bf09a409046ccb923c`. Five offline checks reproduced partial-answer
  acceptance, missing explicit Research timeout/non-measuring infinity quota, unchecked terminal
  status, silent non-SSE responses and MCP citation/status loss. No account access or live query
  occurred. Findings and the conditional minimal integration are in
  `docs/research/perplexity-pro-feasibility.md`; live proof awaits an established permission basis
  for automated subscription access, then account/mode/quota/citation verification. Cookie presence,
  requested model IDs and generic successful searches must never be treated as that evidence.
- 2026-10-17: Added Ops `business-premortem` from the user's five numbered screenshot
  concepts, preserving autopsy → verdict → rebuild → adversary → tripwires. Fable 5.1
  consultation and two synthetic forward passes informed the skill. Useful arithmetic
  and timing findings did not erase failures: the model invented baselines/thresholds
  and unsupported rankings; actual outputs and coordinator corrections are preserved
  in `evals/business-premortem`. Final instructions add a numeric audit and explicit
  uncertainty. At the user's request, the body was condensed to 957 words; no measured
  optimal length or decision-quality improvement is claimed. Native host discovery and
  real business outcomes remain untested. Ops 0.32.0 / Core 1.0.8 / marketplace 2.110.1
  source includes synchronized 67-skill catalogs and coverage constants; no runtime
  dependency, business execution or automatic delegation was added. Focused suite:
  362 passed, two existing skips, one sandbox `ps` denial; the unchanged denied test
  passed with process access. Final focused rerun: 59 passed, two existing skips.
  Skill/manifest validators and static-map freshness pass. Cold self-review covered the
  condensed instructions, exact diff, shared consumers and protected-file boundaries.
  Fable's final text review found no release-blocking omissions in the condensed body;
  it did not establish behavioral compliance or replace the preserved partial results.
  The first measured release check hit the wrapper's 300-second limit; the direct release
  check passed 779 Dev Flow tests, seven impact-map contracts, map/setup freshness and
  config lint. The script began before the feature commit, so committed plugin/version/
  changelog coverage was checked separately with its discovery helpers: exactly Ops and
  Core changed, both and the marketplace version increased. Lesson: a plausible forward-test memo is not an all-pass
  result; audit the actual numbers and preserve failures separately from instruction fixes.

- 2026-10-17: Refactor-gate fix verified after the combined release (b158c26, Dev Flow 2.29.0). Gate files are byte-identical to ecbca244; gate, activation, config-scope and hook suites pass on b158c26 (243), and 3770067 differs only in STATE.md. The installed Claude Dev Flow 2.29.0 `refactor_gate.py` matches main; an isolated smoke test of the installed hooks blocked a heredoc source write, allowed `grep '>'`, and flagged a hidden write after the command. This settles the "installed cache is still 2.27.0" gap below; hooks load in sessions started after the update, and Codex PostToolUse behavior remains unverified.

- 2026-10-16: Refactor gate shell-write bypass closed in source (Dev Flow, branch `claude/confident-dewdney-95fa26`). Reproduced first: while `pending`, `python3 - <<'EOF' … open('src/a.ts','w')` passed `hook-command` (exit 0), and a docs-only `git commit` was blocked by an untracked `.claude/worktrees/<agent>/` entry. Root cause of the hollow evidence trail: `prepare` from `pending` baselined edits already made, so reconcile never asked for them. Now `hook-command` statically routes recognizable shell writes through `enforce_write_payload`; new PostToolUse `hook-command-post` diffs against an arm-time dirty snapshot (no HEAD, so later commits are not charged) and records `unprepared_source_changes`, which reconcile requires in the map; `git_status_snapshot` skips untracked nested repos; `prepare` accepts a map in a linked worktree's primary checkout. Lessons: `git check-ignore` rejects `--literal-pathspecs` and `-z` without `--stdin`; a Bash heredoc whose text contains a release command is blocked by the installed gate, so write such test text with Edit (the suite splits the literal, `RELEASE_FIXTURE`). An independent verifier then blocked 44/49 real writes, found false positives, and fixed them before release: quoted `'>'` read as a redirect (posix shlex drops quotes, so quoted operator characters are now masked before lexing), logs/notes recorded by the post check (same tracked-or-new-code rule now), snippet variable targets charging every file read (only literals, `Path('…')` and names assigned literals now), `-Ilib` read as `-i`. It also found a bypass present at base: `bash -c '<write>' && git commit` (now caught by the post check diffing that command's commit; pulls only advance the stored HEAD). Also fixed: comment lines swallowing the next command, `#` inside a word, `$'…'` quotes, `uv run`/`pnpm exec`, Python 3.9 ENAMETOOLONG traceback (fails open). Verifier round 2: gaps closed, 0/44 read-only commands blocked, 47/49 writes blocked (two documented `cd` misses); then fixed escaped spaces in paths, `git -c k=v commit`, and two snippet name-resolution false positives (only the last binding, literal right-hand sides). Kept on purpose: a command merely mentioning `git commit` right after HEAD moved outside the hooks charges that move. Still blind before the command (post check covers): `bash -c`, `eval`, scripts, `npm run`, `xargs`, `find -exec`, formatters, `rm`, `git checkout`, `cd` on its own line or in a subshell, expression targets, variables; a hookless write absorbed by a re-arm before any shell command. Not verified: live hooks in a real session (installed cache is still 2.27.0), Codex PostToolUse behavior, and hook latency on a large repo at arm time. Collision resolution (the maintainer asked to resolve, 2026-10-16): two lineages exist — this fix, and `claude/laya-advise-v2`, which already contains the release-held `codex/credential-keychain-guard` (PR #55, held for live hook proof; its integrator is the Laya session). This fix lands on main first as Dev Flow 2.28.0 / marketplace 2.105.0; #55 is not merged. The combined release must rebase and re-bump (Dev Flow ≥2.29.0, marketplace >2.105.0) and keep both `hooks.json` additions. The vault pre-push guard compares each plugin page's single `version:`, so pages now carry the published `version:` plus `candidate_version:` for a held candidate (the hub already used `candidate_marketplace_version`); the Skill Map canvas keeps the candidate's credential-access node. Installed caches are unchanged (marketplace update is separate).

- 2026-10-15: Weekly Context Doctor configuration refused expired optional reviews. Reviewed OpenWolf (not configured), memory-adapter health (unsupported measurement contract) and host harness (not exercised); retain explicit optional NOT_RUN and renew review to November15. All five required probes and limits remain unchanged. Historical claude_mem capture failures were provider seven_day quota exhaustion; current aggregate health reports zero failures and persisted captures. Supported Claude reauthentication completed; the unchanged expiry probe now passes with refresh expiry November12. Final healthy-run acceptance awaits source/pin release and a new captured lifecycle.

- 2026-10-14: Follow-up hook tracing reproduced a timeout on global-fetch GET /health before inference, despite fast direct probes and the Metal service remedy. The standard node:http candidate removes the redundant TCP probe, retains identity/redirect/size/proxy/abort safeguards and checks the final decode deadline; 26 client contracts and 1586 integration tests pass (four existing skips); required release checks pass. A full isolated synthetic native hook succeeds with Laya latency646 ms. Naturally collected timeouts and failed trials stay preserved; this does not establish post-release live performance or routing accuracy. Diagnostics release0.47.1 is merged and tagged; transport publication and native activation remain pending.

- 2026-10-14: Daily workflow annotation failed with saved `claude_exit_1`; a fresh no-tools synthetic call succeeded, so historical failure stderr cannot be reconstructed and login/model replacement is unwarranted. Shared CLI diagnostics retain bounded redacted failure receipts; both labelers expose failure-tag counts, and skill-fit archives only receipts before transient cleanup. Final diagnostic checks pass 185 tests; broad integration passed 1581 with five skips, plus all three temporary-HOME mise failures passed unchanged under the real Node binary. The 534-test release contract and static config/map/setup checks pass. Same-checkpoint cold MPS measured 3468 ms; CPU trials failed dense/live deadline checks and are preserved. The owned local MPS service now uses PyTorch's documented Metal matmul preference (no fast math): five maximum-size client probes passed at 56–348 ms under the unchanged 800 ms budget, and five synthetic default/Metal answer comparisons were identical. These operational checks are not routing accuracy or human acceptance. Reviewed publication/pin activation remains pending.

- 2026-10-10: Laya's daily AI labeler retained a `context_unavailable` warning because a native Codex session transcript had grown to 348 MiB, above its 256 MiB regular-file admission limit. The shared reader candidate raises only that finite ceiling to 512 MiB, retaining streaming and all exact source-binding checks. A boundary regression reproduces the old rejection at 348 MiB and preserves refusal above 512 MiB. Missing enum context and image-caption hash mismatches remain visible; never repair historical capture or normalize mismatched requests to clear a label gate. Source verification and activation of the reviewed private pin remain separate from model labeling or host reload.

- 2026-10-04: The Dev Flow 2.25.7 write gate reproduced a false source classification for new Obsidian `Projects/.../*.md` notes. The candidate detects ordinary Markdown beneath an actual `.obsidian/` directory and shares that decision across write, reconciliation and release checks. Embedded Git/plugin roots, hidden runtime paths, SKILL.md, executable files, MDX and mixed patches retain source checks. Source validation and installed-host activation are separate; this change does not edit the installed cache.

- 2026-10-02: Context coverage 0.43.0 / marketplace 2.100.0 is merged into main/dev (d3f6a703), hosted CI 2,522 passed, five existing skips, 18 subtests. Both native hosts create private pre-decision snapshots and enum context. The Codex activation probe exposed a 15.5-second delay between its hook and transcript publication; exact session/request match was excluded by the pre-capture timestamp condition. The 0.43.1 patch allows publication within the existing 60-second observation tolerance while keeping exact bindings and pre-decision seal checks. Collection source remains e8c40f12; historical 18 accepted AI labels (13 explicit) remain in their frozen source, with actual source-bound export counts reported separately. Patch labeler checks: 135 passed, one existing skip; scoped Context Manager/config suite: 951 passed, three Node-shim HOME failures and three existing skips. The three failures passed unchanged with the configured actual Node binary alongside the labeler module (139 targeted checks passed). Independent cold and native Fable reviews found no blocker. Both private native snapshot bindings validate against real transcripts under the patch. Publication remains pending.

- 2026-10-02: Functionize PR46 CI run37049439805 passed 2,465 tests but failed the existing fake-Codex termination test on an empty PID file. The fixture emitted a forbidden tool event before persisting its PID, allowing correct immediate process termination to interrupt the write. Persist and close the PID before event emission; keep real labeler code, the kill assertion and its timing bound unchanged. The labeler module passes 113 tests with one existing skip; 20 repeated immediate-tool-kill checks pass. Independent and Fable fix reviews have no blocker. Hosted CI rerun is pending.
- 2026-10-02: Native vault access is restored. Independent comparison confirms Context Manager 0.42.1 and Dev Flow 2.25.7 source matches current main; both Functionize wrappers and all 59 scoped eval/test files match reviewed candidate d0d805a. Twelve offline fixture checks and twelve schemas pass. Fable integration review has no blocking finding. Procedural Memory 0.9.0 / marketplace 2.99.0 remains the target; exact-ref vault/release checks, publication and fresh host activation are pending.

- 2026-09-30: Procedural Memory 0.9.0 / marketplace 2.99.0 candidate completes Functionize recipe-review/status dispatch and an explicitly requested documentation-only recipe-stage alias. The Functionize launcher still refuses staging/promotion/execution verbs; the registry launcher preserves existing raw CLI passthrough. Companion runtime `094aaac` enforces latest approval, exact digest, acknowledgements and stage conflicts; wrappers cannot authenticate human identity or intent. No real recipe decisions, registry writes or runtime source changes occurred. Focused source checks: 123 passed, plus two unchanged sandbox-limited tests passed with required access; runtime guard suite: 64 passed in isolated fixtures. Twelve offline eval scaffold/regex checks and 12 native-case schemas pass; new native model evaluations remain unrun.
- 2026-10-02: Ponytail release CI exposed the same regex timing failure already present on published main da11fe0 (run 36757379532); CREDENTIAL_TAIL and NAME_END diagnostic search/finditer repeated whitespace and overlong-name backtracking. Two suffix-start guards retain runtime anchored match spans, whitespace tolerance and existing timing thresholds. All 351 redaction contracts, including the added before/after span regression, pass; no live pilot labeling/import is activated.

- 2026-10-02: Ponytail 4.10.1 (`6c97ffa48710714672214915ad092e3fc6e85516`, MIT) is an optional standalone companion for Claude and Codex. Dev Flow defers its implementation simplicity ladder and scoped complexity lens to upstream; required checks, behavior and release authority remain with Rhize. Both installed load surfaces matched all 36 inspected files; 11 upstream Node hook/command/package tests passed. User chose full default mode. The static load-surface scan returned LOW/CAUTION with one MEDIUM warning for benchmark command text in an SVG; executable hook files were manually inspected. Full-repository scan is CRITICAL and retained separately (development/benchmark files and other host adapters); optional semantic analyzers were unavailable, binary logos were outside static scope, and four components had partial parser coverage (two SVGs, ponytail-runtime.js and ponytail-statusline.sh); the runtime source was manually inspected. No benchmark or other-host adapter is executed in setup. Lesson: the installed Forge safety wrapper expects old top-level risk fields and falsely emits an empty ALLOW against SkillSpector 2.11.2; use raw risk_assessment and analysis_completeness until that separate defect is fixed. Local simplified-english ingestion was reconciled with existing MIT provenance and verified shared host links; no upstream skill content was changed. Native Codex discovery reports all six Ponytail skills enabled and all three hooks trusted; Simplified English is enabled. Required release checks passed: 493 Dev Flow tests, seven impact-map contracts, all 23 static quality eval cases, manifest validation, config lint and generated map/setup freshness. Cold self-review and mapped reconciliation completed. Fresh desktop/session activation and measured Rhize task benefit remain separate from installation evidence.

- 2026-09-29: rhize-ops 0.29.0 / marketplace 2.97.0 (`1672004`, tag `v2.97.0`). delegate-to-teammate Step 2 now also takes Slack clip/huddle context, from a transcript or huddle-notes canvas, via `references/meeting-context-sources.md`. The connected Slack connector's file-read returns clip audio as base64 with no transcript, so audio-only clips are skipped and never guessed. SKILL.md is capped at 28,000 bytes (`test_skill_stays_under_byte_budget`, now 27,537): put new procedure in references. Pushes are gated by the private vault-context pre-push review; update `Plugins/<plugin>.md` + the hub and run `vault-context review` per changed component. Not yet exercised against a real Slack clip transcript.
- 2026-09-29: The collision report (rhize-context-manager 0.41.0) also reads claude.ai-synced account skills (`~/.claude/skills/synced`), for detection only; resolved outputs are unchanged. This host has 5 cross-origin name collisions: `context-compression`, `context-optimization`, `api-design`, `deep-research` and `rhize-content-engine`. They are same-name, different-content skills that hosts keep apart by prefix. Decision: no rename or `extends`.
- 2026-09-29: The daily AI labeling step (`rhize-context-manager/scripts/pilot_autolabel.py`, 0.42.0) exists as code, tests and docs only; it has not run against real models or the live pilot store. It labels eligible v2 decisions that lack an explicit-choice label: hash-matched, redacted transcript context (session UUID digest to `sessionHash`, user-text digest to `promptHash`, at most four prior turns) goes to two independent no-tools annotators (Claude `claude-sonnet-5-5`, Codex `gpt-5.6-sol`), a Claude `claude-fable-5-1` reviewer settles agreed cases, and `pilot_labels.import_batch(..., supersede=True)` imports the result. Supersession replaces a family-derived AI label with an explicitly judged one (or any AI label with a human one), archives the old record under `pilot/v2/taxonomy-labels-superseded/`, and never replaces a human label or a directly judged AI label. Packets carry only the redacted request and prior turns (tests assert a key whitelist and the absence of Arm A/B, consultation, score, label and request-question data). Subscription CLIs only: login checked before any call, allowlisted child environment, no API-key fallback. Both modules sit outside the collection source digest, which is unchanged (26111b6a...). 490 tests pass and 2 skip across tests/rhize-context-manager, tests/project-launcher/test_pilot_cycle_v2.py, tests/typed-decision and tests/config-lint. Not verified: a live run (Codex `gpt-5.6-sol` availability, Claude `--json-schema` reliability on a full batch, and how many transcripts hash-match are unknowns for the first `--no-import` run); scheduling, the private wrapper and the Codex automation prompt remain operator work. Lesson: `tests/rhize-devflow/test_skylos_evidence.py` had two timing failures (`process_cleanup_unavailable`) inside a full `bump_version.py --check` run that pass in isolation (43 passed).

- 2026-09-29, labeler review fixes (still code, tests and docs only; no live run, import or install): the two independent reviews of the first build were addressed in a second commit on `claude/laya-autolabel`. Redaction now covers the whole message before truncation with the missing token families, a key-name-anywhere line rule and a generic long-key fallback (all length-bounded, tested on a 26 KB dotted run); prior context is user-typed turns only; Codex runs in a private per-call `CODEX_HOME` holding only `auth.json` (refreshed login written back atomically, never logged; measured 33,747 vs 415 characters of user context with `codex debug prompt-input`, the `$HOME/.agents/skills` catalog of about 15K characters remains); the Codex feature lockdown was re-verified against `codex features list` (0.158.0), where `unified_exec` still prints as enabled under an override so only the canary can prove it; the ledger mirrors per-record import dispositions, `import-run <runDir>` settles a saved run, the reviewer needs `native_model_usage` identity and a model distinct from both annotators, supersession archives commit only after the replacement, and inspection runs no longer overwrite `latest-summary.json`. Round 4 (2026-09-29, canary): the live canary showed Claude working and every Codex call killed as a tool attempt because Codex reports its own warnings (the code-mode notice our lockdown triggers, reconnects, transport fallbacks) as `error` items and events; those are now recorded, not fatal. Also `pwd=`, fail-closed string-aware containers, YAML block indicators, npm variants and path-safe entropy redaction, and stricter login pins. Round 3 (2026-09-29): credential names match when concatenated (`PGPASSWORD`, `_authToken`), redaction bounds fail closed, a Codex refresh may never remove or empty login fields (loud warning on a skip), Codex output must be JSON, `import-run` checks the run manifest, and a deterministic import skip is capped at two retries. Round 2 (2026-09-29, after the two re-reviews): redaction normalizes before matching (zero-width, NFKC, homoglyphs, escapes) and covers many more shapes; prior context is bounded by the session's first pilot artifact and omitted when unprovable; the Codex login is locked, symlink-safe and key-checked and a tool attempt is killed at its first stdout line; import-pending ledger rows no longer use attempts. Round 5 (2026-09-30): the path check behind the base64 rule was an exponentially backtracking regex (`sanitize` of `docs/archive/error-lifecycle-management-ARCHITECTURE-PROPOSAL` took 0.48 s, `fullmatch('a'*24+'A')` 1.3 s and doubling per character, and it runs during packet build while the run lock is held); it is now a linear scanner (same path sanitizes in 0.1 ms, a 200K line in 0.16 s), a test runs every module-level regex over adversarial 5K strings, and random base64 with `/` still redacts (residual about 1 in 20,000 blobs parses as words). A completed Codex turn with no message is `codex_answer_missing` (counted toward the failed-call cap); stored call output is sanitized and capped. Still open: the single live canary through both CLIs (the maintainer approved; add a tool-inducing case and an input-token check), then release, repin, `--prepare-only`, `--no-import`, import and launchd.

- 2026-09-29, MCP follow-ups (marketplace 2.95.0, rebased on procedural-memory 0.8.0 / 2.93.0):
  - **Codex and bundled MCP servers:** Codex (CLI 0.158.0) loads a plugin's `.mcp.json` but never expands `${CLAUDE_PLUGIN_ROOT}` or any `${...}` variable. It passes only `HOME`/`PATH`/`USER` to MCP children, and a `config.toml` server of the same name shadows the plugin's. Plugins that bundle servers therefore carry an inline `mcpServers` entry in `.codex-plugin/plugin.json` (`./scripts/…`, `cwd: "."`). `tests/config-lint/test_codex_mcp_parity.py` enforces parity, and also that a Codex-catalog plugin with `.mcp.json` ships a Codex manifest. obsidian-second-brain 1.7.7 and seo-aeo-geo 1.6.0 (a new Codex manifest) are fixed.
  - **Visual-plan viewer:** it runs through `viewer/bin/launch.mjs` (project-launcher 1.12.0), which uses a content-addressed `npm ci` cache under `~/.cache/rhize-plan-viewer/` with a committed lockfile and never writes into the skill.
  - **Refactor gate:** Dev Flow 2.25.5 exempts prose under `.claude/analyses/`.
  - **context-doctor test:** it uses realistic worker deadlines.
  - **Lessons:**
    - `git add <dir>` before `build_skill_map.py` stages those files into whichever commit comes next. Commit per plugin with explicit pathspecs, and check each commit with `git show --stat`.
    - Rebase onto a fresh `origin/main` before running `bump_version.py`: a concurrent release took marketplace 2.93.0 first, and bumping on the stale base produced a colliding version chain.

- 2026-09-29, MCP Tier 1 hardening, following the MCP Skills extension (SEP-2640) and the 2026-07-28 stateless revision:
  - **Skill map:** static skill nodes carry `treeHash`, `fileCount` and `totalBytes` over git-tracked files. `--check-stale` now fails on any tracked skill-file edit (`references/`, `scripts/`, `templates/`) until the map is rebuilt. `validate_skill_map.py` fails skills above 512 files or 16 MiB.
  - **obsidian-mcp-server:** 3.0.0 (2026-04-29) renamed its tools, and the unpinned `npx` had left the vault commands naming tools that did not exist. It is now pinned at 3.6.0 with the 3.x names; `tests/obsidian-second-brain/test_mcp_tool_names.py` checks them against a recorded `tools/list`, which must be re-recorded on any pin bump. dataforseo-mcp-server is pinned at 3.1.1. `tests/config-lint/test_mcp_npx_pins.py` rejects unpinned `npx` servers.
  - **rhize-bridge:** stays a legacy MCP server. It answers 2025-11-25 for an unknown `initialize` version and `-32601` to `server/discover`, a non-modern error so dual-era clients fall back. Hosts get this only after a bridge reinstall.
  - **Name collisions:** `build_local_skill_map.py` reports cross-origin skill-name collisions. On this host it cannot see skills synced from claude.ai.
  - **Visual-plan:** the viewer is installed from a checkout only. Installed copies are 37 files; the 433 MB `node_modules` exists only in a dev checkout.
  - **Lessons:**
    - On a branch whose last commit bumped a version, `bump_version.py --check` with its default base proves nothing: the base is the last `marketplace.json` commit, which is HEAD. Run `--check --since origin/main`. CI passes `BASE_REF`, so CI is unaffected.
    - Local `validate_skill_map.py` uses the stdlib fallback when `jsonschema` is missing, so schema `pattern`/`minimum` constraints are enforced only where jsonschema is installed (CI).
    - A skill directory with a SKILL.md but no git-tracked files is now a `BuildError` ("`git add` the skill"). It used to silently produce `fileCount` 0.
    - Never pipe a gating test run through `tail` inside an `&&` chain without `set -o pipefail`. A failing run committed that way on this branch and had to be amended.

- 2026-09-28: The Dev Flow refactor-evidence gate (2.25.3) resolves the release target from the command itself — a single leading `cd <dir>`, `git -C`, `--work-tree=` or `--git-dir=` — and repo-roots it, so a commit or push into another repository is judged against that repository's receipt instead of the session cwd's. Ambiguous shapes (a later `cd`, subshells, `pushd`, shell variables or substitutions in the path) and non-Git targets keep the cwd behavior, so the gate is never loosened.
- 2026-09-28: Versioned taxonomy labels (`rhize-context-manager/scripts/pilot_labels.py`) import family/phase/areas/risk/choice labels with `human_adjudicated` or `ai_model_reviewed` basis into `pilot/v2/taxonomy-labels`, outside the collection source digest (unchanged by this change). A private, revocable label policy (default human only) decides which bases research uses. The cycle keeps the 200 floor, scores only explicitly judged routing choices, adds per-route (>=15), family (>=4 at >=15) and risk (>=20 elevated/critical) gates, and marks results that include model-reviewed labels exploratory. Family-derived choices count for coverage only.
- Final v2 source verification (2026-09-28): 1,838 repository tests and 18 subtests passed, with five existing skips. All 12 native manifest validations, configuration lint, Dev Flow doctor, skill-map/setup freshness, render idempotence and the 468-test release contract passed. Three isolated implementation lanes and independent Claude Fable 5.1 plan/final reviews identified and corrected failure-classification, binding, subprocess and research-identity issues. Source approval does not establish native activation or task benefit. Private operator tests separately cover snapshot recovery and timeout cleanup.

- 2026-09-28: Workflow pilot v2 separates eligible new/changed tasks from operational events, missing context and held captures. B receives an immutable enum-only request before Arm A consultation; consultation and catalog no-match are recorded separately. Continuations inherit validated context without rescoring. The check wrapper records actual Arm A process evidence while preserving unknown task acceptance and agent usage. Private operator reports v1 and v2 separately; original cohorts and failed experiments are retained.
- V2 development research shares the live routing decoder, requires at least 200 human-adjudicated cases and explicit diversity coverage, and keeps connected session/task/input identities in immutable splits. Missing legacy holdout membership holds research without opening locked cases. Human adjudication, native activation and causal task benefit remain separate from source readiness.

- 2026-09-27: Context-document gate repair reproduces the rejected `.planning/STATE.md` patch and expands the shared prose classifier to `.planning/`, `docs/`, and standard nested context Markdown filenames. Source code, MDX, and mixed source/context edits remain gated. Baseline regression: 17 failures / 13 passes; repaired focused suite: 66 passes. The initial sandboxed Devflow run had 466 passes and the previously observed `process_cleanup_unavailable` subprocess-cleanup failure; the unchanged test passes outside the sandbox. Full suite outside the sandbox: 1,671 passed, 5 existing skips, 18 subtests passed. All eleven plugin manifests, marketplace, configuration lint, generated skill-map/setup freshness, idempotent documentation rendering, and Devflow doctor passed. Cold self-review checked shared write/reconciliation/release consumers and preserved hook approval configuration. Reconciliation uses an explicit rg fallback in the isolated worktree, which has no CodeGraph index. Release: Devflow 2.25.2 / marketplace 2.86.1; the host must load the updated plugin before native-hook behavior changes.

- 2026-09-27: Workflow decision measurement pilot adds opt-in background inference bound to the existing opportunity, visible missing-capture denominators, a deterministic review queue, source-bound human labels/task outcomes and a bounded research coordinator. Stop is observational only; it cannot establish acceptance. Empty allowlisted task signals abstain instead of sending an uninformative request. The coordinator preserves failed attempts and never runs holdout or promotes a candidate. Real human labels and causal task-benefit evidence remain outstanding.


- 2026-09-25: A Codex marketplace upgrade of the released decision-layer source failed because the tracked Codex catalog declared `rhize-media` and listed only Outreach while the existing configured marketplace is `rhize-plugins`. The catalog repair aligns its name and all 11 published plugin paths with the Claude marketplace; the parity test guards this host activation path.

- 2026-09-25: The local Laya decision-layer source now includes bounded shadow candidates for
  skill/workflow fit, governed graph relevance, protected context retention, Dev Flow tool-risk
  and browser QA, authorized model/worker fit, and the existing project-local GSD checkpoints.
  The focused changed-path suite passed 77 Python cases and 11 router cases; a full plugin run
  passed 1,605 cases with 5 skipped and one unrelated process-cleanup timing failure that passed
  alone. Candidate scores leave incumbent decisions and hard gates in force. The private task
  trial ledger reserves duplicate controls under the 1,000,000-token ceiling, validates a
  frozen outcome rubric, and reports only complete matched pairs as evaluable; it cannot enforce
  a host runtime limit. There are no adjudicated real labels, paired accepted-task outcomes, or
  newly scaffolded project receipts yet, so benefit and active promotion remain unproven.

- 2026-09-24: Updating Project Launcher to 1.10.0 during an already-running Codex task left that task's edit hook pointing to removed cache version 1.9.1; `apply_patch` failed before any source edit. The prepared Dev Flow gate and shell edit path worked in the isolated worktree. Start a fresh task after plugin updates to reload hook paths; do not treat installed version metadata as proof that a running task reloaded its hooks.

- 2026-09-24: A disposable 26-file Git fixture produced a source-bound native Context Pack with two entries; the opt-in local Laya shadow scored both and recorded the routed `typed-decisions` checkpoint without altering pack inclusion. A synthetic Dev Flow `check` call recorded four bounded Noul scores and a `verify` candidate bound to the current evidence file hash. This is functional integration only; Laya checkpoint confidence and Rhize task benefit remain unmeasured.

- 2026-09-24: Laya 0.3.20's Jev-compatible server ignores unknown Jev model IDs and
  routes to a base checkpoint. Project Launcher 1.9.1 omits a forced model on local
  calls unless `TYPESAFE_DEFAULT_MODEL` is set; hosted Jev retains `jev-latest`.
  New clients default to shadow because Laya's published generic benchmarks do not
  validate Rhize software-development decisions. A synthetic probe establishes
  connectivity/schema only; evaluate a pinned checkpoint before advisory use.

- 2026-09-24: Devflow 2.23.0 adds a per-invocation `required` prompt-hook policy for an explicit
  implementation task kind while leaving the installed hook on `auto`. The off study condition is
  physical plugin omission, not a runtime gate disable. A frozen 48-prompt product-contract corpus
  checks both Claude and Codex payload shapes, source-bound lifecycle events, prompt hashing, and
  completion parity without provider calls.
- 2026-09-24: the 2.23.1 progressive-disclosure candidate reduces the always-loaded impact-map
  command from 1,606 to 494 words. Deterministic checks retain CodeGraph preflight/fallback, every
  required semantic-map section, prepare/reconcile/dismiss commands, and all reconciliation
  verdicts; detailed examples and troubleshooting remain in an on-demand reference.

- Workflow host attribution now rejects inherited-session-only identity and retains conflicting native signals as unknown. Cross-host canaries must isolate host/session environment markers; historical mislabeled receipts are preserved.

- 2026-09-19: workflow discovery repair adds the canonical RHIZE Content Engine skill,
  declared/approved-root inventory and inert procedural metadata. The opt-in checkpoint creates
  pending opportunities; the task agent records scope, run and source identity before composition.
  Recommendation, decision, execution, validation and capture are distinct. Completion ordering
  remains operator-reported; benchmark evidence lives outside this repository.

- 2026-09-19: paired-measurement commands in `rhize-context-manager/hooks/hooks.json` resolve
  through `${CLAUDE_PLUGIN_ROOT}`. Codex documents this compatibility variable and a versioned
  marketplace cache; source does not embed a specific cache version.
- The checked-out 0.32.0 package and local Codex cache copies at 0.31.0 and 0.32.0 contain the tool
  and Stop entrypoints. Current cache contents do not prove what was present when the failure
  occurred.
- Codex's current user config enables `rhize-context-manager`; it has no `installed_plugins.json`
  registry here. The exact plugin root loaded by the historical task is not recoverable from current
  state.
- A Python missing-file error exits nonzero with stderr. Codex treats a Stop hook's exit code 2 plus
  stderr as a continuation request. Release 0.32.1 suppressed these failures. The corrective release retains exit zero while
  emitting a bounded warning and persisting private diagnostic state.

## General rules

- Benchmark control arms for a safety/workflow plugin should omit the plugin entirely. Do not add
  an `off` branch to a safety gate merely to model the control; it still exposes treatment assets
  and creates a bypass surface.

- Keep private benchmark findings, raw research results and article evidence in the operator's
  consolidated vault. Repository evaluation code, fixtures and versioned validation contracts
  remain with their implementation; machine-local output routes must preserve this boundary.
- Relocating evidence requires source/destination hash verification and a reversible archive.
  Preserve historical receipts unchanged and record their path mapping separately.
- Passive paired-measurement hooks must not block, continue, or alter user work when capture is
  unavailable. Preserve A/B, privacy, scope, authorization, and hook-trust gates.
- Do not mutate the global Codex config or installed cache to repair a version-root issue without
  evidence and a reversible verification plan.

## Open failures

- 2026-10-10: The Dev Flow test-evidence release gate cannot support Python regression evidence in this repository: `test_evidence.py run` exits 2 with `package.json does not exist`; its current runner also has no trusted execution adapter. Actual pytest results and read-only exact transcript recovery remain separate evidence. The transcript-limit patch stays a local candidate; do not manufacture a package manifest, hand-edit a supported packet, or change the pinned runtime to bypass the gate.

- The historical 0.31.0 file absence is not reproducible from current cache state. A source packaging
  omission and wrong compatibility variable are not supported by current evidence; a transiently
  incomplete or removed task-pinned cache root remains possible, but Codex's historical update
  lifecycle evidence is unavailable.
- Native review was completed for the previously presented workflow-selection hook. The local
  opt-in configuration is now present, and a synthetic smoke of the installed Context Manager
  0.36.0 hook emitted the expected checkpoint. Trust status for any later hook digest still needs
  verification in a fresh host session.

## Lessons learned

- Native skill selection alone does not establish correct application. Reconcile upstream defaults
  with the actual brief after loading, inspect current source before factual component claims,
  and retain review-repair evidence. Disabled controls cannot prove a handler re-entry guard;
  hold the request and test the handler separately. A padded direct grid child cannot fully
  collapse to 0fr; put padding on a descendant and retain inert/focus semantics.

- A new global routing tag can change inferred tags for third-party skills. The generic dashboard
  tag increased an unrelated long-negative trigger; precise visual-design/phrase metadata
  preserved the existing resolved-router gate. Test the whole resolved corpus, not only the new skill.

- Vault prose cannot be recognized from software-repository folder prefixes alone. Use a filesystem vault marker with project/runtime boundaries, and exercise the same classification in write, reconciliation and release paths.

- Native eval scaffolds must require explicit fixture mode and refuse pre-existing or symlinked write targets before any write. Grade staging separately from checks, and bound regex lookaheads to the current command so valid chained operations are not penalized.
- Use this repository's Python environment for plugin tests; the companion runtime virtualenv lacks PyYAML and makes unrelated skill-map parsing checks fail. Distinguish a wrapper's documented authorization policy from runtime technical enforcement, and preserve raw passthrough when it was already part of the contract.
- A new skill must update both the generated inventory and central evaluation catalogs/coverage.
  The core and ops compatibility copies remain byte-identical. Release CI caught this omission.
- Preserve the pinned incumbent memory core byte-for-byte. Procedural metadata preview extends it
  only through an opt-in assembler; changing a source hash is not permission to repin Arm A.

- Keyword classification failed negated destinations and quoted instructions in two frozen
  diagnostic sets. Use the current task agent's full conversation context for workflow choice;
  capture pending/skipped/unavailable outcomes rather than adding unbounded routing rules.
- The Dev Flow prompt gate repeatedly interrupted work when a complete impact map existed but its
  separate `prepare` call was missed. The repair auto-prepares only one recent complete map bound
  to the exact prompt receipt ID and discovery query; ambiguity, stale metadata or invalid sections
  remain blocked.
- A selection receipt is not proof of workflow execution. Keep run/source bindings, latest stage
  status and separate decided/selected counters; preserve failed experiments and missing data.

- An infrastructure failure on Codex Stop differs from a normal silent hook skip: stderr plus exit 2
  is interpreted as a request to continue the agent. Non-blocking telemetry hooks must protect the
  process boundary as well as catch errors inside the script.
- Marketplace version bumps must be followed by `scripts/render_skill_map_docs.py`; the full-suite
  idempotence check catches stale generated README version tables even when skill inventories do
  not change.

## Last session

- 2026-11-01 frontend integration: all 18 native cases accepted after documented repairs;
  final narrow corrections passed cold self-review, 28 focused checks and the 852-test release
  gate. Earlier independent source review remains valid for the integration. Exact-head hosted
  CI and merge are separate release steps; installed activation and measured product benefit
  remain unverified. No protected files, installed caches or model authority changed.

- 2026-10-10: Diagnosed the daily labeler warning as a 348 MiB regular transcript excluded by the 256 MiB ceiling. The minimal 512 MiB candidate preserves all binding checks, passes 139 reader tests (one existing skip), and verifies the original immutable request in 1.608 seconds without labeling/importing it. Independent review found no code blocker but requires supported test-evidence; the current runner is unavailable for this repository. Missing enum captures and image/referent mismatches remain deferred. No model labeler, holdout, promotion, historical runtime change or native-cache reload occurred. Publication and current-runtime pin remain held.

- 2026-10-06: Codex native multipart prompt text concatenates captions without separators; the AI-label transcript reader inserted newlines and rejected exact immutable snapshot hashes. Context Manager 0.43.2 / marketplace 2.100.3 preserves native concatenation for Codex and Claude newline separation. Synthetic native regressions fail before the repair and pass after (137 passed, one existing skip); the wider source-binding/configuration suite passes 992 with two existing skips. The 534-test release contract, seven impact-map contracts and generated map/setup/config checks pass against published Dev Flow 2.25.8. Independent native Claude Fable 5.1 review found no blocker; cold coordinator review verified the only transcript consumer discards assistant turns, no alternate Codex reader exists here, and private actual snapshots supply host parity evidence beyond the synthetic fixture. Native capture/hook source, collection digest, host trust and Arm A authority are unchanged; the reader and importer stay outside the collection digest. Labels are AI-reviewed silver data, not human acceptance or task-benefit evidence. Publication and final operator repin are pending.

- 2026-10-04 Obsidian-note gate fix: reproduced the source-gate rejection for both native writes and Codex Add File patches. All 138 focused gate tests and the full 533-test Dev Flow release suite pass; config tests pass 91 with two existing skips. Manifest validation, doctor, map/setup freshness and config lint pass. Cold self-review found no blocking scope or boundary issue; no independent agent ran because this side conversation forbids delegation. The 2.25.8 candidate leaves the active 2.25.7 installation untouched to avoid disrupting the main thread. Passive workflow measurement could not write its protected receipt; that does not alter test results.

- 2026-09-30 Functionize lifecycle candidate: wrappers, public documentation, discovery metadata, synthetic native cases and generated source inventory are prepared on `codex/functionize-plugin-completion`. Independent review found no blocking implementation findings. Full source validation: 2,453 passed, five existing skips and 18 subtests; seven unchanged Node checks passed after bypassing the version-manager shim with the installed binary (no host trust changes). The 492-test release contract passes before commit; commit-bound verification follows the candidate commit. Fable findings on scaffold target safety and grader false positives are addressed; final targeted verification follows. Publication and installed-host activation are not complete. Arm A remains authoritative; Laya Arm B remains shadow-only.
- 2026-09-24 Devflow Harbor v2 source candidates: T1 and T2 were built as separate commits in an
  isolated worktree. Provider-free routing/lifecycle and full Devflow validation passed. No Harbor,
  Docker, provider, installed-cache, automation, vault, or benchmark-output mutation occurred.

- 2026-09-19 workflow repair: Context Manager 0.33.0 and Procedural Memory plugin 0.6.0 source
  prepared. Independent read-only review found no remaining blockers after counter/router review.
  Runtime metadata/staging and local graph are a separate runtime change. Broad hook activation,
  native trust and graph approval remain separate; no frozen Harbor treatment was changed.

- 2026-09-19: verified no other reachable branch or shared checkout contained a fix, added a
  fail-silent process boundary to all four native paired-measurement events, and added isolated
  version-root and repeated-Stop regression coverage. The 120 Context Manager tests and 362 Dev
  Flow release tests pass. Version 0.32.1 is prepared but not installed in Codex; active tasks must
  reload and the changed hook definition must be reviewed/trusted by the host.

## Benchmark capture follow-through — 2026-09-19

- Model metadata may first become visible near the transcript tail at Stop. Capture now persists
  that bounded, matching-session observation even without a pending pair. Later prompts may use
  the session cache; existing receipt model/answer-status fields remain unchanged.
- A clean native smoke must use an explicit stdin boundary. A Python heredoc inherited by a
  Claude subprocess contaminated the smoke prompt; this was not host-added action guidance.
  Controlled answer drivers already use explicit stdin PIPE and were unaffected.
- The expanded exploratory memory screen completed 180 calls across both hosts, with frozen
  source snapshots preserved before this patch. Synthetic transport completion and term checks
  are separate from semantic review and do not establish general benefit.
- Cold source review checked stale-turn handling, no-pair persistence, scope, bounded transcript
  reads and immutable prompt-time evidence. Focused regressions cover each boundary. Version
  0.32.2 follows the separately merged 0.32.1 hook-containment release; installation and observed
  native activation are verified separately from source checks.

- Independent model review found delayed-Stop and replay-counting edge cases in the initial patch.
  Explicit turn bindings now survive unmeasured prompts, while late-resolved model identity is
  excluded from pair identity. Regressions pin both cases and mixed prompt/Stop turn-id presence.
  Hosts that omit explicit turn identifiers cannot supply a reliable stale-event comparison.

## Passive measurement corrective release — 2026-09-19

- Verified the four passive hooks still suppressed missing entrypoint and runner failures on base
  5788492, after the separate 0.32.2 attribution fix. No historical cache cause was established.
- Claude Code Fable (native observed claude-fable-5-1) reviewed the full private plan before source
  implementation. Incorporated flock/fd inheritance, detached stdio, dead-worker lock probes,
  superseded-install eviction, quiet oversized-payload handling and atomic warning deduplication.
- New stdlib runtime separates foreground and worker diagnostics from actual A/B completeness.
  Missing/corrupt diagnostic storage remains unavailable, never healthy; runtime recovery cannot
  reconstruct lost measurements. No existing capture/attribution engine or budget was rewritten.
- Baseline: 214 focused tests passed. Corrected full suite: 1,461 passed, 5 skipped and 18
  subtests passed; Dev Flow release suite: 362 passed. Marketplace/all ten plugin manifests,
  configuration lint, map freshness, setup-artifact freshness and doc idempotence passed.
  Packaged failure/recovery exercises do not establish native-host activation.
- Full-suite concurrency testing reproduced macOS ENOENT during simultaneous O_CREAT|O_NOFOLLOW
  lock creation. Exclusive creation followed by no-create reopening preserves no-follow safety;
  25 repeated concurrent first-create/dedup cycles passed. Process-inspection and Git-hardlink
  tests require execution outside the restricted sandbox; both pass with required access.
- General rule: passive measurements may let user work continue, but failure must remain observable.
  A worker that retains a host pipe can block the host despite start_new_session; disconnect all
  stdio and validate the inherited lock. A/B receipt completeness is separate from runtime health.

- Fable implementation review found no security/data-integrity blocker; its minor warning-cadence
  correction, active-worker eviction protection, long-running status advisory and detached fixture
  cleanup were incorporated. Runner success returns0 and resolved installation identity match
  were verified directly. No new worker watchdog can orphan separate native process groups.

## Skylos advisory integration — 2026-09-19

- Devflow can consume an explicitly provided, source/base/policy-bound Skylos 4.38.0 report.
  Scanner execution is optional and isolated on macOS with a dedicated runtime; no automatic
  installation, hooks, uploads, source execution or cleanup is added. Context Pack remains WATCH.
- The approved inert sentinel verified selected-source reads, unrelated-content denial, denied
  source writes/networking, scratch writes and unchanged source. Serial scanning avoids IPC
  permissions; direct Command Line Tools Git avoids Apple's launcher shim in the sandbox.
- All 13 real fixture pairs ran. Seven Arm B cases had findings, four were incomplete and two had
  no findings. Strict rule/location matching detected 5/9 targets; two expectation mismatches and
  two missing-test-impact targets remain explicit in evals/skylos/RESULTS.md. No task-benefit claim.
- The 407-test Devflow suite passed. Independent implementation review passed after fixing malformed
  input handling, failed/missing coverage, non-Python behavior gaps and read-only Git boundaries.
- General rule: schema/digest acceptance is consistency and freshness, never an execution
  attestation. Static findings cannot prove regression coverage or approve release. Required
  checks must complete; non-applicable language checks must be explicit.
- Runtime support is initially macOS/Apple Command Line Tools. Other hosts fail closed.
  The existing test-evidence runner still reports execution_unavailable.
- Final merged-tree validation: 1,507 tests passed, 5 skipped and 18 subtests passed. All ten plugin
  manifests, marketplace, configuration lint, skill-map/setup freshness and doctor passed. Tests
  using temporary HOME must use the real Node binary rather than the mise shim.

## Local Laya and typed-decision research — 2026-09-24

- Laya 0.3.20 imports and serves on loopback on Apple MPS outside the restricted tool sandbox. A real
  `typed-decisions` request routes to `convaiinnovations/laya/typed-decisions`; the generic response
  `model` is `laya-rl-agent` and does not identify the checkpoint. The shipped checkpoint emitted an
  invalid-temperature warning on first load, so confidence is not yet calibrated for Rhize tasks.
- Laya requires a nonempty `instructions` field on every typed question. The old synthetic Project
  Launcher probe returned HTTP 422 without it. The corrected project-local copy passed a live
  synthetic probe and the GSD verifier multi-check contract, both in shadow mode.
- Karpathy autoresearch's original training code needs NVIDIA CUDA. The local Rhize research runner
  applies its fixed-evaluator and keep/discard method to Laya checkpoint, question and threshold
  candidates. Its `prepare` phase physically separates train, validation and holdout files; candidate
  search does not receive a holdout path. A four-case synthetic run verified search and one-time
  holdout mechanics only; no real benchmark labels or software-task benefit exist yet.
- Foreman-style GSD checks produce a deterministic observational directive and numeric assessment
  receipts. They do not steer, stop, retry, finish or approve a worker. Graph relevance, Dev Flow
  lifecycle supervision, calibration, and matched task-benefit trials remain open workstreams.

## Rhize Outreach plugin — 2026-09-21 (EXAMPLE-180)

- Added the internal `rhize-outreach` plugin as the control/distribution layer for the separate runtime. Claude and Codex manifests expose setup, doctor, campaign, business review/manual entry, package review, email review and delivery reconciliation skills.
- The seven-stage loopback wizard installs pinned runtime commit `5104082e2e17ac8663a20f165e6247485927e4cc`, keeps non-secret settings in Application Support and writes entered credentials only to macOS Keychain. Gmail/GHL default to draft-only; Vercel defaults disabled.
- Setup verifies runtime/template compatibility and can run the redacted runtime doctor plus exact workflow-skill resolver without discovery, provider writes, publishing or sending. Generated operator handoff files contain variable names and local-entry instructions, never secret values.
- Focused evidence: Plugin Creator validation passes; offline evaluation 12/12, plugin tests 4/4 and setup-manifest tests 36/36 pass. The complete repository suite passes 1,538 tests with 5 skipped and 18 subtests. Generated skill-map/catalog/docs include the new plugin and outreach/prospecting/PostgreSQL/Supabase tags.
- No production Supabase deployment, data cutover, provider call, public deployment, email draft creation or send occurred. Shared-repository migration and live connector execution remain later reviewed slices.


## Jev/Laya Project Launcher decision path — 2026-09-24

- Verified against a disposable local install of `get-shit-done-cc@1.42.3`: Claude Code
  exposes `/gsd-autonomous`, and `gsd-sdk query agent-skills` loads the project-local
  typed-decision skill for `gsd-planner`, `gsd-executor`, and `gsd-verifier`. The older
  `/gsd:autonomous` handoff text was stale for this host.
- Project Launcher installs a Jev-compatible standard-library client, merges GSD
  `agent_skills`, and adds agent-scoped start/stop hooks. The stop hook checks an agent's
  own receipt; a synthetic probe and status check gate the ready claim. Provider
  unavailability is explicit, and no hosted call with real project content has run.
- Focused tests use a local fake `/v1/systemone` server. These prove wire validation,
  config preservation, malformed-response fallback, privacy-safe receipts, and per-agent
  receipt matching, but do not establish Jev/Laya accuracy or task efficiency gains.
- The full nine-workstream implementation and Arm A/B benchmark ladder remain in the
  vault plan. Duplicate coding-agent control runs have a hard 1,000,000-token ceiling;
  no such run has been spent yet.


## Rhize Outreach graph installer — 2026-09-24

- The selected-business graph runtime is pinned to `c8778dda0bba65380bee5d8a7bf99e214a8b22fa`. It runs locally through Codex CLI and stops for human package and email review. It does not send email or publish pages.
- Marketplace Outreach setup is a token-protected loopback wizard for local prerequisites, storage location and explicit pinned install. Config is path-only. Legacy credential-collecting setup code was removed.
- The current plugin has no GHL/Gmail, shared Supabase, Resend or Vercel adapter. Background website generation cannot execute the UI/UX Pro Max CLI or browser-rendered visual QA; the run receipt must keep those limitations explicit.
- After upstream marketplace 2.81.0 shipped, rebased the Outreach candidate onto that release so Dev Flow 2.24.0 and Context Manager 0.35.0 remain intact. Candidate versions: marketplace 2.81.2, Outreach 0.2.0, core 1.0.6, ops 0.25.2.
- Post-rebase checks: setup wizard 5/5, focused plugin/core setup tests 19/19, outreach eval 5/5, Dev Flow tests 427 passed, plugin config and skill-map checks passed, and setup-artifact freshness passed. The coordinated version check reports no pending release-contract errors.
- Plugin commit `661172e9b3d4734f5edc260c293878fe9029f7ac` is published on marketplace `main` and tag `v2.81.2`; the feature branch is also pushed. Runtime commit `c8778dda0bba65380bee5d8a7bf99e214a8b22fa` remains a pinned separate source branch. A fresh-machine install and external delivery have not been run.

## CI hardening — September 27, 2026

- Local CI changes consolidate PR version validation into the static release-contract job,
  restrict push validation to main, and keep executable instruction/reference Markdown in
  scope while skipping narrative docs. Pure validation cancels superseded runs; marketplace
  tag publication retains serialization without cancellation. No runtime, hook, manifest or
  plugin version changed.
- Actions resolve to verified commit SHAs; Python test packages and Claude 2.1.278 are pinned
  and cached. The npm validator wrapper requires its explicit install.cjs binary-copy step;
  `npm ci --ignore-scripts` alone leaves its executable unavailable. Static manifest validation
  needs no model login or provider call. Existing Dependabot cooldown is retained.
- Actionlint, all twelve static manifest checks, configuration lint, doctor, skill/setup
  freshness and render idempotence passed locally. Three focused CI contract tests passed.
  Full repository suite passed: 1,639 tests, five pre-existing skips and 18 subtests (334.96s).
  Version contract passed its 435-test suite (166.40s). The initial sandbox-denied process
  cleanup retry passed unchanged with required permissions. Hosted green and docs-only no-run
  evidence remain the publishing coordinator's acceptance gates.

2026-09-27 CI review correction: stateful tag/OIDC publishers explicitly use queue:max with cancellation off. This preserves up to100 pending runs; default concurrency retains only one pending run. Pure CI cancellation stays enabled. No release/tag was triggered to test publication.


## Workflow context coverage — October 2, 2026

- Fresh v2 request snapshots are redacted before persistence and immutable before consultation.
  Explicit earlier same-session user-request links enrich label context without changing ancestry.
- Background observer classification requires positive launcher flags and exact native source
  bindings. A native user role, quoted prompt or working directory alone is insufficient.
- Private request provenance never becomes enum-only Laya scoring input. Snapshot faults defer
  labeling and record bounded diagnostics while the incumbent task continues.
- Collection source changes remain strict cohort boundaries. Label reports partition recorded
  coverage by source; reviewed historical runtimes preserve prior research without pooling.
- Capture readiness and synthetic fixtures do not establish context yield, routing accuracy or
  task benefit. Final release/activation evidence is retained in the private implementation plan.
- Final Context Manager/config integration: 951 passed, three existing skips. Release contract:
  494 passed. Full repository checks initially hit 14 sandbox-only cache/socket/process/Git
  access denials; all 14 passed unchanged with required access. Manifest/config/map/setup and
  impact-map reconciliation passed. Independent cold review passed; Fable conditions verified.

## Credential CLI safeguard candidate — October 15, 2026 (ET)

- Isolated `codex/credential-keychain-guard` from 6203848; primary checkout's unrelated STATE edits preserved. Impact map prepared before source edits and expanded for required skill-evaluation callers. Candidate Dev Flow2.27.1 / Core1.0.7 / Ops0.30.1 / marketplace2.104.6; no installed-cache or global host configuration changes.
- Added a deterministic PreToolUse guard for explicit Keychain Access GUI targets, plus a shared CLI-first credential-access skill. Reuses OS CLI/private child-process conventions; no credential store/dependency added. Code-mode wrappers pass through to guarded nested tools. Existing refactor/protected-file gates unchanged.
- Independent review reproduced and corrected ordinary shell escaping/literal subprocess bypasses, source-wrapper false positives, newline source-read bypass, and unrelated heredoc false blocks. Final guard SHA256 `3d8238dcf0fb62297b334278d62e9e406c43f91c58b030da8266edb91bd8a3eb`; 29 focused tests independently pass. Ten shipped Dev Flow skills now have required routing/quality/benchmark specifications; Core/Ops catalog and inventory-count mirrors cover66 total skills and remain byte-identical. These specifications are not measured productivity outcomes.
- Final-source native Codex0.162.1 code-mode canary: actual PreToolUse allow0 then deny2 on the incident MCP tool name; harmless marker server received only the allowed request. Exact reviewed session-flags hook was hash-trusted for that invocation; no trust-bypass flag used. This proves the native callback path with marker-backed tools, not the active desktop CUA broker or installed package activation.
- Earlier native Claude2.1.284 canary also recorded allow0/deny2, against the earlier guard SHA81dab7c. Refreshed full-plugin attempt was stopped by the provider safety classifier before tool dispatch. No final-source Claude or installed/desktop activation claim; do not evade the classifier or count a model refusal as a guard pass.
- Release remains HELD on current-source Claude/package/desktop verification. Active Laya authority requested by the user is also unfulfilled: the active developer workflow contract says Arm A authoritative and Laya shadow-only. No registry mode, model policy, research label, schedule or historical cohort changed.
- Guard/probe fixtures never read credentials, evaluate supplied JavaScript, or launch real apps. Explicit-action matching is a workflow guardrail, not a sandbox for arbitrary encoded code, opaque app handles, or host tools that omit hooks. CLI secret-output prevention remains procedural guidance.
- Final full repository run:3391 passed,6 existing skips,12 existing fork-deprecation warnings,18 subtests passed in374.53s. Dev Flow564-test release contract, impact-map contracts, generated map/setup freshness and config lint also pass. Initial catalog collection failure,300s timeout,14-failure inventory run and1-failure ambient-state run are retained in private evidence; final run used a900s deadline. Release/activation holds are separate from source-suite success.

- Consumer verification:95 affected inventory/routing/guard tests passed. Regenerated deterministic development corpus/control baseline on unmodified6203848: all279 previous baseline records and199 existing corpus rows unchanged, four credential cases added; candidate routes both new positives correctly without changing any previous route. No routing thresholds, named historical snapshots or research cohorts changed.
- The remaining Node failure reproduced on unchanged base6203848: invalid localhost override fell back to the real running Laya service. Existing transport preload now records the selected registry endpoint and returns unavailable for that one fixture; assertions retained and strengthened, production behavior unchanged. A second lexical Functionize fixture now isolates HOME/XDG/typed state/suggestion logs with a valid temporary mode-off registry, retaining all three assertions and avoiding model transport;5 traversal tests pass. Independent final consumer/fixture reviews found no further material issues.

Lessons: discoverability is insufficient when credential use is a later substep; preserve independent proof of hook interception, current-source identity, and actual package/desktop activation. Build the catalog after registering new skill files and update all skill coverage fixtures before running the full suite.

## Credential verification follow-up — October 16, 2026 (ET)

- Exact authority source: Context Manager `scripts/workflow_selection.py:176` emits “Arm A remains authoritative; Laya is shadow-only” through the UserPromptSubmit additionalContext hook (`hooks/hooks.json:27`, script lines441–449). Installed0.47.3 has identical `workflow_selection.py` bytes. The `workflow-fit` registry separately permits only `shadow` and has no deployable policy; Dev Flow `typed_selection.py` accepts only disabled/shadow and never takes action. These are separate restrictions, not a missing credential-skill match.
- Active workflow selection requires a scoped developer-contract revision and a bounded dispatcher/policy with matching registry, host integration, tests and validator mirrors. Changing hook prose alone does not implement it. Preserve deterministic credential denies and existing approval boundaries; no Laya authority, research labels, cohorts or promotion gates changed here.
- Current frozen guard remains SHA256 `3d8238dcf0fb62297b334278d62e9e406c43f91c58b030da8266edb91bd8a3eb`;29 focused regressions pass. Native Claude2.1.284 `/hooks` confirms the current inline plugin's universal credential PreToolUse registration. A documented direct-shell allow control printed its marker without a callback receipt, so no negative probe followed and this is not blocking proof. No supported model-free hook tester was found in the inspected help/UI/docs; the earlier provider refusal was not retried or evaded.
- The native host's existing startup updater auto-updated unrelated plugins and left Claude2.1.301 with a stub launcher and incomplete optional binary. Standard npm reinstall restored the tested2.1.284 wrapper/native binary; `claude --version` passes. A one-command postinstall allowance was required by npm12; global npm/updater policy is unchanged. Subsequent diagnostics use documented process-local `DISABLE_AUTOUPDATER=1`. Those host updates are distinct from candidate activation, which has not occurred.
- Release remains HELD: current-source Claude deny interception, actual installed hooks and fresh desktop/CUA activation remain unverified. Package registration, old-source callbacks and model refusal are not substitutes. Cold self-review distinguishes these evidence levels; no main merge or release was performed.

Lesson: a native direct-shell marker does not prove hook interception; verify recorder registration and callback dispatch before relying on it. Check native host background updater behavior when constructing a reproducible verification session.

## Bounded credential workflow source verification — October 16, 2026 (ET)

- Prepared/reconciled source for Context Manager0.48.0, Dev Flow2.27.2, Core1.0.7, Ops0.30.1 and marketplace2.105.1. The content/general pilot wording now scopes its shadow contract; separate credential-procedure cosign can select fixed credential CLI instructions at task intake and later tool calls. It never executes commands, grants permission, stops a pending call by itself, or clears the unchanged credential guard3d8238dc. Installed/live state remains untouched under this chat's developer instruction.
- Enum-only local model requests and private receipts exclude raw prompts/commands/accounts/credentials. Fixed procedure catalog and policy hashes agree in Python/Node. Explicit audited manual activation requires a known checkpoint and exact policy/instrument binding; automatic cycle/cohort reuse is rejected. Independent review found a missing runtime-state constraint, now fixed in both readers with regression coverage. Schema-specific constraints retain the common required shape.
- Clean full repository suite:3,411passed,4skipped,18subtests passed in443.70s. Focused run123passed/1optional-schema skip; disposable schema-enabled verification58passed without skips; affected policy/environment tests21passed. Required commit-bound release contracts pass:564Dev Flow tests, impact-map contracts, all four plugin version bumps, generated map/setup freshness and config lint. Manifest/config/map/setup freshness checks pass. No tests were disabled; the initial incomplete run and its failures remain recorded. Temporary-HOME fixtures require the actual Node binary on PATH, preserving their assertions.
- One real local Laya synthetic shadow request returned a legal procedure with no active guidance emitted. The independent final source/delta review found no remaining material source issues. No task-benefit, final-source native Claude interception, installed/trusted hooks or fresh desktop/CUA activation claim; those native requirements keep release held despite explicit user release/installation authorization.
- Source WIP79201f8 was committed before moving out of temporary storage. The durable worktree is `$HOME/dev-local/RHIZE/.worktrees/credential-keychain-guard`, branch `codex/credential-keychain-guard`. The running Claude session owns the separate `claude/laya-advise-v2` worktree; inspection found21dirty paths with no current overlap against this branch. Primary main's unrelated STATE.md and Claude's staged/unstaged files are untouched. Its plan reaches the shared workflow-fit registry/contract; reconcile credential policy bindings and broader advice semantics before integrating either branch. Reconciled in the integration merge (2026-10-16): the credential policy lives on its own manual-only `credential-procedure` decision (CLI-only, known checkpoint, no cohort, never advise); `workflow-fit` stays the content/general advise decision.
- The source change begins a separate future workflow collection cohort. Historical labels/cohorts, research gates, modes, schedules and installed caches remain unchanged. This chat's workflow consultation was a catalog no-match; outcome remains undetermined, with no invented usage or acceptance metrics.

Handoff: docs/handoffs/credential-workflow-activation.md. Source/CI, installed files, active authority and native enforcement remain separate outcomes. No main merge, release tag, installation or live activation has occurred.

Lesson: keep concurrent Laya work isolated by branch and check planned decision ownership as well as current changed-file overlap. A source-valid active guidance policy still needs native delivery/enforcement proof before a verified rollout.

## Laya advise everywhere — October 16, 2026 (ET)

- Shipped on `claude/laya-advise-v2` (worktree `$HOME/dev-local/RHIZE/.worktrees/laya-advise-v2`): the `advise` mode and the majority-baseline gate (paired Clopper-Pearson against the frozen majority baseline, alpha spending, at least 30 promotion cases; critical decisions need at least 10 critical cases and zero critical misses), the retired 200-label floor for workflow fit, the shared `typed_advice.py`, advice surfaces for workflow fit, procedure pick, skill fit, Dev Flow next action and browser QA, model routing and the GSD directive, the S4 `check_plan.py` relaxation planner, the generic choice labeler, the advise cycle and scoreboard rows, and the `credential-procedure` rename of the credential policy. Plan: `docs/superpowers/specs/2026-10-16-laya-advise-everywhere-plan.md`; it overrides invariants I5, I6 and I8 of the 2026-10-11 plan (noted there, history not rewritten). Versions: Context Manager 0.48.0, Dev Flow 2.28.0, Ops 0.31.0, Project Launcher 1.15.0, Core 1.0.7 (unchanged), marketplace 2.108.0.
- PR #55 (credential guard and credential workflow) is integrated in this branch (merge commit 14f3850). Close #55 as superseded after this branch merges.
- Verification: full suite 3943 passed, 7 skipped; one timing-sensitive test was fixed along the way. Skill map and docs regenerated; config-lint plus skill-map suites 308 passed, 2 skipped; `bump_version.py --check --since origin/main` passes (5 changed plugins bumped). The default-base `--check` reports Context Manager unbumped only because its base is the intermediate commit 79201f8 (0.48.0 was bumped there and deliberately not re-bumped). No live Laya promotion has been exercised: every decision ships in `shadow` and none is in `advise`.
- Activation is still pending and separate from source: plugin update on the machines that use it, the daily job lines for `choice_labels.py run`, `decision_cycle.py run` and `pilot_cycle.py`, and fresh sessions so hooks reload. Until the cycle earns a gate or an operator pins a mode, no advice is shown anywhere.
- Process lesson: an earlier advise worktree under `/private/tmp` was purged by macOS and its uncommitted S3 work was lost; recovery came from the committed S1/S2 branch. Long-lived worktrees now live under `~/dev-local/RHIZE/.worktrees/` and carry a `wip:` commit after every handback (global CLAUDE.md and Codex AGENTS.md carry the no-`/tmp` rule).
- Released 2026-10-17: PR #56 merged to main as `b158c26` (after merging main's refactor-gate fix `ecbca24`). Final versions: Context Manager 0.48.0, Dev Flow 2.29.0, Ops 0.31.0, Project Launcher 1.15.0, Core 1.0.7, marketplace 2.109.0. PR #55 is closed (its commits are on main). Final review round (Dev Flow merge gate, security review, Codex) found S4 and gate-statistics gaps; all fixed before merge (spec §12) and Codex's re-review reported none blocking. Final full suite 4278 passed, 7 skipped, one unrelated load-timing flake (`test_skylos_evidence.py`) that passes alone; CI found one host-dependent test (`typed_selection` bound `call_laya` at import), fixed in `67496fc`.
- Activated 2026-10-17: Claude and Codex hosts run the merged code (installed `typed_advice.py` hashes match main; marketplace clone at `b158c26`). The live registry validates under the new contract: skill fit keeps its earned `cosign`, every new decision reads `shadow`. The daily autolabel job now runs at 07:30 and 19:30 and its skill-fit loop also runs `choice_labels.py run` before the cycle and `pilot_cycle.py` (workflow fit) after it, with a 1200 s budget; the workflow labeler is repinned to a `b158c26` runtime. Dry runs of the labeler and cycle pass. Not yet observed: a natural advise record, label or cohort (none exist yet), and fresh native sessions on the new cache.
## Daily learn harvest capture — October 15, 2026

- The 2026-10-15 harvest completed strict `baseline_not_run` rendering with a fresh receipt;
  Headroom remained approval-held, friction search returned index metadata without observation
  details, and no queue entries or monitor watermark were changed.
- Operational lesson: close each routine-phase step before issuing the next command. Shell
  command lists continue after a failed `begin`, so keep each phase transition sequential and
  verify its result before issuing source commands; otherwise a source helper can run outside
  lifecycle capture.

## Decision pre-mortem rename — coordinated release slice

- Renamed the canonical Ops skill to `decision-premortem`; updated UI, current docs,
  both evaluation inventories and matching descriptions. Old invocation is replaced;
  historical business evaluation paths/results remain intact. Scope now includes
  concrete business, project, team-process and personal decisions. Financial checks
  are conditional; the same five-step sequence, evidence standards, residual-risk
  treatment, numeric audit, commitment gates and actionable tripwires remain. Body: 1007 words.
- Native Fable5.1 job `048ec079-e386-45ea-b30e-4f0783b7998a` found no blocking text
  defects and applied the skill to a synthetic study plan. Partial validation and
  unsupported output assumptions are preserved in `evals/business-premortem/fable-decision-scope-pass.md`.
  Added analysis-date/time-to-test and explicit time-feasibility clarification after review.
- Focused checks: 41 passed, 2 existing optional skips; skill validator and17 static
  routing cases/15 quality anchors pass. Business arithmetic/date self-checks pass.
  These do not establish native discovery, calibrated prediction or real-world benefit.
- Coordinated release ownership belongs to the Perplexity marketplace session. This
  source slice intentionally leaves version/changelog helpers, generated inventory,
  vault exact-ref reviews, combined release checks, push/merge and host updates to
  that coordinator; no independent release or installation is claimed here.

Lesson: broadening a decision method requires checking nonfinancial constraints and
pre-commitment test feasibility, while preserving all financial safeguards where relevant.

## Perplexity marketplace publication and general-use configuration — 2026-10-17

- Candidate marketplace 2.111.0 publishes Perplexity Research 0.2.0 as a self-contained
  Claude/Codex plugin with eleven MCP tools; Core 1.0.9 and Ops 0.33.0 synchronize
  68 skills across 12 plugins and include the coordinated decision-premortem rename.
- Canonical CLI, MCP, browser adapter and technical docs now live under the plugin.
  The development snapshot builder retains an explicit distribution allowlist.
  Shared Core/Ops evaluation catalogs and scripts remain byte-identical.
- Runtime paths, selected Python and Keychain service are configured in private JSON,
  with neutral shipped defaults and a documented schema. Malformed/oversized/shared/linked
  configuration and unsafe service names fail closed. Detached workers retain the service.
  Existing users explicitly configure their previous paths/service; no automatic migration,
  credential refresh, query submission or deletion occurs during installation.
- Both skill bodies use organization-neutral instructions. Publisher/catalog ownership and
  optional setup-hub integration remain identified. Decision pre-mortem needs only task inputs;
  no organization-specific configuration is required. Historical behavioral evals remain partial.
- New regression coverage includes portable copied-plugin startup, invalid runtime/dependency,
  private JSON validation and worker propagation. Required final check and installed MCP results
  are recorded in the release evidence update below when available.

Lesson: portable plugin packaging must preserve private state explicitly through configuration,
while validating that same configuration at CLI, MCP and detached-worker boundaries.

## Perplexity release review and local verification — 2026-10-17

- Native Fable5.1 reviewed runtime, packaging and the accepted fixes in three completed
  jobs. No remaining source blockers; review IDs/dispositions are recorded in
  `docs/release/perplexity-marketplace-2.111.0.md`. Fable did not run tests itself.
- Clean full repository suite at source `0896253`: 4,429 passed, 7 existing skips,
  21 subtests passed (794.11 seconds). Explicit installed Node PATH resolved earlier
  fixture trust failures without changing source, trust controls or tests.
- Committed release gate passed: 780 Dev Flow tests, map/setup freshness, config lint
  and version-bump coverage for all three changed plugins. Seven impact-map contracts
  passed in the earlier run; strict manifests and generated docs also passed.
- A native Codex candidate installation loaded the unchanged portable manifest and all
  eleven MCP tools. Live health/models GETs, the same recovered report and export passed;
  all twenty installed files matched source and all eight saved job hashes were unchanged.
  No query or credential refresh occurred. Published installation and hosted CI remain
  separate gates before retirement of the retained local development plugin.

Lesson: fixture HOME changes can make a version-manager shim resolve or reject a different
runtime; pin an already-installed executable in the test PATH, then rerun the unchanged suite.

## Perplexity marketplace release and installed proof — 2026-10-17

- PR #57 merged to main as `6b276baf77acf2afdee3e7807aa1aba73381f06a`; automated
  tag `v2.111.0` points to it. Native Fable5.1 review preceded publication. Exact PR-head
  hosted CI passed: 4,431 tests, 8 skips, 21 subtests, then all release contracts; security
  scan passed. Local macOS total remains 4,429/7/21, recorded separately.
- Published Perplexity 0.2.0 and Ops 0.33.0 are installed/enabled in Codex. Core 1.0.9 is
  published but was not previously installed here. Fresh native MCP discovered 11 tools
  with no errors; native skill discovery found enabled general-use decision-premortem.
  Installed Perplexity files and decision skill match merged source.
- Health/models GET, same recovered report, export and jobs checks passed. Report 24,834
  characters/243 citations; summary 3,274/21; export 47,854 characters. All 8 job hashes
  stayed unchanged. No new query, session refresh or data migration/deletion occurred.
- Retired the old local plugin and temporary/local marketplace registrations only after
  published proof. Private JSON retains the prior state and Keychain service. Current
  chat tools can remain cached until reload; this is fresh native-host verification.
- Full evidence and remaining provider/decision-evaluation limits:
  `docs/release/perplexity-marketplace-2.111.0.md`. Public docs and private vault context
  distinguish source, hosted validation and installed proof.

Lesson: verify the published marketplace identity and installed source bytes, not just a
locally pinned candidate; retrieve durable results without resubmitting user queries.


## Laya scheduled findings remediation — 2026-10-18

- The operator's v3/30-floor behavior is the released design, not an accidental floor regression.
  Public pilot docs now distinguish current replay/promotion from frozen v2/200-label evidence.
- Development callers can select `--shadow-only`: candidate search stays on tuning data, does
  not evaluate the promotion set or enter the registry gate, and uses a distinct attempt identity.
- Expected no-tools Code Mode notices are retained as informational call metadata; unexpected
  warnings propagate to the terminal run summary. Tool and credential boundaries remain enforced.
- Scoreboards preserve cumulative totals and show live observations since a validated keep-warm
  epoch separately. Small samples and temporal association do not establish causal recovery.
- Focused fixtures cover enough promotion cases to reach a gate while proving shadow-only never
  enters it; they also cover notice preservation, unexpected warnings and epoch boundaries.
- Validation: 2,317 affected tests passed, 5 existing skips, 3 subtests passed; the focused
  warning/research/scoreboard suites also passed (254 tests, 1 existing skip). Release contracts also passed: 779 Dev Flow tests, 7 impact contracts, map/setup freshness
  and strict plugin configuration lint; committed bump coverage is checked separately. Cold self-review found no protected-file
  changes or source blockers; installed activation and natural recovery remain separate.
- No natural performance recovery is claimed; residual timeouts require continued observation
  and request-correlated evidence. No hook timeout/model/registry mode changed in this patch.

Lesson: verify the released design before fixing a stale operator instruction; a shadow-only
policy needs an executable boundary in every scheduled research caller.

## Laya evidence implementation — October 25, 2026

- Reproduced a test-evidence defect with the exact isolated pytest harness: all
  59 selected tests passed, but the harness returned unavailable because pytest
  had not populated `session.testscollected` at collection completion. It now
  counts `session.items`; real subprocess fixtures distinguish a passing baseline,
  assertion failure, runtime error, skipped, empty and collection-error runs while
  excluding an unrelated test file. The focused evidence suites pass 62 tests.
- Candidate Dev Flow 2.30.3 contains this repair; native package installation and
  trust remain separate. No host cache, authority, model or timing policy changed.
- The forward-capture audit distinguishes immutable old-source holds from current
  eligible roots. An older operator runtime cannot establish current-source export
  readiness; a dependency-complete candidate must match the installed collection
  digest and retain all prior runtime/cohort evidence before any pin transition.
- Public source, isolated evidence, configured runtime, fresh native activation and
  natural performance each need their own proof. No label or historical capture
  reconstruction, holdout evaluation, mode change or manual daily-loop run is part
  of this repair.

Lesson: a successful pytest transcript is insufficient when a wrapper's result
classification is wrong; exercise the real wrapper and its non-success branches.
The full local run passed 4,613 tests with two nested-Python/PyYAML environment
failures; both passed after putting the verified interpreter's bin directory on
PATH. An explicit parent interpreter alone does not select nested `python3` calls.

## Skill-fit aggregate queue coverage — 2026-11-03

Repeated report findings have stable skill/subtype identity; generic prose containment
across different identities would suppress useful new signals. The shared filter now
scopes only aggregate-to-aggregate comparison to that identity, retaining all ordinary
queue/document references, thresholds and thin checks. Regression coverage includes
different skills, different subtypes, rejected same-key rows and document suppression.
No router, evaluator, raw decision data, existing queue decisions or schedule changed.

## Automatic per-host plugin maintenance — 2026-11-04T03:10:13.141412+00:00

- User explicitly replaced the manual all-hosts-closed Terminal handoff and clarified that quitting each app separately is sufficient. Source changes are isolated on codex/session-aware-plugin-updates.
- Added standard-library plugin_updates.py: exact reviewed-release queues, one LaunchAgent per host, native-owner census/quiet period, native CLI updates, durable before/after/doctor receipts and local completion/hold notifications. Stable global maintenance hooks catch a newly starting session crossing an update; no cache copying, session termination, guard disabling or trust-hash mutation.
- Existing guard now fingerprints only its installed host cache. Both-host source-only fallback remains conservative. Live macOS census verified native owners and excludes codex mcp-server; signed system UID -2 is a tested parser case.
- Regression verification: focused guard/updater tests passing; full Dev Flow/repository release checks and native Fable5.1 code review still running. No installed cache has been changed.
- Deployment order: current Claude2.30.1 has no combined guard; current Codex2.31.1 does. Queue new Codex first, then Claude after that receipt completes, allowing different app-close times. Global hook trust/activation must be read back before any queue is armed.
- Known boundary: process startup and cache replacement cannot be atomically locked across native binaries; stable global hooks detect the crossing and require that newly started session to reopen. Installer/runtime activation and eventual closed-host installation are separate evidence.

### Update helper qualification — 2026-11-04T03:35:30.497946+00:00

- Independent native Fable5.1 review completed, attested, exit0. Fixed its concrete interpreter-fallback, exception handling, stale-dependency and partial-requeue findings; added explicit guarded --reconcile repair, isolated Python invocations and native bootstrap retry. Extra local review fixed timeout child-group cleanup and malformed envelopes. The final updater-focused set has38 passing tests, plus39 existing/new guard tests.
- Source Dev Flow release checks passed887 tests at the earlier checkpoint, manifest validation, healthy doctor, skill-map/setup-artifact freshness and config validation. Full local suite was interrupted after7 failures/4075 passes/6 skips/21 subtests: each failure was a mise Node shim under an isolated HOME, not an updater assertion. All7 pass with the configured real Node executable on PATH; no tests or trust checks were disabled. Full clean CI is required before merge.
- Helper and both LaunchAgents are installed outside caches, no queues yet. Codex's native hook review UI approved exactly the3 maintenance hooks; native hooks/list confirms enabled/trusted with no errors. Fresh Claude native run executed only pwd, returned READY, terminal success/exit0/no timeout; debug evidence shows all3 global maintenance hooks exited0. Native approval-only daemon was stopped through its own CLI after the agent UI showed zero working/ready/attention-needed sessions. No native CLI package upgrade was requested.
- Actual installed plugin update remains pending source merge and per-host queue activation. User only needs to quit each app independently; no manual command handoff.

## Automatic updater CI repair — 2026-11-04 UTC
First PR75 CI ran 4,707 passing tests/27 subtests with eight skips and one failure: generated root README/docs version tables still said Dev Flow2.31.1. Regenerated both through render_skill_map_docs.py; all three render-contract tests pass. No updater code or tests changed. Full exact-head CI remains required before merge and queue activation. Final cold review also corrected the obsolete all-host Terminal instruction in docs/session-guardrails.md.

## Concurrent release approval binding — 2026-11-04 UTC
The exact-head candidate3389850 passed full hosted CI after generated-doc repair. A real concurrent Outreach release revealed that whole-catalog HEAD equality could unnecessarily hold unchanged queued targets before later app closure. Queue now freezes approved Git package trees/full catalog entries from the reviewed commit in the coordinator checkout. Worker compares refreshed target identities and refuses dirty target/catalog paths; approval/resolved commits remain separate. Native catalog writes remain outside host ownership and through native CLI only. Focused updater/guard81passed; a bounded independent delta review and new full CI are pending.

Independent native Fable5.1 delta review completed (76.909s, attested). Fixed pre-refresh legacy/malformed approval validation, explicit ignored/untracked status detection and replacement-object exclusion; queue requires directory tree objects. Added real Git tests for ignored/untracked files despite status.showUntrackedFiles=no, replacement refs and blob/source mismatches. Original pending-release checks remain required.

Final cold review tightened the frozen tree hash to a JSON string, rejecting a 40-digit numeric lookalike before any native command. Combined updater/guard regressions87passed. No other behavior changed.

## Safe plugin publication — 2026-11-09 UTC

Implemented isolated native Codex staging from exact Git objects and additive version publication.
Old paths/inodes remain intact. Correlated turn ends, fresh quiet periods, process-start identities
and an admission lock gate idle publication; bootstrap/unknown owners and missing turn IDs hold
until host closure. Claude retains native closed-host registration because a helper-only lock is
not a native registry transaction. Do not replace a whole shared registry after a read-only CAS.
An isolated native CLI fixture selected 1.1.0 while retaining 1.0.0; this is not live activation.
No installed cache, approval, native CLI version or schedule was changed by source qualification.
Independent review caught revision/quiet-period races; regressions bind the same resolved commit
and preserve a new activity sequence through staging. No automatic cache garbage collection.

Verification: 104 focused updater/guard/cache tests pass, independently repeated. Broader Dev Flow
suite: 919 passed and one sandbox-denied process-inspection failure; the affected test passed
with native host access. Independent source review PASS_WITH_WARNINGS: native idle-event
coverage and live activation are not claimed. Exact Git staged fixture/native discovery passes.

## Laya scheduled reporting and prospective filter study — 2026-11-27

The frozen inventory works at 10,000 and refuses the next receipt. A separately versioned
operational reader preserves original collection code and enumerates a verified manifest.
Read-only qualification restored current/historical reports and exports on the same 10,826
receipts. Model-review availability is a separate stage. The four-policy skill-filter study
fixes its sample window and tradeoff before opening fresh data. A strict probability cutoff
can remove useful suggestions along with noise; retain the incumbent hit denominator.
See the typed-decision evaluation README for the protocol and operating limits.
