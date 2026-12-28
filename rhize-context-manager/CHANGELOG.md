# Changelog — rhize-context-manager

- Add an opt-in Codex companion to the Claude advice trial. Fresh interactive sessions share the offer rules and end time. Host-specific completed turns and independent reviews stay separate from shadow scoring.

- Add read-only `scripts/refinement_backlog.py report`: ranks pending refinement-queue entries (evidence count, latest-evidence recency, id), derives `stale` at read time without storing it, and lists advisory supersession and target-loss candidates; `/skill-refine review` now starts from its top ten. Never writes the queue; free-text fields are never printed.
- Raise the bounded streaming transcript admission ceiling to 512 MiB: long native sessions previously lost verifiable request context above 256 MiB. Larger/nonregular sources still fail closed; exact prompt/session/time/redaction checks, label policy, collection source identity and shadow-only authority remain unchanged.

## 0.30.0 — 2026-09-06

- Add silent native Claude/Codex opportunity, tool and stop measurement hooks with explicit workspace scope, duplicate suppression, private receipts and bounded paired answer workers.
- Enforce both Arm A and Arm B for every measurement assignment, including legacy shadow=false. Failed, interrupted, unavailable and model-mismatched pairs remain incomplete.
- Add a ten-case personal-work gauntlet, subscription-authenticated isolated answer drivers, actual usage normalization and separate host/model/corpus aggregates. No API fallback or production action replay.
- Keep catalog selection observational and experimental: initial real answer cohorts exposed two source misses despite lower model input usage. Correctness gates remain unmet; no default injection or procedural adoption.
- Correct outdated Codex hook documentation; native trust, configured scope and observed health remain distinct activation states.

## 0.29.0 — 2026-09-06

- Add opt-in source-bound topic catalogs and selected expansion to the existing private memory-context store, with revision/digest/authority checks and combined presentation budgets.
- Add adversarial contracts, an executable pinned Arm A/B component comparison, and a staged live evaluation plan. Synthetic results show short-source overhead as well as long-source savings; automatic host use and procedural runtime integration remain gated.

## 0.28.0 — 2026-09-05

- Bridge human-triaged targeted failures through Skill Forge capture and project activation.
- Keep queue entries pending until the actual host loads the new skill and the failure scenario is verified; document backup and rollback.

Entries before 2026-09-03 live in [docs/release/CHANGELOG-history.md](../docs/release/CHANGELOG-history.md).

## [Unreleased]

### Added

- Seal caller-submitted scheduled requests separately from native prompts. Preserve the current turn's context when a historical link is incomplete, defer scoring and reject conflicting retries.

- _2026-12-28_ version bump — 0.58.1 → 0.58.2 (patch); marketplace 2.149.2 → 2.149.3.
- _2026-12-27_ version bump — 0.58.0 → 0.58.1 (patch); marketplace 2.149.1 → 2.149.2.
- Remove three Claude-only skill-study hooks from the Codex default hook file; Claude loads the same handlers through a separate manifest-declared file. Preserve all shared hook indices, study scripts and data. The generated inventory and config lint retain Claude-only declarations through the manifest.
- _2026-12-22_ version bump — 0.57.1 → 0.58.0 (minor); marketplace 2.148.4 → 2.149.0.
- Name the reason when the Context Doctor's Sentry monitor cannot read its Keychain item: `security` exit 44 now reports `monitor_credential_missing` (no item has that name: renamed or deleted, so fix the name in the monitor config), 36 `monitor_credential_interaction_not_allowed`, 51 or 128 `monitor_credential_denied`, and a `security` timeout `monitor_credential_timeout`. Any other failure keeps `monitor_credential_unavailable`, and a transport timeout keeps `monitor_delivery_failed`. The failed result and the console line carry the configured service name (never a value). `context-doctor.md` no longer says every lookup failure means only unavailable access.
- Add `keychain_rename` and `keychain_delete` procedures to the credential workflow catalog, selected for rename, repoint and delete prompts or commands, decided per clause (split at commas, semicolons, question and exclamation marks, newlines, a full stop or colon before white space, and "then", "and then", "before", "after"): the verb needs a credential object in its own clause (an item named `claude-code:NAME` or an "item in the Keychain" counts as one, and a preposition between verb and object disqualifies it), "renamed" as an adjective never selects rename, and a negator before the verb or command ("do not", "never", "don't") cancels the whole clause; a text that names only a `claude-code:NAME` item is a credential step when the clause that renames or deletes names that item. "not to" and "avoid" also negate, a conjunction ("and", "or") ends the verb's reach, and a credential word that only describes the next noun ("the credentials block") is not an object. Both say to list every reader first, repoint and verify each through its own lookup, and delete the old item only through a guarded delete command when one is installed, never a raw `security delete-generic-password`. The four existing procedures and the `credential-cli-v1` policy id are unchanged; the instrument hash is computed from the catalog, so an operator activation bound to the earlier catalog reads as shadow until it is set again.
- _2026-12-22_ version bump — 0.57.0 → 0.57.1 (patch); marketplace 2.147.0 → 2.147.1.
- _2026-12-19_ version bump — 0.56.0 → 0.57.0 (minor); marketplace 2.146.0 → 2.147.0.
- Weekly context doctor: add an independent signed heartbeat to the n8n monitoring intake beside the Sentry check-in (`"heartbeat": {"mode": "advisory"|"required"}` in the monitor config). The secret is read from Keychain `claude-code:MONITOR_HEARTBEAT_SECRET` only. `scheduledAt` is the Thursday 08:00 America/New_York occurrence, fixed at the start; early runs and expired catch-ups send nothing and stay visible. One retry for 503, network error or timeout; redirects refused; only 202 `recorded`/`duplicate`/`stale` accepted. Results gain per-sink entries and fixed reason codes; Sentry-only configs keep their behavior.
- _2026-12-17_ version bump — 0.55.0 → 0.56.0 (minor); marketplace 2.144.0 → 2.145.0.
- Compare the same optional skill choices with and without relationship hints on reviewed Claude and Codex tasks. Correct learned next-step order and distinguish optional capabilities from companion skills.
- _2026-12-15_ version bump — 0.54.0 → 0.55.0 (minor); marketplace 2.142.1 → 2.143.0.
- _2026-12-15_ version bump — 0.53.2 → 0.54.0 (minor); marketplace 2.141.2 → 2.142.0.
- _2026-12-07_ version bump — 0.53.1 → 0.53.2 (patch); marketplace 2.134.4 → 2.134.5.
- Document every user-data folder in a "Where your data lives" section (README + GUIDE: path, override variable, contents, creating command, safe to delete) and declare the missing folders in `setup/manifest.json` artifacts. No runtime behavior changes.
- _2026-12-04_ version bump — 0.53.0 → 0.53.1 (patch); marketplace 2.133.6 → 2.133.7.
- Removed private names and identifiers from docs.
- _2026-11-30_ version bump — 0.52.0 → 0.53.0 (minor); marketplace 2.131.0 → 2.132.0.
- _2026-11-27_ version bump — 0.51.1 → 0.52.0 (minor); marketplace 2.130.1 → 2.131.0.

### Fixed

- Bound read-only label selection by the remaining run deadline and preserve a source-bound manifest even when selection times out. Distinguish malformed/failed subscription probes from missing logins, and share the remaining budget across native probes.

### Added

- _2026-11-17_ version bump — 0.51.0 → 0.51.1 (patch); marketplace 2.125.2 → 2.125.3.

- _2026-11-15_ version bump — 0.50.5 → 0.51.0 (minor); marketplace 2.121.5 → 2.122.0.
- _2026-11-12_ version bump — 0.50.4 → 0.50.5 (patch); marketplace 2.121.4 → 2.121.5.
- _2026-11-08_ version bump — 0.50.3 → 0.50.4 (patch); marketplace 2.117.2 → 2.117.3.
- _2026-11-03_ version bump — 0.50.2 → 0.50.3 (patch); marketplace 2.116.0 → 2.116.1.

### Fixed

- Add bounded opt-in background admission metadata to the shared local transport; default native admission, request deadlines and fail-closed transport rules stay unchanged. Development search opts in without retrying rejected calls.

### Added

- _2026-10-30_ version bump — 0.50.1 → 0.50.2 (patch); marketplace 2.114.1 → 2.114.2.
- _2026-10-27_ version bump — 0.50.0 → 0.50.1 (patch); marketplace 2.114.0 → 2.114.1.
- Add `preview --requirements` for advisory exact-source coverage, retaining scope, pack identity and incumbent ranking. Extend the existing paired gauntlet with separated private criteria, bound blind reviews and an offline full-source control; do not infer quality from source coverage or static grades.

- _2026-10-27_ version bump — 0.49.1 → 0.50.0 (minor); marketplace 2.113.3 → 2.114.0.
- Retry transient nonblocking stdin/stdout/stderr backpressure within the existing subprocess deadline, preserving partial writes, output caps and no-tools guards.
- _2026-10-23_ version bump — 0.49.0 → 0.49.1 (patch); marketplace 2.112.2 → 2.112.3.
- _2026-10-22_ version bump — 0.48.1 → 0.49.0 (minor); marketplace 2.111.3 → 2.112.0.
- _2026-10-22_ Expose compression heuristic/semantic limits and exact structured constraint checks; validate workflow receipts before aggregating latest stage and terminal-reason counts; add source/constraint/failure-preserving worker-packet fixtures. Preserve retention and decision authority.
- _2026-10-22_ Version critical-decision accounting and preserve historical metric semantics; add deadline-aware development replay, grouped menu-order panels, class/reliability and tuning-baseline diagnostics, and task-cluster uncertainty with optional digest-bound cost/exposure evidence. Preserve live authority, deadlines, holdout guards and duplicate-control budgets.
- _2026-10-18_ Add development-only workflow research (`--shadow-only`) that cannot evaluate promotion or mutate modes; preserve expected no-tools Code Mode notices separately and propagate unexpected warnings; report post-keep-warm live metrics without replacing cumulative evidence. Correct current v3 versus frozen v2 pilot documentation.
- _2026-10-18_ version bump — 0.48.0 → 0.48.1 (patch); marketplace 2.111.0 → 2.111.1.
- _2026-10-16_ Laya advise everywhere ([plan](../docs/superpowers/specs/2026-10-16-laya-advise-everywhere-plan.md)). Adds the `advise` mode and the baseline gate: a decision earns `advise` when a paired exact one-sided Clopper-Pearson test of Laya against the frozen majority-class baseline passes on a reserved promotion cohort of at least 30 cases from distinct sessions, with alpha spending across attempts (0.10 halved per attempt), at least 90% answer coverage, and per-class recall. The 200-label floor is retired for workflow fit, which moves to the v3 choice envelope and the same gate. Critical decisions may reach `advise` (never `cosign`) with at least 10 `critical_if_wrong` cases and zero critical misses; one accepted miss demotes in the same locked job. The registry now holds nine decisions (`skill-fit`, `workflow-fit`, `procedure-pick`, `devflow-next-action`, `browser-qa-selection`, `model-routing`, `gsd-directive`, `check-relaxation`, `credential-procedure`) with per-mode gates and policies. Surfaces: `skill-router.js` appends an `advise` line next to the unchanged cosign branch; `workflow_selection.py` adds `layaAdvice` to `context`, plus `recommend-procedure` and `decide --procedure`; the shared stdlib `typed_advice.py` (byte-identical in four plugins) carries the transport, redaction, write-once choice records and outcomes. Learning loop: `choice_labels.py run` labels choice records with the existing two-annotator plus reviewer backend, `decision_cycle.py` dispatches on `gateKind` and runs the advise pass, and the scoreboard gains advise rows. The `credential-procedure` decision (renamed from the credential policy merged from PR 55) stays manual-only and never reaches `advise`. Everything ships in `shadow`; no decision is in `advise` until the gate earns it.
- _2026-10-16_ version bump — 0.47.3 → 0.48.0 (minor); marketplace 2.104.6 → 2.105.0.
- Review the three optional doctor omissions through November15 without changing required checks; add default-config and recovered-capture contracts. Historical quota errors remain preserved; credential renewal and the captured Sentry run are verified separately.
- _2026-10-15_ version bump — 0.47.2 → 0.47.3 (patch); marketplace 2.104.2 → 2.104.3.
- _2026-10-14_ Use direct native HTTP for loopback skill-fit requests so global-fetch initialization cannot consume the hook deadline; preserve probe-before-prompt, redirect/byte/proxy/abort checks and enforce the deadline after decoding. Remove the redundant TCP probe; routing policy, instrument and registry state are unchanged.
- _2026-10-14_ version bump — 0.47.1 → 0.47.2 (patch); marketplace 2.104.1 → 2.104.2.
- _2026-10-14_ Preserve bounded, redacted native model-call failure receipts; workflow and skill-fit summaries report error-tag counts, skill-fit archives only failure receipts before transient cleanup, and auth write-back warnings reach its caller. Label eligibility, reviewer identity, imports and live routing modes remain unchanged.
- _2026-10-14_ version bump — 0.47.0 → 0.47.1 (patch); marketplace 2.104.0 → 2.104.1.
- _2026-10-11_ version bump — 0.46.0 → 0.47.0 (minor); marketplace 2.103.0 → 2.104.0.
- _2026-10-11_ Laya keep-warm, learning feeds and Claude/Codex skill-fit parity (plan: docs/superpowers/specs/2026-10-11-laya-parity-keepwarm-plan.md; Fable + Codex reviewed). **Parity:** `hooks/hooks.json` now auto-wires the skill router as a packaged UserPromptSubmit entry (appended at index 3, so the existing Codex trust keys are unchanged). It is opt-in: it runs only when `~/.local/share/rhize/skill-router/config.json` is `{"schemaVersion":1,"enabled":true}`, so it is off by default and fails silently. In Claude it defers to a manual `settings.json` registration until that entry is removed. Records carry the detected host (a `RHIZE_HOST` override, then `transcript_path`, then `thread_id` or `CLAUDE_CODE_ENTRYPOINT`). For Codex, the router runs only on `thread_source: user` threads, which keeps guardian reviews, subagents and automations out of the evidence. Codex stays in shadow (`COSIGN_HOSTS = ['claude']`). The gate pool and the demotion windows are scoped to `GATE_HOSTS = ('claude',)` while Codex shadow evidence accumulates. Codex outcomes are joined from read-shaped SKILL.md reads under plugin roots (`via: skill_file_read`, a separate evidence type), and the scoreboard reports every metric per host. **Keep-warm:** new `laya_keepwarm.py`, a separate agent that sends one fixed synthetic choice request every 90 s, only while the hosts are active and not already warm. A 5-minute idle had pushed Laya's first answer to about 1.3 s, past the 800 ms hook budget. **Learning feed:** new `harvest_signals.py emit`, a deterministic, private, queue-only producer of `skill-fit-decisions` review candidates for `/learn-harvest`. It covers not-shortlisted, suggested-but-ignored, cosign-suppressed-then-invoked and laya-timeouts. **Weekly loop:** new `evals/skill-map-routing/real_traffic.py`, a prospective real-traffic evaluator. A candidate is frozen, then confirmed only on cases recorded later. Keeping it requires a passing harness, at least 10 discordant cases, a one-sided sign test at p ≤ 0.05, no rise in fire rate, and at most 20% unscorable cases. The ledger is append-only, and the prompt for the weekly automation is in `docs/typed-decisions/weekly-improvement.md`. Instrument and policy hashes are unchanged, so a live cosign binding survives the update.
- _2026-10-11_ version bump — 0.45.2 → 0.46.0 (minor); marketplace 2.102.2 → 2.103.0.
- _2026-10-11_ Laya earned-authority decision layer for skill fit (plan: docs/superpowers/specs/2026-10-11-laya-earned-authority-plan.md; Fable + Codex reviewed). skill-router.js is async and settle-once: it asks the loopback Laya server (`laya-choice-v1`: native `choice` question over an unfloored lexical shortlist plus `none`, bounded prompt head never persisted, redirects refused, `/health` identity probe, one 800 ms deadline) and, only in registry mode `cosign` and the 90% treatment arm, suppresses a router suggestion Laya does not co-sign; every failure emits the previous output byte for byte. New `catalog/decision-registry.json` (skill-fit advisory, default `shadow`; critical tiers shadow-only by schema), `scripts/typed_decisions/` (contract validators, records store, backfill, transcript-joined outcomes, AI skill-fit labeler, locked/audited registry mutation, frozen single-use Clopper–Pearson cohort gate with alpha spending, decision cycle, scoreboard), seven JSON Schemas, route-core `lexicalShortlist()`, and a pytest wrapper that runs every Node suite in CI. Retires the `RHIZE_LAYA_SKILL_SHADOW` flag and its Python-spawn shadow path. The router now skips ECC's homunculus background-observer sessions (83% of replayed router fires were that machine traffic), mirroring the workflow selector's exclusion. Exploratory evidence: workflow pilot instrument agreed 2.7% (fixed to 64% with `choice`, still below the always-general baseline, so workflow fit stays with Arm A); harness co-sign precision 0.86 vs router 0.67.
- _2026-10-10_ version bump — 0.45.1 → 0.45.2 (patch); marketplace 2.102.1 → 2.102.2.
- _2026-10-10_ route-core: corrected the qualification-floor compatibility comment (Codex round 2); routing behavior unchanged.
- _2026-10-10_ version bump — 0.45.0 → 0.45.1 (patch); marketplace 2.102.0 → 2.102.1.
- _2026-10-10_ version bump — 0.44.1 → 0.45.0 (minor); marketplace 2.101.1 → 2.102.0.
- _2026-10-10_ Router: plural folding (shared JS/Python normalizer with a parity fixture), one shared matcher for routeFromIndex/route()/shadow shortlist, a guarded partial-name signal, and stack-only matches no longer qualify. context-optimization and learning-curation declare router phrases; graph-memory regains `security`. Measured in evals/skill-map-routing (eval hits 9 → 13, wrong 7 → 5, long-prompt misfires 4 → 3, 0 third-party inference losses).
- _2026-10-10_ Router (Codex review via rhize-bridge): partial names and inferred tags never count as task evidence for the stack floor; the map-scan fallback emits router-phrase signals; shadow task hints skip partial labels.
- _2026-10-10_ Router matching: plural folding (`-ies` → `-y`, trailing non-`ss` `-s`) on prompt tokens and signal labels, mirrored in third-party tag inference; a half-weight `name-partial` signal for a 3+-word skill name missing one word, suppressed whenever any skill's full name matched; `routeFromIndex()`, `route()` and the shadow shortlist now share one matcher. Moves `agent-brief-router`'s candidate series.
- _2026-10-10_ version bump — 0.44.0 → 0.44.1 (patch); marketplace 2.101.0 → 2.101.1.
- _2026-10-10_ build_local_skill_map.py links catalog `external:` nodes that declare `thirdPartyPlugin` to the installed third-party plugin that ships them (`contains`), so ECC agents, superpowers skills and similar references no longer float as islands in the resolved map and viewer.
- _2026-10-10_ version bump — 0.43.3 → 0.44.0 (minor); marketplace 2.100.4 → 2.101.0.
- _2026-10-10_ remediation-suggester names the condition ("Tests failed", "Merge conflict", "Type check failed") and the remediator kind from index labels; skill tags follow the consolidated vocabulary; memory-context supersedes graphiti-memory and context-engineering extends dev-flow-foundations in the skill map.
- _2026-10-10_ version bump — 0.43.2 → 0.43.3 (patch); marketplace 2.100.3 → 2.100.4.
- _2026-10-06_ Fix Codex multipart browser-comment context recovery: preserve native text concatenation around image captions so prompt hashes validate. Claude newline separation and exact session/time/redaction/snapshot seals remain unchanged; image bytes stay outside label packets and collection source identity is unchanged.
- _2026-10-06_ version bump — 0.43.1 → 0.43.2 (patch); marketplace 2.100.1 → 2.100.2.
- _2026-10-02_ version bump — 0.43.0 → 0.43.1 (patch); marketplace 2.100.0 → 2.100.1.
- _2026-10-02_ version bump — 0.42.1 → 0.43.0 (minor); marketplace 2.99.0 → 2.100.0.
- Fix the published-main adversarial regex timing failure: suffix guards avoid whitespace restarts and overlong-name backtracking while preserving credential match spans and existing timing limits.
- _2026-10-02_ version bump — 0.42.0 → 0.42.1 (patch); marketplace 2.98.2 → 2.98.3.
- _2026-09-30_ version bump — 0.41.0 → 0.42.0 (minor); marketplace 2.97.0 → 2.98.0.
- _2026-09-29_ version bump — 0.40.1 → 0.41.0 (minor); marketplace 2.95.0 → 2.96.0.
- _2026-09-29_ The cross-origin collision report now also reads skills synced from the user's claude.ai account (`~/.claude/skills/synced/<org>_<user>/*/SKILL.md`, shown by hosts as `anthropic-skills:<name>`). They are used for collision detection only and never reach the resolved map, router indexes or the third-party inventory; resolved outputs are byte-identical with or without them. A `syncedSkills` summary and source note are added. `--synced-skills-root` overrides the folder, and `none` disables the scan. On this host the report went from 0 to 5 collisions (`context-compression`, `context-optimization`, `api-design`, `deep-research`, `rhize-content-engine`).
- Add label supersession to `pilot_labels.py`: with an explicit `--supersede` opt-in, a family-derived AI label may be replaced by an explicitly judged one and any AI label by a human label. The replaced record moves to `pilot/v2/taxonomy-labels-superseded/` with its reason and is never deleted; human labels and directly judged AI labels stay immutable, and the default import behavior is unchanged. `report` counts superseded labels.
- Add `pilot_autolabel.py`, the daily AI labeling step: eligible v2 decisions without an explicit-choice label are classified by two independent no-tools annotators (Claude and Codex, subscription CLIs only, environment allowlist, login checked before any call, no API-key fallback) from redacted, hash-matched local transcript context, agreed cases are settled by a Claude reviewer whose identity comes from Claude's own usage report, and the compiled `rhize-ai-taxonomy-annotations-v1` batch is imported with supersession. Annotator packets never carry Arm A/B choices, consultations, Laya scores, existing labels or the routing request. Includes a hard wall deadline, an attempt ledger that skips unchanged settled packets, a run lock, private run directories, and `--no-import`/`--prepare-only` inspection modes.
- Add the public `docs/workflow-taxonomy.md` (category, phase, area, stratum, risk-flag and routing-choice definitions); the labeler embeds it and records its digest. Both modules stay outside the collection source digest.
- _2026-09-29_ Review fixes for `pilot_autolabel.py` (Codex and Claude security reviews of the first build):
  - Redaction: the whole message is redacted before any truncation and a partial token at the cut is trimmed; added Supabase, GitHub fine-grained, Slack (`xoxc`/`xoxd`, webhooks), Google, npm, Vercel, Sanity, Resend (with `_`), `Authorization: Basic`, `sshpass -p` and phone patterns, a key-name-anywhere credential-line rule and a generic 32-plus character mixed-case-and-digit fallback; all patterns are length-bounded (the e-mail and URL patterns were quadratic on long dotted runs).
  - Prior context is user-typed turns only (no assistant prose, sub-agent or compact-summary records), injected boilerplate is detected anywhere in a turn, and the pilot-artifact filter is wider.
  - Codex runs with a private per-call `CODEX_HOME` holding only `auth.json`, so `~/.codex/AGENTS.md` is not sent; a refreshed login is written back atomically and never logged. The Codex tool lockdown now also disables `unified_exec`, `unified_exec_tty`, `view_image`, `code_mode_host`, `plugins`, `remote_plugin`, `tool_suggest`, `js_repl` and `multi_agent_v2` (names verified against the installed CLI); the removed `apply_patch_freeform` flag is dropped.
  - Import and ledger: `import_batch` reports a disposition per record; the ledger mirrors it, skipped imports are counted and make the run incomplete, and the ledger is written when the import fails. New `import-run <runDir>` imports a saved run.
  - Robustness: lone surrogates, malformed answer types per case, lock errors other than a contended lock, a taxonomy size cap with batching on the full prompt, deadline-caused failures kept `not_attempted`, a SIGTERM handler and a failure summary for unexpected errors.
  - Integrity: supersession archives are pending until the replacement commits and only committed ones are counted; the reviewer identity must come from CLI metadata, differ from both annotator models, and never sees annotator rationales.
  - Round 2 (re-reviews): redaction matches on a normalized view (NFKC, zero-width, Unicode whitespace, homoglyphs, decoded escapes) and redacts the original span; the credential key rule handles space-separated names, values on following lines, YAML blocks and natural language; more token shapes, hex and base64 runs, `-u user:pw`, `mysql -p`, URL secret parameters and webhook secrets; messages are cut at 200K before redaction (the trailing-token trim was quadratic and is now linear). Prior context is bounded structurally by the session's first pilot artifact and omitted when no boundary can be proven. The Codex login is opened without symlinks, guarded by a lock and a key-subset check, counted when skipped, stale private homes are swept, and a tool attempt in Codex's output kills the process at the first line. Import-pending ledger rows no longer use attempts; superseded-archive reconciliation compares the whole replacement; `import-run` validates records, duplicates and the reviewer identity before importing.
  - Retry accounting: import outcomes are split into transient (I/O, lock contention, deadline cut-offs: never counted) and deterministic skips (validation-shaped reasons, unknown reasons included: two tries, then the packet is no longer selected and is reported as `deterministicSkipExhausted`); the model-failure cap of three is unchanged.
  - Round 3: credential names match when concatenated or camelCase (`PGPASSWORD`, `dbPassword`, `_authToken`), name/value and tag shapes, tables, netrc, natural-language and container values below a key are redacted and every bound fails closed; only the head of a message is kept. A Codex refresh may not remove or empty anything in the login (only `last_refresh` and known `tokens` names may be added, rotated values are accepted) and a skipped write-back is loud; Codex output that is not JSON or has an unterminated tool line fails closed; a FIFO named `auth.json` cannot hang the run. `import-run` also checks status, `runId`, model names and the run manifest; an oversized case fails alone. The unused transient-skip constants are gone.
  - Round 4 (canary blocker): Codex `error` items (its own warnings, such as the code-mode notice our lockdown triggers) and top-level reconnect `error` events no longer fail a call; they are recorded as `codexWarnings` / `codexTransientErrors`, an error item never supplies the answer, and only `turn.failed` or a missing `turn.completed` fails. Redaction: `pwd=`/`DB_PWD=`, string-aware containers that fail closed and can be opened by the key line, bounded `ENV` scan, YAML block headers with indicators, npm/pnpm `set` variants and `--otp`, `my pass is v`, the arrow, k8s `valueFrom`, path-shaped runs exempt from the entropy-only base64 rule. A Codex refresh may not change `auth_mode`, null out the API-key null, or store non-strings.
  - Round 5: the path check that exempts paths from the base64 rule is a linear scanner instead of a regex that backtracked exponentially (a real kebab-case + ALLCAPS path took about half a second to sanitize, longer names hung the packet build); ALLCAPS words and trailing capitals (`marketA`, `workerV2`, `PanelUI`) now count as path-like while random base64 with `/` still redacts. A Codex turn that completes without a message fails as `codex_answer_missing` and counts toward the failed-call cap; `error` items with keys beyond `id`/`type`/`message` are tool attempts; call records store sanitized, capped output; `pass is`/`pass was` needs a credential context or one ending token (`the first pass is done` is no longer redacted); npm/pnpm/yarn/bun `c set`, `--location`, `-L` and `--global=true` forms are covered. A test now runs every module-level regex over adversarial 5K strings against a time limit.
  - Round 6: `pass is` also redacts glued names (`dbPass`, `db_pass`), more context words and any non-dictionary token; a credential key next to an escaped quote (`{\"password\":\"v\"}` in a curl body or stored JSON) redacts; known token prefixes, JWTs and 64-hex runs glued after `_` (`credentials_AKIA....json`) redact while ordinary snake_case stays clean.
  - Operations: `--no-import`/`--prepare-only` no longer overwrite `latest-summary.json` (they write `latest-inspection.json`); binaries must be absolute and mise shims are refused; the unused `RHIZE_AUTOLABEL_CHILD` marker is gone; run directories are pruned to `--retain-runs`; `schema.json` is private.
- _2026-09-29_ version bump — 0.40.0 → 0.40.1 (patch); marketplace 2.93.1 → 2.93.2.
- _2026-09-29_ Test-only: `test_context_doctor.py` gives probe workers a realistic 5 s deadline. `test_timeout_is_not_run` keeps an explicit 0.2 s deadline. The old 0.2 s default let interpreter startup under load flip the replayed-identity test about one run in three. `context_doctor.py` is unchanged; 15 consecutive runs pass.
- _2026-09-29_ version bump — 0.39.0 → 0.40.0 (minor); marketplace 2.91.4 → 2.92.0.
- _2026-09-29_ `build_local_skill_map.py` reports cross-origin skill-name collisions: bare names, compared case-insensitively, that are shared by skills from more than one origin (a rhize plugin, a third-party plugin, or a local-approved root). Results go to `skill-map.local.json` `nameCollisions` and a `sourceNotes` line, and are printed. They are report-only; no node is renamed or dropped. This follows the MCP Skills extension (SEP-2640) rule that a skill must never silently shadow a same-named skill from another origin.
- _2026-09-28_ version bump — 0.38.0 → 0.39.0 (minor); marketplace 2.89.0 → 2.90.0.
- Add a versioned taxonomy label importer (`pilot_labels.py`) for the workflow pilot: family, phase, areas, risk stratum and routing choice, with `human_adjudicated` or `ai_model_reviewed` basis, batch import of reviewed AI annotations and a private, revocable label policy (human only by default). It sits outside the collection source digest, so live observations stay importable.
- Research now uses taxonomy labels under the label policy, scores only explicitly judged routing choices, keeps the 200-label floor, adds per-route, per-family and risk-level coverage gates, and reports label bases on every output; model-reviewed results are marked exploratory. Legacy human labels are unchanged and never merged with taxonomy labels.
- _2026-09-28_ version bump — 0.37.0 → 0.38.0 (minor); marketplace 2.88.0 → 2.89.0.
- Add opt-in workflow decision measurement with detached local scoring, missing-capture coverage, human review labels, evidence-bound task outcomes and silent exact-turn Stop observations.
- Add bounded recurring research coordination; insufficient labels hold the cycle, failed attempts remain visible, and holdout/promotion remain separate.
- _2026-09-27_ version bump — 0.36.0 → 0.37.0 (minor); marketplace 2.85.0 → 2.86.0.
- _2026-09-25_ version bump — 0.35.0 → 0.36.0 (minor); marketplace 2.81.2 → 2.85.0 across four decision-layer plugins.
- Add opt-in local Laya shadow scoring for bounded skill and workflow candidates, governed graph query metadata, and source-bound context retention. Keep protected anchors, ACLs, deterministic selectors, and decisions authoritative.

- _2026-09-25_ version bump — 0.35.0 → 0.36.0 (minor); marketplace 2.81.2 → 2.82.0.
- _2026-09-24_ version bump — 0.33.1 → 0.35.0 (minor; 0.34.0 reserved for an unreleased held-out study); marketplace 2.80.0 → 2.81.0.
- Add opt-in local Laya shadow relevance scoring after native Context Pack source verification. Rank at most eight metadata-only candidates, retain every deterministic pack entry, and record checkpoint identity, Arm A inclusion, latency and usage in a private receipt.
- Fix workflow host attribution for nested native CLIs: inherited Codex session IDs alone no longer select Codex, conflicting native host signals remain unknown, and checkpoint text names the opportunity ID explicitly.
- _2026-09-19_ version bump — 0.33.0 → 0.33.1 (patch); marketplace 2.76.2 → 2.76.3.
- _2026-09-19_ Add opt-in workflow opportunity/decision capture, run-bound completion evidence, supported metadata-only procedural recall, and declared/approved local skill roots. Pending, unavailable and skipped opportunities remain separate; native activation is opt-in.
- _2026-09-19_ version bump — 0.32.3 → 0.33.0 (minor); marketplace 2.74.0 → 2.75.0.
- _2026-09-19_ version bump — 0.32.2 → 0.32.3 (patch); marketplace 2.73.2 → 2.73.3.
- Correct passive measurement failure handling: nonblocking warnings, bounded private diagnostics, independently observed answer workers and standalone health status replace silent failure suppression. Preserve real A/B capture, model attribution, authorization and budgets; add failure, privacy, lock, killed-worker and capture-recovery regressions.

- _2026-09-19_ version bump — 0.32.1 → 0.32.2 (patch); marketplace 2.73.1 → 2.73.2.
- _2026-09-19_ version bump — 0.32.0 → 0.32.1 (patch); marketplace 2.73.0 → 2.73.1.
- Memory benchmark evidence: session-scoped Claude model provenance, conservative answer eligibility, auth deferral without budget consumption, versioned curated grading and private blind review packets. The controlled pilot runner records pinned repeated A/B trials and empty-evidence controls; shared reporting includes both hosts and actual native arm arrays. These collection changes do not establish a general benefit claim.
- _2026-09-19_ version bump — 0.31.0 → 0.32.0 (minor); marketplace 2.72.2 → 2.73.0.
- Deterministic context doctor with bounded read-only probes, OK/PROBLEM/NOT_RUN outcomes,
  current-run provenance, calculated coverage/deltas, immutable private evidence and rendering.
- Optional Sentry check-in transport for independent missed-run monitoring, plus deliberate
  auth, launch, timeout, replay, malformed-output and killed-parent regression checks.
- Explicit optional coverage owners/deadlines and procedural-memory admission boundaries.

- _2026-09-11_ version bump — 0.30.0 → 0.31.0 (minor); marketplace 2.70.1 → 2.71.0.
- _2026-09-06_ version bump — 0.29.0 → 0.30.0 (minor); marketplace 2.68.0 → 2.69.0.
- _2026-09-06_ version bump — 0.28.0 → 0.29.0 (minor); marketplace 2.67.0 → 2.68.0.
- _2026-09-05_ version bump — 0.27.1 → 0.28.0 (minor); marketplace 2.66.0 → 2.67.0.
- _2026-09-05_ version bump — 0.27.0 → 0.27.1 (patch); marketplace 2.65.0 → 2.65.1.
- _2026-09-04_ version bump — 0.26.0 → 0.27.0 (minor); marketplace 2.63.0 → 2.64.0.
- _2026-09-04_ version bump — 0.25.3 → 0.26.0 (minor); marketplace 2.62.0 → 2.63.0.
- **Inferred router signals for third-party skills** (WP-I,
  `.claude/plans/skill-governance-optimization.md`). `build_local_skill_map.py`
  now infers up to 3 topic/stack tags per installed third-party skill from its
  name+description against `catalog/tags.json`'s vocabulary, and writes them
  into the resolved indexes' `router.signals[skillId]` as half-weight
  `{kind: "tag-inferred", weight: 0.5}` entries (resolved indexes'
  `schemaVersion` bumped to `1.2.0`; the static artifact and schema are
  untouched); every third-party skill also gets an unconditional `name`
  signal, so index membership never depends on inference hitting.
  `route-core.js`'s `routeFromIndex()` now requires at least one full-weight
  (`weight >= 1`) matched signal, so an inferred-only match never qualifies;
  the half weight itself (max `1 + 3 × 0.5 = 2.5` vs. a declared `1 + 2 = 3`)
  is what keeps an inferred-backed match from outranking a declared one. `skill-router.js`, `agent-brief-router.js`,
  `session-disclosure.js`, and `remediation-suggester.js` render a
  third-party skill's three-segment id as `<plugin>:<skill>` via the shared
  `formatSkillRef()` (the old two-segment regex would have kept the
  marketplace segment attached). Only `skill-router.js` prints signal
  labels, and it suffixes an inferred one with `(inferred)`;
  `agent-brief-router.js`'s change is id parsing in `namedSkillsIn` only
  (its `BRIEF_MIN_SCORE` of 4 sits above the 2.5 inferred ceiling, so an
  inferred-backed candidate never becomes one of its suggestions). New `build_local_skill_map.py --report-inferred`
  flag prints a per-skill inferred-tag table without writing anything, for a
  precision review. See `docs/skill-map/edge-semantics.md`'s "Inferred router
  signals for third-party skills".
- `skill-refine.md`'s `review` section and `learn-harvest.md` now document
  that a `target_skill` under any plugin cache or marketplace checkout
  (`~/.claude/plugins/cache/`, `~/.claude/plugins/marketplaces/`,
  `~/.codex/plugins/`) is refused at review — fork/vendor into a Rhize
  plugin (recording the fork + drift check in `SOURCES.md`) or contribute
  upstream instead — and that routing such a signal through `skill-forge
  refine capture` is deferred until its project-scope override files can be
  materialized into a plugin cache.
- _2026-09-03_ version bump — 0.25.2 → 0.25.3 (patch); marketplace 2.60.0 → 2.61.0.
- _2026-09-03_ version bump — 0.25.1 → 0.25.2 (patch); marketplace 2.59.1 → 2.60.0.
- _2026-09-03_ version bump — 0.25.0 → 0.25.1 (patch); marketplace 2.58.1 → 2.58.2.
- `tests/rhize-context-manager/test_harvest_noise_filter.py` — first test
  coverage for `scripts/harvest_noise_filter.py` (30 cases: tokenizer,
  reference-building, all four classification outcomes at their boundaries,
  `--max-blocks` union behavior, default-threshold regression pin).

### Fixed

- Cache model metadata at Stop, including turns without a memory pair, so later prompts can
  retain attribution when startup records obscure the bounded transcript tail. Record completion
  identity separately without rewriting prompt-time identity or answer availability; reject stale
  turn events before updating the active cache, including after unmeasured prompts. Late model
  discovery cannot create a second pair on prompt replay.
- Keep passive native memory-measurement hooks silent and successful when a versioned entrypoint
  is unavailable or fails. This prevents an infrastructure error from being treated as Codex's
  Stop continuation signal; package, version-root transition, and repeated-failure coverage pins
  the behavior.

### Changed

- `build_local_skill_map.py` and `suggestion_log_report.py` now resolve the
  skill-usage monitor's data directory through a shared `skill_monitor_data_dir()`
  helper (mirroring the standalone rhize-skill-monitor tool's own `paths.py`
  precedence: `RHIZE_SKILL_MONITOR_HOME`, else `RHIZE_SKILL_MONITOR_ROOT`/the
  default checkout's `data/`, else `~/.rhize/skill-monitor/data`) instead of the
  old hardcoded `rhize-ops/skill-monitor/data/` path, now that the monitor ships
  as its own repo. `/learn-harvest`'s runbook steps were updated to match.
- `/skill-refine run`'s `evolve` invocation now passes `--backend claude`
  explicitly — it previously fell back to SkillOpt-Sleep's offline `mock`
  backend silently, which is why the pipeline had never actually consumed a
  queue entry via `evolve` (all 30 prior consumptions were manual fold-ins).
  Verified via a direct, capped `skillopt-sleep dry-run --backend claude`
  (6 sessions, 5 mined tasks, baseline 0.29 → candidate 0.63, 4 genuine
  proposed edits) — the wrapper's `--backend` passthrough was confirmed at
  source (`evolve.ts:152`), not executed end-to-end with a real backend, to
  keep the one real-backend run capped and bounded. Requires `skillopt-sleep`
  on PATH (`pipx install skillopt`).
- `/learn-harvest`'s noise filter reference set (both the command and the
  `daily-learn-harvest` scheduled routine) now includes `docs/session-guardrails.md`
  and the invoking project's auto-memory `MEMORY.md` — MEMORY.md was the
  dominant missing reference (headroom's dry-run output echoes existing
  MEMORY.md sections back as apparent new findings). Measured against the
  reference docs alone (queue excluded), adding MEMORY.md moved 21 of 41
  candidates in a real 2026-09-03 batch from "kept" to correctly `suppressed`;
  with the live queue's own 821 reference chunks included (production
  config), the queue already caught most of that overlap, so the incremental
  production delta on that same batch was 1 of 41 — still a real, cost-free
  fix (a missing reference file warns and skips, never errors), and its value
  scales with how sparse a given project's queue history is.
- `headroom learn` calls in both files now pass `--main-only`, bounding each
  run to top-level sessions (no time-bounded lookback exists otherwise, and
  reanalyzed session counts were growing weekday over weekday). Daily cadence
  itself is kept — the weekly `headroom-learn-sweep` task that would have
  provided redundant coverage is currently disabled.

### Governance review corrections (2026-09-05)

- A leading explicit `Use`/`Invoke`/`Run` request can identify a unique name-only skill in both
  router paths. Ambiguous identities abstain; ordinary prompts retain implicit routing rules.
  These remain suggestions, not evidence of actual invocation or task-quality improvements.
