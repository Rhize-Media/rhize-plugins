Preparation ID: bd430a735745a7018942b70c
Discovery query: _codex_rollout_ops|_text\(|worker_confinement_probe

# Impact map: confinement probe reads a Codex exec result recorded as a JSON object line

Discovery used `grep -rn` with the query above (CodeGraph CLI is not available in this container).

## Current behavior and evidence
- Evidence: `_codex_rollout_ops` joins list-shaped outputs with `_text`. On 2026-12-11 the probe from main
  (6694772) against bridge script 1.2.1 and Codex `gpt-6.2-astra` was inconclusive twice with
  `env: no variable names in the output`: the rollout's second output block is one JSON object line
  (`{"chunk_id":…,"exit_code":0,"output":"…"}`) whose `output` string holds the command's stdout with escaped
  newlines, so no variable name starts a line. All other checks passed.

## Intended semantic delta
- Planned: after building an output's text, any line that parses as a JSON object with a string `output` has that
  string appended on new lines, so line-anchored checks (refusals, env names) see the real stdout.

## Invariants and must-not-change boundaries
- `agent_bridge.py`, `PROBE_REVISION`, the policy hash, the attestation format and `probe_request` are unchanged.
- The original text is kept; decoding only appends. A secret-like name still fails; no names stays inconclusive.

## Current structural touchpoints
- `tests/rhize-ops/worker_confinement_probe.py`, `tests/rhize-ops/test_worker_confinement.py`,
  `rhize-ops/docs/agent-bridge.md`, `rhize-ops/CHANGELOG.md`, `rhize-ops/.claude-plugin/plugin.json`,
  `rhize-ops/.codex-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `CHANGELOG.md`, `README.md`,
  `docs/README.md`, `generated/skill-map.static.json`, `generated/SKILL-CATALOG.md`.

## Planned additions and deletions
- Edit `_codex_rollout_ops`; add one test; doc note; patch bump.

## External and operational effects
- None until the probe is re-run on the maintainer's machine.

## Acceptance tests
- `python3 -m pytest tests/rhize-ops tests/config-lint -q`.

## Explicitly unaffected paths
- Bridge runtime, installer, the Claude probe path, the no-model `codex sandbox` checks, the JSON-stream path.

## Unknowns and confidence
- A scratch copy with this change passed the live probe (19 checks) on 2026-12-11; high confidence.

## Implementation order
- Probe, test, docs, bump.
