# Impact map: context doctor gains a signed n8n heartbeat sink

Discovery: `grep -rn context_doctor_monitor` over the repository plus targeted reads of
`rhize-context-manager/scripts/context_doctor_monitor.py`, `context_doctor.py` `run()`,
`tests/rhize-context-manager/test_context_doctor.py` and the producer contract in rhize-infra
`docs/n8n-monitoring.md` ("Heartbeat HTTP contract (for producers)"). CodeGraph is not installed
in this cloud container.

## Current behavior and evidence
- `check_in(config_path, run_id, status)` sends one Sentry cron check-in. `monitor.json` must hold
  exactly `organization, monitor_slug, environment, keychain_service`. It returns
  `{'status': 'disabled'}` with no path, `accepted`, or `failed` with
  `monitor_credential_unavailable` / `monitor_delivery_failed`.
- `context_doctor.run()` calls it for `in_progress` and for `ok`/`error`, stores both results in
  `delivery.json`, prints `Monitor HTTP <phase>: <status> (<reason>)`, and exits 2 when either
  result has status `failed`.
- `source_digest()` hashes the three runtime scripts; `docs/release/astra-description-screening.json`
  records historical hashes only (no test reads it).

## Intended semantic delta
1. `monitor.json` may also (or only) hold `"heartbeat": {"mode": "advisory"|"required"}`.
2. A second sink in the same file posts a signed heartbeat to the fixed n8n intake for monitor
   `weekly-context-doctor`, producer `rhize-routines`, secret from Keychain
   `claude-code:MONITOR_HEARTBEAT_SECRET`, with `scheduledAt` = latest Thursday 08:00
   America/New_York occurrence (computed at start, reused at finish).
3. Result gains `sinks: {sentry, heartbeat}`; top-level status `accepted` / `degraded` / `failed`.
4. `run()` prints one extra line per sink and phase.

## Invariants and must-not-change boundaries
- Sentry-only config: same top-level `status` and `reason` codes as before.
- No path: `{'status': 'disabled'}`. Invalid config or status: `failed / monitor_delivery_failed`.
- Exit code: 2 when any phase result is `failed`, else 1 if unhealthy, else 0.
- Stdlib only, Python 3.9 syntax; no new runtime file (launcher copies five pinned files).
- No secret, response text or exception text in results, `delivery.json` or output.
- `validate_report` unchanged; report `monitor` field unchanged.

## Acceptance tests (all in test_context_doctor.py, offline, sleep patched)
Config matrix; signing vector; scheduledAt (spring, fall, 08:00:00, 07:45 early, 07:29 previous
week, 169 h fall week expired); transport outcomes and retry rules; secret shapes; sink
independence; advisory vs required; start/finish reuse; secret-free results; `run()` printing.

## Touchpoints
- rhize-context-manager/scripts/context_doctor_monitor.py (source)
- rhize-context-manager/scripts/context_doctor.py (printing only)
- tests/rhize-context-manager/test_context_doctor.py
- rhize-context-manager/docs/context-doctor.md, README.md, GUIDE.md, CHANGELOG.md
- version bump via scripts/bump_version.py (manifests, marketplace, managed docs)
