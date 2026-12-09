Preparation ID: 5be1736db15880fd016b7d37
Discovery query: validate_answer|ANSWER_SCHEMA|install_bridge|registrations|mirror_desktop

## Current behavior and evidence
- `rhize-ops/scripts/agent_bridge.py` `validate_answer` raises `invalid answer status/summary` when the worker's `summary` is blank. A Codex worker sometimes returns a schema-valid answer with `"summary": ""` and good findings, so the whole job fails and the findings are lost.
- `rhize-ops/scripts/install_bridge.py` manages the `rhize-bridge` entry for Claude Code, Codex and (optionally) Muse Code. It does not know about Claude Desktop's own entry in `claude_desktop_config.json`, which Code-tab sessions use; that entry is stale (older release, no model pins, no `--inspect-root`).

## Intended semantic delta
- A blank summary is repaired before validation only when the answer has findings and no changes: the summary becomes the first finding's message, whitespace-collapsed and cut to 200 characters (with an ellipsis). The job result then carries `summary_source: "derived_from_finding"`. All other blank-summary cases still fail with the same reason. `VERSION` goes from 1.2.0 to 1.2.1.
- New installer mode `--mirror-desktop` (with `--wait-for-quit N`, `--reopen`) copies the Claude Code entry's `command` and `args` into Desktop's existing `rhize-bridge` entry, only while Desktop is not running, after a handshake, with a private backup, an atomic write and a verify-or-restore step. `activate()` prints a non-fatal stale-Desktop warning.

## Invariants and must-not-change boundaries
- `ANSWER_SCHEMA`, the argv built by `worker_command` apart from the prompt text, and request fingerprints are unchanged. `SYSTEM` changes by one sentence (see the addendum), which changes `policy_hash`.
- `validate_answer` keeps its signature and strictness; results without a repair are byte-identical (no new key).
- The installer never creates a Desktop entry, never writes while Desktop runs, changes only `command`/`args` of that one entry, and activation never fails because of Desktop.
- Public repo: no personal names or home paths; stdlib only.

## Current structural touchpoints
Changed by this work:
- rhize-ops/scripts/agent_bridge.py (repair_summary helper, caller in `Bridge.execute`, VERSION)
- rhize-ops/scripts/install_bridge.py (desktop_json, desktop_running, mirror_desktop, activate warning, CLI flags, docstring)
- tests/rhize-ops/test_agent_bridge.py (repair tests, serverInfo version pin)
- tests/rhize-ops/test_install_bridge.py (mirror-desktop tests)
- rhize-ops/docs/agent-bridge.md (Claude Desktop entry subsection; summary repair note)
- .claude/plans/bridge-summary-repair-and-desktop-host-impact-map.md (this map)
Changed by the coordinator afterwards: rhize-ops/CHANGELOG.md, rhize-ops/.claude-plugin/plugin.json, rhize-ops/.codex-plugin/plugin.json, .claude-plugin/marketplace.json, CHANGELOG.md, README.md, docs/README.md.

## Planned additions and deletions
- Add `repair_summary(value, kind)` to agent_bridge.py; `execute` calls it before `validate_answer` and sets `summary_source` when it derived the summary.
- Add `desktop_json`, `desktop_running`, `desktop_entry`, `desktop_stale_note`, `mirror_desktop` and the `--mirror-desktop`/`--wait-for-quit`/`--reopen` options to install_bridge.py.
- No deletions.

## External and operational effects
- Callers of `job_status` may see one new optional key, `summary_source`. `answer.json` and `output_hash` reflect the repaired answer as stored.
- Running `--mirror-desktop` on the owner's machine rewrites Desktop's config (with a backup); Desktop reads it only at launch. Nothing runs automatically; installing a release still needs a fresh session.

## Acceptance tests
- Blank summary + findings -> completed, derived summary, `summary_source`; long message truncated with ellipsis; blank summary without findings, with blank first message, or in a task answer with changes -> same failure reason; non-blank summary -> no `summary_source`.
- Installer: no Desktop entry -> no-op; already equal -> no-op; running without wait -> error, file untouched; exits during wait -> written; success changes only command/args, keeps env and other servers, backup is mode 600; verification mismatch restores; dry run writes nothing; activate prints stale warning and returns 0; flag misuse rejected.
- `pytest tests/rhize-ops tests/config-lint` stays green.

## Explicitly unaffected paths
- rhize-ops/scripts/worker_confinement probe script and its attestation format; tests/rhize-ops/test_worker_confinement.py (run, not edited).
- Claude/Codex/Muse host update logic in `activate()` apart from the trailing warning; rollback.
- All other plugins.

## Unknowns and confidence
- Desktop's process name is assumed to be `Claude` (pgrep -x); confirmed only by the brief, not testable here (Linux container). High confidence in the bridge change; medium-high for the Desktop mirror since it is exercised only through monkeypatched process checks.

## Implementation order
1. agent_bridge.py repair helper + caller + VERSION, then its tests.
2. install_bridge.py Desktop helpers, mirror mode, activate warning, CLI, then its tests.
3. Docs.
4. Run the targeted and full test suites, then the gate reconcile.

## Addendum after the Codex design review (2026-12-09)
- `SYSTEM` gains one sentence asking for a non-empty one-sentence summary. This changes `SYSTEM_INSPECT` and so `policy_hash`: both attestations must be regenerated after install. The pinned default-path hashes in `tests/rhize-ops/test_agent_bridge.py` are updated on purpose.
- `--reopen` acts only when the run saw Desktop running and it is still closed; the write aborts on config drift.
