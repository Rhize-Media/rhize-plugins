# Changelog — rhize-devflow

- Add approved per-host macOS update queues and LaunchAgents outside plugin caches. Automatically update and verify when each app closes independently; preserve enabled state, retain receipts, hold interrupted/mismatched work, and detect startup races with stable global hooks. Scope existing cache fingerprints to the loaded host. Freeze approved package trees and complete catalog entries so unrelated intervening releases do not block app-close updates; changed targets or dirty catalog worktrees still hold.

Entries before 2026-09-03 live in [docs/release/CHANGELOG-history.md](../docs/release/CHANGELOG-history.md).

## [Unreleased]

### Added

- _2026-12-18_ version bump — 2.37.1 → 2.38.0 (minor); marketplace 2.146.0 → 2.147.0.
- Add a "Changing a credential name" section to `credential-access` (list every reader, including config files outside repositories and installed copies; repoint, verify, delete the old item only through a guarded delete command when installed) and a sentence on what a missing-item lookup means. Description and router phrases are unchanged.
- Require an impact map that changes a credential name, loader or Keychain service field to paste the credential impact command's output (or the roots searched and not searched), and add an optional credential-reader check to `/rhize-devflow:review` that runs a read-only `kc-lint scan --repo-only` when that tool is installed and treats its findings as advisory.
- _2026-12-15_ version bump — 2.37.0 → 2.37.1 (patch); marketplace 2.141.1 → 2.141.2.
- _2026-12-11_ version bump — 2.36.0 → 2.37.0 (minor); marketplace 2.140.0 → 2.141.0.
- Let unattended runs keep the refactor gate on. The prompt hook no longer arms on turns the host starts (background-task and subagent hand-backs, system notes), and a launcher can set `RHIZE_REFACTOR_GATE_AUTO_ARM=off` so a headless launch prompt arms nothing; existing receipts stay enforced, a settings-file `env` declaration voids the switch, and commands or writes that set or persist a gate switch are denied (best effort). While a receipt is pending, native writes of git-ignored, untracked files (runtime output) pass as they already did on the shell path. `git merge --ff-only`, alone or after a plain `git fetch`, is held only by a modified or staged tracked file under a pending or prepared receipt. `dismiss --if-unedited` clears a receipt only when no source visibly changed since it was armed, and the gate's own CLI is no longer text-matched as a release. A patch `*** Move to:` target is now checked as a write.
- _2026-12-07_ version bump — 2.35.4 → 2.36.0 (minor); marketplace 2.134.12 → 2.135.0.
- Add native Node isolated test evidence: `test_invocation` source `node_test` runs one exact `.js`/`.mjs`/`.cjs` file through a trusted `node:test` driver in the opt-in sandbox. Empty files, early exits, skipped, TODO, cancelled, failed and unparsable tests stay unsupported, and Node failures cannot establish a killed mutant. Optional `snapshot_files` limits the sandbox snapshot to an explicit tracked file list that must include every contract file and each ancestor `package.json`; packets bind the list and hashes. Runner 1.3.0.
- _2026-12-07_ version bump — 2.35.3 → 2.35.4 (patch); marketplace 2.134.2 → 2.134.3.
- Document every user-data folder in a "Where your data lives" section (README + GUIDE: path, override variable, contents, creating command, safe to delete) and declare the missing folders in `setup/manifest.json` artifacts. No runtime behavior changes.
- _2026-12-07_ version bump — 2.35.2 → 2.35.3 (patch); marketplace 2.134.0 → 2.134.1.
- Stop the commit gate from blocking commands that only mention `git commit`/`push`/`merge` or `gh pr merge` in quoted text or heredoc documents. The gate now parses each command into the simple commands that would run (subshells, substitutions, unquoted heredoc bodies, `sh -c`/`eval` bodies, `rtk`/`env`/`timeout` prefixes) and allows a mention only when every command is one that cannot run its arguments. Interpreter bodies, dynamic commands and unmodelled syntax fail closed to the text match, which now also catches `git -c … commit`, `git --no-pager push` and argv-list calls.
- _2026-12-04_ version bump — 2.35.1 → 2.35.2 (patch); marketplace 2.133.8 → 2.133.9.
- Removed private names and identifiers from docs.
- _2026-12-04_ version bump — 2.35.0 → 2.35.1 (patch); marketplace 2.133.1 → 2.133.2.
- Verify private Impact Map plans by reading the exact file in its owning checkout before preparing the gate. Git index and history misses can occur for readable, ignored plans.
- _2026-11-24_ version bump — 2.34.1 → 2.35.0 (minor); marketplace 2.128.1 → 2.129.0.
- Add the opt-in Scrollcraft design workflow for original scroll-led stories. Route it from frontend development, preserve the existing app stack, and verify intermediate frames and fallbacks through Browser QA. No upstream engine, scripts or paid services are bundled.

- _2026-11-17_ version bump — 2.34.0 → 2.34.1 (patch); marketplace 2.126.0 → 2.126.1.
- Pin the independent verifier to `high` effort in its agent definition. Without the pin the final commit gate inherited the session's effort level, so `xhigh` sessions ran every verification at `xhigh`. The model, tool allowlist and verdicts are unchanged; a host-level `CLAUDE_CODE_EFFORT_LEVEL` still takes precedence.
- _2026-11-10_ version bump — 2.33.3 → 2.34.0 (minor); marketplace 2.120.1 → 2.121.0.
- Route a single AI-looking screen to independently installed Unslop (heydamir/unslop, CC-BY-4.0): nine ordered passes then stop, no paid image service without approval, story video only on request. State the Impeccable/Taste/Unslop division of labour; an explicit Impeccable command keeps Impeccable. Add the `unslop` native frontend case.
- _2026-11-09_ version bump — 2.33.2 → 2.33.3 (patch); marketplace 2.119.2 → 2.119.3.
- Close a Codex idle fail-open in the 2.33.2 hook fallback: a transient classification failure now records the unclassified process lineage (still claiming the host owner), and an unreadable lineage marks the conversation `ownersUnknown`, which keeps idle publication closed. Pre-mutation worker inventory failures retry as `waiting_for_idle` with `inventoryError` instead of latching `held`. `hook-errors.jsonl` writes use the safe-path/O_NOFOLLOW/0600 rules with a size bound; a test no longer writes into the real log.
- _2026-11-09_ version bump — 2.33.1 → 2.33.2 (patch); marketplace 2.119.1 → 2.119.2.
- Stop updater hooks from blocking prompts and tools when host process inventory fails transiently (sysctl argv EINVAL on MCP/host processes mid-spawn or exit); hooks keep the last known owners, which leaves idle() and the worker fail-closed. Unexpected hook errors now name their category in the stop reason and append to `hook-errors.jsonl`.
- _2026-11-09_ version bump — 2.33.0 → 2.33.1 (patch); marketplace 2.119.0 → 2.119.1.
- Preserve installed Codex versions for open conversations with isolated native staging and additive publication; gate qualified idle cutover on correlated turn ends, fresh quiet periods and process identities. Keep Claude and unqualified lifecycle coverage on the closed-host fallback; never infer idle from elapsed time.- _2026-11-09_ version bump — 2.32.1 → 2.33.0 (minor); marketplace 2.118.0 → 2.119.0.
- Route supplied reference animations to independently installed Reanimate; preserve motion-only defaults, reference-asset rights, restricted-source recordings, existing tools and separate measured-motion/browser acceptance.
- _2026-11-06_ version bump — 2.32.0 → 2.32.1 (patch); marketplace 2.117.1 → 2.117.2.
- _2026-11-03_ version bump — 2.31.1 → 2.32.0 (minor); marketplace 2.116.1 → 2.117.0.
- _2026-11-03_ version bump — 2.31.0 → 2.31.1 (patch); marketplace 2.116.0 → 2.116.1.
- Require current-source evidence for component behavior claims and preserve collapsed-content focus/accessibility during disclosure motion.
- Native frontend trials: reapply project authority after upstream skill loading; reject unrequested media/motion quotas and invented content/signup fallbacks; distinguish pending UI from handler re-entry evidence.
- Add conditional frontend skill selection, UI review routing and observed browser-state acceptance. Remove stale DevTools parameters, distinguish lab/field Web Vitals, and declare optional Designlang/Playwright CLI capabilities.
- _2026-11-01_ version bump — 2.30.4 → 2.31.0 (minor); marketplace 2.114.5 → 2.115.0.

### Fixed

- Add bounded opt-in background admission metadata to the shared local transport; default native admission, request deadlines and fail-closed transport rules stay unchanged. Development search opts in without retrying rejected calls.

### Added

- _2026-10-30_ version bump — 2.30.3 → 2.30.4 (patch); marketplace 2.114.4 → 2.114.5.
- _2026-10-25_ version bump — 2.30.2 → 2.30.3 (patch); marketplace 2.113.2 → 2.113.3.
- Synchronize the real forked-cleanup test fixture before its unchanged .5-second deadline, exercise delayed startup deterministically, and retain a separate direct startup-bound check. Production sandbox behavior and deadlines remain unchanged.

- Block recognizable installed Rhize updates inside native sessions; compare per-session package metadata before/after tools and stop once on drift. Shell-resident missing-file checks deny tools and end Stop handling without a continuation loop. Preserve existing credential/refactor failures and require closed-host updates with normal trust review; arbitrary external updaters remain outside containment.

- _2026-10-23_ version bump — 2.30.1 → 2.30.2 (patch); marketplace 2.112.3 → 2.112.4.
- Reap an exited subprocess leader before one macOS process-group cleanup retry; persistent permission denial still invalidates Skylos evidence.
- _2026-10-23_ version bump — 2.30.0 → 2.30.1 (patch); marketplace 2.112.1 → 2.112.2.
- _2026-10-22_ version bump — 2.29.0 → 2.30.0 (minor); marketplace 2.111.3 → 2.112.0.
- _2026-10-22_ Add opt-in pinned-local-image Docker evidence for exact declared Python test files and package-script oracles. Isolate a read-only tracked snapshot with no network/host credentials; classify actual Python test-method assertion failures separately from setup/import/empty-suite failures, bind writer+adapter receipts and verify cleanup. Package-script failures cannot establish a killed mutant; unavailable isolation stays unsupported. Never execute tests on the ambient host.
- _2026-10-16_ version bump — 2.28.0 → 2.29.0 (minor); marketplace 2.108.0 → 2.109.0.
- _2026-10-16_ version bump — 2.27.0 → 2.28.0 (minor); marketplace 2.104.3 → 2.105.0.
- _2026-10-16_ **Refactor gate: shell writes no longer bypass "impact map before source edits".** An executor edited six source files through Bash (Python heredoc, heredoc redirect, `sed -i`) while the receipt was `pending`; only the commit was caught, and `prepare` then baselined the edits so the evidence trail was rebuilt after the fact. `hook-command` now parses recognizable shell writes (redirects, `tee`, `sed -i`/`perl -i`, `cp`/`mv`, `git apply`/`patch`, interpreter `-c`/`-e`/heredoc writes; `rtk` prefixes included) and routes tracked or new non-ignored code targets through the same check as the edit tools, including auto-prepare, the `implementation` transition and owner recording. A new PostToolUse `hook-command-post` compares the tree with the dirty snapshot taken when the receipt was armed (and the files of a `git commit` run by the same command), reports source the static check missed, and records it; `prepare` keeps that snapshot and `reconcile` requires recorded paths in the map. Read-only commands, quoted operator arguments (`grep -c '>'`) and writes to scratch, ignored, log or out-of-workspace paths pass; an independent verifier's false positives and misses were fixed before release. Also: an untracked nested worktree no longer blocks a docs-only commit, reconcile no longer flags plan files, and `prepare` accepts a map in the primary checkout of a linked worktree. Tests: `tests/rhize-devflow/test_refactor_gate.py` shell-write, post-command, nested-worktree and linked-worktree cases.
- _2026-10-16_ Laya advise everywhere. `typed_checkpoint.py --mode advise` (`devflow-next-action`, critical when hard gates are not all true) and `typed_selection.py --mode advise` (`browser-qa-selection`) use the shared `typed_advice.py` and gain an `outcome` subcommand; the advisory line never changes an obligation, approval or gate, and `RHIZE_LAYA_DEVFLOW_SHADOW` is removed in favour of the registry mode. New `check_plan.py` (`plan`, `verify`, `outcome`) is the S4 deterministic relaxation planner for `/rhize-devflow:check` Phase 3a: it reads git itself (clean `GIT_*` environment, base = merge-base of `--trunk` (default `origin/main`) and `HEAD`, a missing trunk or a `--base` that is not an ancestor means the full list, committed, staged and unstaged changes, assume-unchanged and skip-worktree entries refused), relaxes only `test-full`, `lint`, `browser-qa` and `mutation` on eligible routine diffs (a test-only diff keeps mutation), never touches protected paths (CI and release directories, `*.config.*`, rc files, `conftest.py`, `alembic/`, `deploy*`/`release*`/`publish*`, shell scripts, auth-shaped names) or the never-relaxable set (deploy, publish, credentials, approvals, security review, required CI, production-merge review), binds the plan to the base, the diff, the index and the checks file, and fails closed to the full list; `verify` needs `--stage`, `--repo` and `--checks` and honours a relaxed plan only while the advice record shows Laya chose `relaxed` in the treatment arm and the registry is still in `advise`. Laya chooses between the full list and the deterministic relaxed list; it cannot add or widen anything. See [check relaxation](docs/check-relaxation.md). Everything ships in `shadow` until the baseline gate earns `advise`.
- _2026-10-16_ version bump — 2.27.2 → 2.28.0 (minor); marketplace 2.105.1 → 2.106.0.
- _2026-10-16_ version bump — 2.27.1 → 2.27.2 (patch); marketplace 2.105.0 → 2.105.1.
- 2026-10-15: Add CLI-first credential-access skill and pre-execution Keychain GUI guard; cover shell escaping, CUA code, source-only code-mode wrappers, redacted denials and harmless native marker fixtures. Native results and unresolved activation/authority gates are recorded in STATE.md; no Laya promotion.
- _2026-10-15_ version bump — 2.27.0 → 2.27.1 (patch); marketplace 2.104.3 → 2.104.4.
- _2026-10-10_ version bump — 2.26.0 → 2.27.0 (minor); marketplace 2.101.1 → 2.102.0.
- _2026-10-10_ Router: data-mutation-consistency returns to the `supabase` stack; sanity-development declares the router phrase "cms development".
- _2026-10-10_ version bump — 2.25.8 → 2.26.0 (minor); marketplace 2.100.4 → 2.101.0.
- _2026-10-10_ Skill-map relations: browser-qa and mutation-check supersede the deprecated per-step commands; impact-map → check → review declared as a workflow; data-mutation-consistency carries the postgresql stack and sanity-development the consolidated content-authoring topic.
- Obsidian document gate repair: ordinary Markdown notes beneath a real .obsidian vault marker are exempt across write, reconciliation and release checks. Preserve executable, MDX, embedded repository/plugin, hidden runtime and mixed-patch boundaries; add native-write and Codex-patch regression coverage.
- _2026-10-04_ version bump — 2.25.7 → 2.25.8 (patch); marketplace 2.100.1 → 2.100.2.
- _2026-10-02_ version bump — 2.25.6 → 2.25.7 (patch); marketplace 2.98.1 → 2.98.2.
- Optional upstream Ponytail companion: full-mode implementation ladder and scoped advisory complexity review in simplify/review. Preserve user scope, behavior, required checks and release authority; keep six skills and hooks upstream rather than copying them.
- _2026-10-02_ version bump — 2.25.5 → 2.25.6 (patch); marketplace 2.98.0 → 2.98.1.
- _2026-09-29_ version bump — 2.25.4 → 2.25.5 (patch); marketplace 2.93.0 → 2.93.1.
- _2026-09-29_ Refactor gate: prose under `.claude/analyses/` and `.codex/analyses/` (`.md`, `.markdown`, `.txt`, `.rst`) is exempt from write, command and release gating, like `claudedocs/`. That is the designated location for agent reports and analyses, and writing a report there used to require an impact-map receipt. Code files under those folders stay gated.
- _2026-09-29_ version bump — 2.25.3 → 2.25.4 (patch); marketplace 2.91.0 → 2.91.1.
- **Refactor-gate Stop block scoped to owner sessions.** A read-only session in the same checkout was blocked at every Stop while another session held the workspace in `implementation` (2026-09-28). The gate now records each session whose gated source write it allowed (`owner_sessions`, from the hook payload `session_id`, carried through re-prepare) and blocks Stop only for those owners. Write and release gates stay workspace-wide. A Stop without `session_id`, or a receipt with no recorded owner, still fails closed. Tests: `tests/rhize-devflow/test_refactor_gate.py` Stop-ownership cases.
- _2026-09-28_ version bump — 2.25.2 → 2.25.3 (patch); marketplace 2.90.0 → 2.90.1.
- **Context-document gate repair.** Allow prose in `.planning/` and `docs/` and standard context Markdown files in nested projects. Share exemptions across write, reconciliation and release checks; keep executable files, MDX and mixed source/documentation edits gated. Regression reproduces the rejected `.planning/STATE.md` Codex patch.
- _2026-09-27_ version bump — 2.25.1 → 2.25.2 (patch); marketplace 2.86.0 → 2.86.1.
- _2026-09-26_ version bump — 2.25.0 → 2.25.1 (patch); marketplace 2.85.0 → 2.85.1.
- _2026-09-25_ version bump — 2.24.0 → 2.25.0 (minor); marketplace 2.81.2 → 2.85.0 across four decision-layer plugins.
- Add source-bound local Laya shadow ranking for legal tool-risk and approved browser QA candidates. No action, approval, check, review or release gate changes.

- _2026-09-25_ version bump — 2.24.0 → 2.25.0 (minor); marketplace 2.82.0 → 2.83.0.
- _2026-09-24_ version bump — 2.23.1 → 2.24.0 (minor); marketplace 2.80.0 → 2.81.0.
- Add opt-in local Laya shadow multi-check signals at impact-map, check, test-evidence, review and completion. Hash current evidence bytes, use bounded observations, and keep all deterministic gates, approvals and worker actions unchanged.
- _2026-09-24_ version bump — 2.23.0 → 2.23.1 (patch); marketplace 2.78.0 → 2.78.1.
- _2026-09-24_ **Progressive-disclosure impact mapping.** The always-loaded command is 500 words
  or fewer while retaining CodeGraph preflight/fallback, the required semantic-map sections,
  `prepare`, implementation, reconciliation, verdict, and dismissal contracts. Detailed rationale,
  examples, the optional context-pack bridge, troubleshooting, and failure modes moved to an
  on-demand reference and are checked against the compact command deterministically.
- _2026-09-24_ version bump — 2.22.0 → 2.23.0 (minor); marketplace 2.77.0 → 2.78.0.
- _2026-09-24_ **Versioned activation and source-bound lifecycle evidence.** The installed prompt
  hook remains `auto`; trusted adapters can select `required` per invocation with an explicit
  implementation task kind, while the off study arm omits Devflow rather than disabling a safety
  gate or adding a new bypass. Receipts now store prompt hashes instead of raw task text and bind append-only phase events,
  active handler-invocation counts, a policy-derived reason code, plugin version, source commit when available, and gate-source
  hash. A frozen 48-prompt provider-free corpus checks both Claude and Codex payload shapes.
- _2026-09-19_ version bump — 2.21.1 → 2.22.0 (minor); marketplace 2.73.3 → 2.74.0.
- _2026-09-09_ version bump — 2.21.0 → 2.21.1 (patch); marketplace 2.70.0 → 2.70.1.

### Fixed

- _2026-09-28_ `hook-command` resolves the Git workspace a Bash command targets from the command
  itself, not only from the payload's cwd: a leading `cd <dir> &&`/`cd <dir>;`, `git -C <dir>`, or
  `--git-dir=`/`--work-tree=` flag is now honored for the commit/push/merge block and the
  patch-carried source-write check, matching what `git -C` already did. A session whose cwd is
  repo A running `cd /path/to/repoB && git commit …` (no `git -C`) was being judged against repo
  A's receipt and blocked even though the commit happens in repo B. Anything ambiguous (more than
  one leading `cd`, a subshell, `pushd`, or a variable/command substitution in the path) keeps
  today's cwd-based behavior, and a resolved target that isn't a real Git repo falls back to cwd —
  never weakening the gate.
- _2026-09-26_ If a material-work prompt is pending and exactly one complete impact map created
  for that request carries its opaque `Preparation ID:` plus an explicit `Discovery query:` line,
  the first source-write hook prepares that map before allowing the write. Missing, stale, invalid,
  or ambiguous maps remain blocked. This removes a repeated interruption without weakening the
  receipt or reconciliation gates.

- _2026-09-09_ the refactor gate no longer arms a receipt at the filesystem root, and never matches
  one during workspace lookup. A Projectless context (no repository cwd) resolved its workspace to
  `/` and armed a `pending` receipt there; because workspace resolution falls back to a
  longest-prefix containment scan, that receipt matched **every** path on the machine. Observed
  effect: release commands blocked in unrelated repositories while `status` reported those repos
  reconciled. Latent effect, and the reason this is a fix rather than a papercut: `hook_write`
  promotes a receipt to `implementation` and the Stop hook blocks turn end on that phase through
  the same lookup — so a root receipt could stop every session on the machine from declaring
  completion, including a scheduled routine mid-run. `prepare` at the root now warns and exits 0
  (deliberately not a new nonzero failure mode for automation) instead of walking the entire
  filesystem looking for Git roots. `status`/`dismiss --workspace /` still read a stale root
  receipt directly so operators can find and clear one.

### Added

- _2026-09-09_ version bump — 2.20.3 → 2.21.0 (minor); marketplace 2.69.1 → 2.70.0.
- _2026-09-09_ **Generated-docs exemption: `claudedocs/` prose no longer trips the refactor
  gate.** A scheduled routine that records its findings in `claudedocs/` hit the gate on every
  run with nothing to map — the write has no symbol, caller, test, or semantic delta to
  describe, so the only available move was `dismiss`, which is meant for misclassification, not
  for a whole category of expected writes. `is_docs_path()` now exempts `DOCS_PATHS`
  (`claudedocs/`) when the extension is prose (`DOCS_EXTENSIONS`: `.md`, `.mdx`, `.markdown`,
  `.txt`, `.rst`), reaching the same three places as the config exemption: `hook-write` doesn't
  block and doesn't advance a `prepared` receipt, `hook-command` counts it among exempt dirty
  paths, and `reconcile` won't let it force `OUT_OF_SYNC`.
  The extension condition is load-bearing, mirroring the `.eslintrc.js` precedence rule above
  it: without it the exemption is a trivial bypass — park code under `claudedocs/`, edit it
  ungated, then move it — so `claudedocs/scripts/fix.py` stays gated. The tree list is
  deliberately just `claudedocs/`; a generic `docs/` is not exempt, since hand-maintained docs
  trees routinely hold fixtures and executable examples. Covered by three new `hook-write` and
  three new `hook-command` assertions in
  `tests/rhize-devflow/test_refactor_gate_config_scope.sh` (358 devflow tests pass).
- _2026-09-03_ version bump — 2.20.2 → 2.20.3 (patch); marketplace 2.59.1 → 2.60.0.
- _2026-09-03_ version bump — 2.20.1 → 2.20.2 (patch); marketplace 2.58.1 → 2.58.2.
