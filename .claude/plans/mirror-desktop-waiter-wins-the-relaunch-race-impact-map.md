Preparation ID: 886693cbebf33cc223bf7e8f
Discovery query: mirror_desktop|desktop_running|wait_for_quit|reopen_desktop

# Impact map: the --mirror-desktop waiter wins the race against a Desktop relaunch

Discovery used `grep -rn` with the query above (CodeGraph CLI is not available in this container).

## Current behavior and evidence
- Evidence: with `--wait-for-quit`, `mirror_desktop` polls every 2 s, then sleeps 2 s, runs the handshake probe,
  makes the backup and only then re-checks and writes: about 4 s after the quit. On 2026-12-10 and 2026-12-15
  Desktop was back within about 4 s (an update relaunch), so the run ended with "Claude Desktop started again or
  its config changed; nothing written" and exited. Only launch-time preference keys had changed in the file.

## Intended semantic delta
- Planned, wait mode only (`--wait-for-quit` > 0 and Desktop running at start): the handshake probe runs before
  the wait; polling is 0.5 s; on a quit the entries are read fresh and the write happens at once; when Desktop is
  back first or the file changed, the run keeps waiting for the next quit until the deadline instead of exiting.
- Planned: after a write, if Desktop is already running again and this run did not reopen it, the run keeps
  watching until the deadline and repeats the write at a later quit if the entry was reverted.

## Invariants and must-not-change boundaries
- Never write while Desktop runs. Only the `rhize-bridge` entry's command and args change. Backup before write,
  atomic write, read-back verify with restore. `--reopen` only reopens an app this run saw running and that is
  still closed. Behaviour without `--wait-for-quit` and with `--dry-run` is unchanged. `agent_bridge.py`, the
  policy hash and the three-host install path are untouched.

## Current structural touchpoints
- `rhize-ops/scripts/install_bridge.py`, `tests/rhize-ops/test_install_bridge.py`, `rhize-ops/docs/agent-bridge.md`,
  `rhize-ops/CHANGELOG.md`, `rhize-ops/.claude-plugin/plugin.json`, `rhize-ops/.codex-plugin/plugin.json`,
  `.claude-plugin/marketplace.json`, `CHANGELOG.md`, `README.md`, `docs/README.md`.

## Planned additions and deletions
- Restructure `mirror_desktop` into a plan step and a guarded write step with a wait loop; tests; doc; patch bump.

## External and operational effects
- None until the waiter is restarted on the maintainer's machine from main.

## Acceptance tests
- `python3 -m pytest tests/rhize-ops tests/config-lint -q`.

## Explicitly unaffected paths
- `activate`, `--rollback`, the bridge runtime, the confinement probe.

## Unknowns and confidence
- Whether Desktop, relaunched within a second of the write, reads the new file; the keep-watching rule covers a
  revert. Medium-high confidence.

## Implementation order
- Installer, tests, docs, bump.
