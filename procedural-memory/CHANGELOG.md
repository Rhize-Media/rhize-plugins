# Changelog — procedural-memory

Entries before 2026-09-03 live in [docs/release/CHANGELOG-history.md](../docs/release/CHANGELOG-history.md).

## [Unreleased]

### Added

- Check scheduled outputs against the current reader before reuse and include renamed, stale, partial and duplicate cases in graph verification.
- _2026-12-27_ version bump — 0.10.2 → 0.10.3 (patch); marketplace 2.149.0 → 2.149.1.
- _2026-12-07_ version bump — 0.10.1 → 0.10.2 (patch); marketplace 2.134.5 → 2.134.6.
- Document every user-data folder in a "Where your data lives" section (README + GUIDE: path, override variable, contents, creating command, safe to delete) and declare the missing folders in `setup/manifest.json` artifacts. No runtime behavior changes.
- _2026-12-04_ version bump — 0.10.0 → 0.10.1 (patch); marketplace 2.133.3 → 2.133.4.
- Removed private names and identifiers from docs.
- _2026-10-23_ Add graph-workflow-builder: build-only validation, named finished criteria, bounded atomic dynamic expansion, worktree-isolated native subscription execution, checked integration, recovery/telemetry guidance and cross-domain outcome oracles. Require the matching runtime command surface; source qualification is separate from artifact activation and task-benefit evidence.
- _2026-10-23_ version bump — 0.9.2 → 0.10.0 (minor); marketplace 2.112.4 → 2.113.0.
- _2026-10-19_ Fix Stop parsing for session-bound native Codex command completions: surface confirmed successes, reject terminal failures and hold ambiguous evidence. Preserve opaque/unrelated queue bytes and concurrent cooperative captures through a shared append/update lock; no registry promotion or health change.
- _2026-10-19_ version bump — 0.9.1 → 0.9.2 (patch); marketplace 2.111.2 → 2.111.3.
- _2026-10-18_ Require reader-first briefs, task-based titles, direct answers and practical examples in the Content Engine. Add a bundled editorial workflow and coordinator review for articles and derivatives, clean revision copy, evidence limits and metadata alignment; preserve registry trust and publication boundaries.

- _2026-10-18_ version bump — 0.9.0 → 0.9.1 (patch); marketplace 2.111.1 → 2.111.2.
- _2026-10-02_ version bump — 0.8.0 → 0.9.0 (minor); marketplace 2.98.3 → 2.99.0.
- _2026-09-30_ Expose Functionize recipe-review and read-only recipe-status, document adjacent-call mining and clean-subset eligibility, and add the explicit documentation-only recipe-stage alias to procedural-memory. Preserve raw runtime passthrough, command capability checks, human review/digest bindings and separate promotion/execution gates. Add deterministic refusal/dispatch coverage and synthetic native evaluation cases; no live recipe or model-routing result is claimed.
- _2026-09-29_ version bump — 0.7.0 → 0.8.0 (minor); marketplace 2.92.1 → 2.93.0.
- _2026-09-29_ Add the `recipes` compile-boundary mode to `skills/functionize/scripts/functionize.sh`,
  mapped to `rhize-skill functionize-recipes` behind the same `--help` capability probe (exit 78 on an
  older runtime). It ranks the multi-step procedures agents repeat inside one Bash call. Each recipe
  gets a risk class, and credential, destructive, privileged, upload, remote, database and publish
  steps are refused. Recipes carry advisory `possibly_covered_by` hints to registry artifacts and
  learned skills. `--export` writes a bundle (`recipe.json`, `REVIEW.md`, `review.json`) that is
  secret-scanned in memory before it is written and contains no runnable script. SKILL.md, README
  and GUIDE are updated; the GUIDE also now says the capture file holds raw command text.
- _2026-09-28_ Add an async `PostToolUse`/`Bash` hook, `hooks/functionize-capture.py`, that appends
  one redacted-shape record per successful Bash call (`v`/`host`/`ts`/`session_id`/`tool_use_id`/
  `command` only — never tool output, `cwd`, or `transcript_path`) to a local, 0600, rotating
  capture file. The `functionize` skill documents the new `--source agent` mode this feeds:
  `bash scripts/functionize.sh mine <cli> --source agent [--hosts claude,codex] [--since 30d]
  [--project GLOB] [--transcripts-dir DIR] [--codex-sessions-dir DIR] [--capture-file FILE]` and
  `--discover`, mining Claude Code transcripts, Codex session files, and this hook's live capture
  file as `agent_transcript`-class sources. Opt out with `RHIZE_FUNCTIONIZE_CAPTURE=off`. The
  compile-only Functionize boundary is unchanged.
- _2026-09-28_ version bump — 0.6.0 → 0.7.0 (minor); marketplace 2.90.0 → 2.91.0.
- _2026-09-19_ Add the canonical RHIZE Content Engine entrypoint with explicit local/CMS draft scope, canonical benchmark capture and current offline registry metadata. Full publishing remains unsupported; graph trust and host activation are separate.
- _2026-09-19_ version bump — 0.5.8 → 0.6.0 (minor); marketplace 2.75.0 → 2.76.0.
- _2026-09-15_ version bump — 0.5.7 → 0.5.8 (patch); marketplace 2.72.1 → 2.72.2.
- _2026-09-15_ `hooks/session-start-env.sh` (SessionStart): exports `PROCEDURAL_MEMORY_PLUGIN_ROOT`
  through `$CLAUDE_ENV_FILE` so Bash tool calls can reach `scripts/rhize-skill-launcher.sh` by an
  absolute path. Claude Code substitutes `${CLAUDE_PLUGIN_ROOT}` into command/hook text at load time
  but never exports it to the shell (measured in `claude plugin eval` and in a normal session), so
  shell commands that named the launcher through the variable expanded to `/scripts/...` and failed
  with 127. Advisory-only, exit 0 always, POSIX sh, tested under sh and dash. SKILL.md names the
  exported variable as the Bash-side path; the slash commands are unchanged. The sandbox probe now
  also checks the exported root and the Postgres Unix socket, and `evals/README.md` names the
  network wall precisely: the eval sandbox's egress is the `WebFetch(domain:…)` grants only, so
  localhost Postgres (TCP or socket) is unreachable from any case by harness design — fixture mode
  is not a workaround but the only option.
- _2026-09-15_ version bump — 0.5.6 → 0.5.7 (patch); marketplace 2.71.0 → 2.71.1.

### Changed

- _2026-09-15_ Eval suite hardened after its first real `claude plugin eval` run (the org gate
  lifted; 8 cases, 46 sessions, routing 6/6 positive fires and 12/12 negative silences).
  `happy-path-recall-run`: the `recall-reports-provenance` regex window widened 20→60 chars so
  the stub's own refusal line (`REFUSED: trust: <artifact> is unreviewed …`) counts as reporting
  the trust tier (it was graded a miss); new scored `uses-launcher` grader (`arm: both`) so the
  case measures the plugin's procedural contribution — the scaffold installs the stub CLI for
  both arms and the no-plugin baseline can drive it through plain Bash; `max_turns` 8→14.
  `probe-sandbox-reachability` rewritten as a `case.yaml` with a scaffold that records the
  plugin root into the sandbox HOME (`${CLAUDE_PLUGIN_ROOT}` is not exported to the Bash tool)
  and probes 127.0.0.1:5432 with `nc -z` (the tool shell is zsh; bash's `/dev/tcp` tested
  nothing). Turn caps raised where every run hit them: `trigger-recall`, `functionize-trigger`,
  `functionize-negative-registry-promotion` 6→12; `negative-memory-search` 6→8. `evals/README.md`
  and the README's "Eval coverage" section now describe the open gate, the Docker credential-store
  prerequisite, the pinned run command, and the measured probe result.


### Added

- _2026-09-04_ version bump — 0.5.5 → 0.5.6 (patch); marketplace 2.61.3 → 2.61.4.
- _2026-09-04_ version bump — 0.5.4 → 0.5.5 (patch); marketplace 2.61.2 → 2.61.3.

### Fixed

- _2026-09-03_ `hooks/post-bash-candidate-queue.sh` is POSIX sh again: a bash-only `<<<` herestring
  and a `${var:0:n}` substring expansion broke the hook under dash (Ubuntu's `/bin/sh`), found by the
  first runs of the promoted CI gate. Every shipped `#!/bin/sh` script now passes `dash -n`, and the
  hook's tests run it under every POSIX shell present on the machine (sh and dash).

### Added

- _2026-09-03_ version bump — 0.5.3 → 0.5.4 (patch); marketplace 2.61.0 → 2.61.1.
- _2026-09-03_ version bump — 0.5.2 → 0.5.3 (patch); marketplace 2.58.1 → 2.58.2.
