# Changelog — project-launcher

Entries before 2026-09-03 live in [docs/release/CHANGELOG-history.md](../docs/release/CHANGELOG-history.md).

## [Unreleased]

### Added

- _2026-12-07_ version bump — 1.15.4 → 1.15.5 (patch); marketplace 2.134.6 → 2.134.7.
- Document every user-data folder in a "Where your data lives" section (README + GUIDE: path, override variable, contents, creating command, safe to delete) and declare the missing folders in `setup/manifest.json` artifacts. No runtime behavior changes.
- _2026-12-04_ version bump — 1.15.3 → 1.15.4 (patch); marketplace 2.133.4 → 2.133.5.
- Removed private names and identifiers from docs.
- _2026-11-10_ version bump — 1.15.2 → 1.15.3 (patch); marketplace 2.121.1 → 2.121.2.
- Carry frontend design authority, affected UI states and browser acceptance from PRD through implementation handoff; skip the branch for nonvisual work.
- _2026-11-01_ version bump — 1.15.1 → 1.15.2 (patch); marketplace 2.115.0 → 2.115.1.

### Fixed

- Add bounded opt-in background admission metadata to the shared local transport; default native admission, request deadlines and fail-closed transport rules stay unchanged. Development search opts in without retrying rejected calls.

### Added

- _2026-10-30_ version bump — 1.15.0 → 1.15.1 (patch); marketplace 2.114.2 → 2.114.3.
- _2026-10-16_ Laya advise everywhere (see the GSD directive entry below). `gsd-directive` is a critical decision that may reach `advise` through the baseline gate with zero critical misses; it ships in `shadow` and nothing is advised until the gate earns it. `install --local-laya` writes the local advisory env and copies the shared `typed_advice.py`.
- _2026-10-16_ version bump — 1.14.0 → 1.15.0 (minor); marketplace 2.107.0 → 2.108.0.
- _2026-10-16_ GSD directive advice: local-Laya `supervise` now asks the `gsd-directive` decision through the shared `typed_advice.py` (fixes the dead advisory path that sent only noul questions), suppresses `finish_candidate` until checks and review pass, records `critical_if_wrong` from trusted state, and shows advice only when the registry earns `advise`. `install` copies `typed_advice.py` and takes `--local-laya`; new `outcome` command; SubagentStart text is mode-aware; SubagentStop records no outcome and never adds a block; `status` reports the effective mode. Hosted Jev is unchanged.
- _2026-10-10_ version bump — 1.13.0 → 1.14.0 (minor); marketplace 2.101.1 → 2.102.0.
- _2026-10-10_ Router: rhize-visual-plan drops the generic `review` topic, which sent "weekly review"/"literature review" prompts to it.
- _2026-10-10_ version bump — 1.12.0 → 1.13.0 (minor); marketplace 2.100.4 → 2.101.0.
- _2026-10-10_ rhize-visual-plan's BuilderIO fork is now recorded in skills/SOURCES.md (fork-of + content-hash drift check); project-launcher depends on rhize-visual-plan; rhize-visual-plan augments project-planning.
- _2026-09-29_ version bump — 1.11.1 → 1.12.0 (minor); marketplace 2.93.2 → 2.94.0.
- _2026-09-29_ `rhize-visual-plan`: `viewer/bin/launch.mjs` runs the viewer from any install, including the version-pinned plugin cache, without writing `node_modules` into the skill.
  - It uses Node builtins only. It copies an explicit list of shipped files to a private, content-addressed cache (`~/.cache/rhize-plan-viewer/<hash>/`, or `RHIZE_PLAN_VIEWER_HOME`) and runs `npm ci` there against the newly committed `viewer/package-lock.json`, refusing unpinned installs.
  - A cache entry is used only after verification against the source hash; incomplete or tampered copies are rebuilt. Concurrent first runs publish one copy, and exit codes and signals are passed through.
  - Symlinks are refused in the viewer sources, including a symlinked `src/`, and as the cache root itself, checked on every run. A symlinked `~/.cache` parent is allowed.
  - An unwritable cache gives a hint to set `RHIZE_PLAN_VIEWER_HOME`, and stale `.tmp-*` install directories older than a day are swept.
  - This replaces the 1.11.1 "install from a checkout" instruction; in-place `npm ci` remains only for viewer development.
  - Design reviewed by Codex gpt-6-sol. A real `npm ci` + `build` run produced a 3.4 MB HTML export; eight offline tests use a stub npm.
- _2026-09-29_ version bump — 1.11.0 → 1.11.1 (patch); marketplace 2.92.0 → 2.92.1.
- _2026-09-29_ `rhize-visual-plan`: the viewer and Obsidian-plugin install steps now say to run `npm install` from a git checkout of rhize-plugins, never inside the version-pinned plugin cache (replaced on every update). `node_modules` is untracked, so the skill map's tracked-file digest and the MCP Skills extension's 512-file / 16 MiB limit only count what the skill ships. The `project-launcher` skill names the obsidian-mcp-server 3.x search tool (`obsidian_search_notes`); the rename itself shipped with obsidian-second-brain 1.7.6.
- _2026-09-25_ version bump — 1.10.0 → 1.11.0 (minor); marketplace 2.81.2 → 2.85.0 across four decision-layer plugins.
- Extend the existing one-call GSD planner/executor/verifier supervision with skill/workflow, graph, retention, model/worker, tool-risk and browser QA checks. Add a private 1,000,000-token duplicate-control ledger for later software-task trials.

- _2026-09-25_ version bump — 1.10.0 → 1.11.0 (minor); marketplace 2.84.0 → 2.85.0.
- _2026-09-24_ Local Laya checkpoint routing evidence and fixed Foreman-style GSD supervision questions for planner, executor, and verifier. A bounded local research runner compares pinned checkpoints, question wording, and abstention thresholds on human-adjudicated labels with a locked holdout and Arm A evidence.
- _2026-09-24_ version bump — 1.9.1 → 1.10.0 (minor); marketplace 2.79.1 → 2.80.0.
- _2026-09-24_ version bump — 1.9.0 → 1.9.1 (patch); marketplace 2.79.0 → 2.79.1.
- _2026-09-24_ version bump — 1.8.3 → 1.9.0 (minor); marketplace 2.78.1 → 2.79.0.
- _2026-09-24_ Project-local Jev/Laya typed decision client, GSD planner/executor/verifier skill injection, per-agent invocation hooks, privacy-safe receipts, and a provider probe in the handoff gate. Pin GSD 1.42.3 and use its Claude Code `/gsd-autonomous` command.
- _2026-09-03_ version bump — 1.8.2 → 1.8.3 (patch); marketplace 2.59.1 → 2.60.0.

### Fixed

- _2026-09-24_ The launch probe now supplies Laya's required question instructions and rejects a local response routed to a different checkpoint.
- _2026-09-24_ Local Laya calls no longer send Jev's default model ID, which silently selected a base checkpoint. New decision clients start in shadow mode with distinct shadow receipts; advisory suggestions require an explicit mode override after checkpoint evaluation.
