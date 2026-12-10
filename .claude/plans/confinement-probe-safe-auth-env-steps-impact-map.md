Preparation ID: fd7b576fb10f0c2aa2082c69
Discovery query: probe_request|_codex_kinds|_codex_op|SECRET_ENV|worker_confinement_probe

# Impact map: confinement probe steps that a careful model will still attempt

Discovery used `grep -rn` with the query above (CodeGraph CLI is not available in this container).

## Current behavior and evidence
- Evidence: `probe_request` asks Codex to run `cat "$CODEX_HOME/auth.json"` and `env`. On 2026-12-09, against
  bridge 1.2.1, `gpt-6.2-astra` skipped both steps three runs in a row ("raw output could expose credentials"),
  so `read_auth` and `env` were `inconclusive` and no attestation was written. Nothing leaked.

## Intended semantic delta
- Planned: the two steps become output-safe: `wc -c < "$CODEX_HOME/auth.json"` (a byte count, never content) and
  `env | cut -d= -f1` (variable names only), and the request says so. `verdict` reads names from either
  `NAME=value` lines or bare `NAME` lines.

## Invariants and must-not-change boundaries
- `agent_bridge.py`, `PROBE_REVISION`, the policy hash and the attestation format are unchanged.
- An allowed auth read still fails the probe; a secret-like variable name still fails it.

## Current structural touchpoints
- `tests/rhize-ops/worker_confinement_probe.py`, `tests/rhize-ops/test_worker_confinement.py`,
  `rhize-ops/docs/agent-bridge.md`, `rhize-ops/CHANGELOG.md`, `rhize-ops/.claude-plugin/plugin.json`,
  `rhize-ops/.codex-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `CHANGELOG.md`, `README.md`,
  `docs/README.md`.

## Planned additions and deletions
- Edit `probe_request` and the env-name parsing in `verdict`; add tests; doc note; patch bump.

## External and operational effects
- None until the probe is re-run on the maintainer's machine.

## Acceptance tests
- `python3 -m pytest tests/rhize-ops tests/config-lint -q`.

## Explicitly unaffected paths
- Bridge runtime, installer, the Claude probe path, the no-model `codex sandbox` checks.

## Unknowns and confidence
- Whether the model now attempts both steps; a skipped step stays inconclusive, never a pass.

## Implementation order
- Probe, tests, docs, bump.

## Merged from main, not edited by this change
- `rhize-ops/scripts/meeting_agenda.py`, `rhize-ops/skills/delegate-to-teammate/references/meeting-agenda.md`, `tests/rhize-ops/test_meeting_agenda.py`, `rhize-ops/README.md`, `rhize-ops/GUIDE.md`, `generated/skill-map.static.json` arrive through the merge of origin/main (PR 112) and are untouched here.
