# Context doctor operations

The doctor is a Python 3.9+ executable. A model may add diagnosis after the authoritative
output; all measurements, arithmetic, coverage, and rendering belong to code. It never
performs repairs. `HOME` or `--home` supplies the data root; `--state-dir` can override
the derived evidence directory. `--rtk-bin` (or `RHIZE_RTK_BIN`) supplies the absolute RTK
executable when it is not in the declared home tool directories. Run `scripts/context_doctor.py --help` for its entrypoints.

## What a result proves

Each probe returns `OK`, `WARNING`, `PROBLEM`, or `NOT_RUN` with run/probe/config identities and
measurement times. A completed measurement can establish a problem. Launch failures,
timeouts, blocked credentials, invalid output, and unsupported interfaces leave coverage
incomplete. “Problems detected; coverage incomplete” is deliberately possible.

Headroom uses the installed CLI and pipx environment, compares 260 synthetic rows
against the exact lossless table, and starts a bounded offline stdio MCP process
to list compression and retrieval tools. Discovery verifies the server independently
of client registration. The routing check inspects ANTHROPIC_BASE_URL in the process
and Claude settings for the home, current repository, sibling projects and clients.
It flags loopback port 8787. An idle port is expected.

The harvest check reads the most recent weekday slot at 18:00 America/New_York.
It verifies the daily lifecycle append flag and its Headroom phase observation.
Holds with zero failures produce a warning. An unexplained partial phase leaves coverage incomplete. A failed phase or
recorded failures produce a problem. Missing confirmation leaves coverage incomplete.
The paused weekly learning sweep has no role in this check.

The remaining required checks cover RTK executable availability,
claude-mem capture persistence, CodeGraph currency, and credential-expiry metadata.
Availability does not establish compression benefit or recall quality. Capture uses
read-only SQLite counts/event times against session activity. Quiet windows are `NOT_RUN`;
stale telemetry is not described as a continuously failing writer. Access-token expiry
is not the lifetime of a refreshable login; unknown refresh expiry remains unknown.
The provider fixes the sign-in lifetime from the moment of sign-in, and it cannot be
extended locally. A sign-in that ends within eight days is `OK / refresh_expiry_soon`,
shown in the report but not sent as a failed check-in. A sign-in that has ended is
`PROBLEM / refresh_credential_expired`; recovery is the supported sign-in on the host.

Optional OpenWolf, memory-adapter, and host harness lanes remain explicit omissions.
Their owner/review date is declared in `scripts/context-doctor.config.json`. An expired
review makes configuration invalid until reviewed. Never demote a required probe to hide
a failure. Review config for other repositories: this pilot expects an existing CodeGraph
index and never initializes one.

The [November 12 coverage review](context-doctor-review-2026-11-12.md) retains these
three explicit omissions through February 15, 2027, and records the sign-in expiry
change above. It supersedes the [October 15 review](context-doctor-review-2026-10-15.md).
The capture freshness limit remains 24 hours. A recovered capture writer may retain its last
quota-error metadata; current failures and persisted capture evidence determine
health, rather than the mere presence of a historical error.

Active observer authentication failure is `PROBLEM / capture_auth_invalid`, with
`recovery=reauthenticate_claude_code`. Use the supported sign-in flow in the normal
host; the doctor never refreshes credentials. An active preventive `quota_guard` with a
structured limit guard and future reset produces `WARNING / capture_quota_guard`,
including after the shorter retry timer expires. After reset the first session
in the measurement window starts the 24-hour capture deadline. No session or
pending evidence is `NOT_RUN`. Missing persistence after the deadline is a
problem. A new observation is subject to normal freshness checks. Warnings alone
allow a successful monitor check-in. An unexpired ordinary quota cooldown is
`PROBLEM / capture_quota_paused`, with `recovery=wait_for_quota_recovery`. Preserve
quota guards and buffered work. Authentication failure takes priority when both
are recorded. Raw provider messages, actions, URLs and request identifiers are
excluded. Cooldowns are checked by timestamps rather than a persistent active flag.
Historical auth errors with zero failures or a newer success do not imply a new
auth failure; unknown errors still retain the generic unhealthy result.

## Durable evidence

Each attempt has a private directory in `~/.claude/context-manager/doctor/v1/`:

- `started.json`: attempt recorded before probes/config validation.
- `report.json`: immutable completed assessment, with source/config digests, scope,
  ordered evidence, calculated headline, and baseline identity/digest.
- `delivery.json`: monitor transport outcomes, separate from assessment health.
- `failure.json`: runner contract failure without raw exception text.

Runner contract failures retain `delivery.json` with both monitor attempts even
when no report can be generated. A failed start delivery remains exit 2 even if
completion delivery is accepted. Normal console output includes both transport
phases and their fixed failure codes. A Keychain lookup that exits 44 reports
`monitor_credential_missing`: no item has the configured name, so it was renamed or
deleted, and the fix is the `keychain_service` name in the monitor config. Exit 36
(`monitor_credential_interaction_not_allowed`: the Keychain could not ask for access in this
session, so unlock it or allow the tool once from an interactive session), 51 or 128 (`monitor_credential_denied`) and a lookup
timeout (`monitor_credential_timeout`) prove only that access was unavailable in that
execution context, not that the credential was deleted or expired; any other exit
keeps `monitor_credential_unavailable`. The failed result and the console line name the
configured service (`reason service`), never a value. A transport failure after a
successful lookup stays `monitor_delivery_failed`. Check the approved host context
before repairing authentication; do not alter ACLs or fall back to a different secret
to make monitoring pass.

Directories use 0700 and files 0600 with atomic replacement. A killed runner leaves
started evidence without completion. A completed assessment can report problems.
Only compatible validated reports predating the new start supply a baseline. Rendering
rechecks the baseline and recomputes the delta, refusing altered or absent history.
Historical model-authored JSON in the parent directory is excluded.

Schema/hashes defend against accidental corruption and stale substitution. They cannot
defend against an actor allowed to rewrite both code and all local evidence.
`watch --state-dir PATH --repo REPO --config CONFIG --max-age-hours 192` checks local
completion/freshness in the expected scope/config. It cannot detect this Mac being down;
the external monitor owns that control.

## Independent monitor

The scheduler supplies `--monitor-config`, a private JSON file. It may hold the Sentry
check-in keys, the n8n heartbeat setting, or both. Both sinks are attempted independently: a
failure or an exception in one never prevents the other. No secret belongs in config, source
or evidence.

| `monitor.json` | Meaning |
|---|---|
| `{"organization", "monitor_slug", "environment", "keychain_service"}` | Sentry only (unchanged). |
| `{"heartbeat": {"mode": "advisory"}}` | n8n heartbeat only; failures are visible, never exit 2. |
| `{"heartbeat": {"mode": "required"}}` | n8n heartbeat only; a failed heartbeat is exit 2. |
| the four Sentry keys plus `"heartbeat": {...}` | Both sinks. |

Any other shape is invalid configuration and fails with `monitor_delivery_failed`, as before:
an unknown key, only some of the four Sentry keys, an empty object, an extra key inside
`heartbeat`, or a mode other than `advisory` or `required`.

### Sentry check-in

The service named by `keychain_service` holds the Sentry DSN in Keychain. Only a random
check-in ID, monitor slug, status, and environment leave the host in a check-in envelope;
no report, source content, file path, or token does. `accepted` means HTTP acceptance only:
transport evidence, not proof of Slack delivery.

### n8n heartbeat

The heartbeat identity is fixed in code: endpoint
`https://n8n.rhize.dev/webhook/monitor-heartbeat`, producer `rhize-routines`, monitor
`weekly-context-doctor`. The signing secret lives only in the login Keychain item
`claude-code:MONITOR_HEARTBEAT_SECRET` (read with `/usr/bin/security find-generic-password -s
<service> -w`, 3 s timeout), never in a file. It must be exactly 64 lowercase hex characters
after the trailing newline is removed; it is used as the HMAC key in that text form.

Each event is one `POST` with `Content-Type: application/json`, `X-Monitor-Producer`,
`X-Monitor-Timestamp` (unix seconds) and `X-Monitor-Signature: v1=<HMAC-SHA256 hex of
"<producer>.<timestamp>.<raw body>">`. The body is exactly
`{"monitor","runId","status","scheduledAt"}`: `runId` is the doctor's run id, `status` is
`start`, `ok` or `error`.

`scheduledAt` is the latest Thursday 08:00 America/New_York occurrence at or before the start,
in UTC with a trailing `Z`. It is decided once at the start and reused by the finish of the same
run id. The decision can also be "send nothing":

- `heartbeat_early_run`: the next occurrence is at most 30 minutes ahead. The run is never
  mapped to the previous week and never waits.
- `heartbeat_catchup_expired`: the occurrence is 168 hours old or older (the intake refuses to
  create a run at or before its 168-hour catch-up window; the week across the fall clock
  change is 169 hours long).
- `heartbeat_no_start`: a finish without a start in the same process.

When the start sent nothing, the finish reports the same reason and sends nothing.

Transport refuses redirects, keeps default TLS verification, uses a 5 s timeout and reads at
most 4096 response bytes. Only HTTP 202 with JSON `ok: true` and `outcome` `recorded`,
`duplicate` or `stale` is accepted; the outcome word is kept. A 503, a network error or a
timeout gets one retry after 2 s with the same body and a new timestamp and signature. A 400,
401 or any other status is never retried.

### Results and reason codes

`check_in` returns `{'status', 'reason'?, 'sinks': {'sentry': {...}, 'heartbeat': {...}}}`.
Each sink has `status` `accepted`, `failed`, `skipped` or `disabled` (not configured), and may
carry `reason`, `outcome` (heartbeat), `mode` (heartbeat) and `service` (a Sentry Keychain
failure, also copied to the top level when that failure decides it). The top-level status is:

- `failed` when the Sentry sink failed, or a `required` heartbeat failed. This makes the run
  exit 2.
- `degraded` when nothing counted as failed but a configured heartbeat did not deliver: an
  `advisory` heartbeat failure, or a heartbeat `skipped` for `heartbeat_early_run` or
  `heartbeat_catchup_expired`. Skips are not delivery failures, also in `required` mode, but
  they stay visible.
- `accepted` otherwise. A Sentry-only config gives the same top-level status and reasons as
  before.

| Reason | Sink | Meaning |
|---|---|---|
| `monitor_credential_missing` | Sentry | `security` exit 44: no item has the configured name. |
| `monitor_credential_interaction_not_allowed` | Sentry | Exit 36: Keychain could not ask for access in this session. |
| `monitor_credential_denied` | Sentry | Exit 51 or 128. |
| `monitor_credential_timeout` | Sentry | The DSN lookup timed out. |
| `monitor_credential_unavailable` | Sentry | Any other non-zero exit of the DSN lookup. |
| `monitor_delivery_failed` | Sentry / config | Invalid config or status, invalid DSN, or delivery failure. |
| `heartbeat_credential_unavailable` | heartbeat | Keychain refused or timed out. |
| `heartbeat_credential_invalid` | heartbeat | The secret is not 64 lowercase hex characters. |
| `heartbeat_rejected_400` | heartbeat | Intake refused the event (not retried). |
| `heartbeat_unauthorized` | heartbeat | Intake answered 401 (not retried). |
| `heartbeat_unavailable` | heartbeat | 503 twice. |
| `heartbeat_redirect_refused` | heartbeat | A 3xx answer; redirects are never followed. |
| `heartbeat_bad_response` | heartbeat | Another status, an oversized or malformed body, or `ok` not true. |
| `heartbeat_delivery_failed` | heartbeat | Network error or timeout twice, or an unexpected fault. |
| `heartbeat_no_start` | heartbeat | Finish without a start; counts as a failure. |
| `heartbeat_early_run`, `heartbeat_catchup_expired` | heartbeat | Skipped; never a failure. |

The console prints `Monitor HTTP <phase>: <status> (<reason>)` (`(<reason> <service>)` for a
Sentry Keychain failure) and then one line per configured sink, for example `Monitor HTTP
completion heartbeat: failed [advisory] (heartbeat_unavailable)`. `delivery.json` stores the same fixed codes and outcome words.

### Rollout and rollback

1. Add `"heartbeat": {"mode": "advisory"}` next to the existing Sentry keys. Both sinks run;
   a heartbeat failure is visible without failing the run. Confirm in n8n that start and finish
   are recorded for the Thursday occurrence.
2. Enable the `weekly-context-doctor` heartbeat monitor in n8n, then switch to
   `"mode": "required"` and disable the Sentry cron monitor. Remove the four Sentry keys only
   once the Sentry monitor is no longer wanted.
3. Rollback: remove the `heartbeat` key (Sentry only, behavior as before), or set it back to
   `advisory`. Re-enable the Sentry cron monitor first if it was disabled.

Pilot: Thursday 08:00 America/New_York; 24-hour missed-start grace; 10-minute maximum
runtime; first-failure/first-recovery thresholds. Sentry and n8n are outside the Mac and Claude
scheduler. Missing launch produces no check-in; a killed run remains `in_progress`;
problematic/incomplete mandatory coverage sends `error`; successful mandatory measurements
send `ok`. Optional omissions remain in the report. Alert routing is separate from code.

The user selected `#automation-alerts`. Sentry must have access to that private channel.
Read back configuration and matching check-in identities; verify actual Slack delivery and
recovery before describing the external path as operational. A same-host heartbeat is not
an independent monitor.

## Procedural memory

Package actual source, imported helpers, config, and verification tests together under
the registry artifact's `scripts/`. Never register a wrapper importing mutable source
outside the artifact's digest boundary. The scheduler verifies an explicit release hash
manifest before executing a private copy of those exact bytes. Report validation remains
necessary even when a registry runner reports invocation success.

A self-contained draft bundle prepared during this rollout passed the provenance schema,
static root/secret scans and its bundled failure suite. It is outside the registry and
retains `trust=unreviewed`, `health=unverified`; direct smoke success is not registry admission.

Admission uses the procedural-memory launcher and retains trust/health gates. Promotion
currently performs a Gemini description embedding and registry commit/index operation;
it is not a free read-only action. Promotion alone does not verify health. Durable approval
of an unreviewed artifact requires an explicit user decision. Never automatically add
`--approve-unreviewed` or `--allow-unverified`. Refused/never-started registry execution
must still be visible to the external monitor.

## Verification

From the marketplace root, run
`python3 -m unittest discover -s tests/rhize-context-manager -p test_context_doctor.py`.
Also use `/usr/bin/python3` on macOS: it is the scheduler's minimum runtime. Tests use
private fixtures without live credentials/providers. They inject malformed output/times,
replays, missing executables, auth blocks, timeouts, parent death, invalid configuration,
false deltas, wrong scope, unsafe URLs, and monitoring failures.

Live capture verification is separate: initialize one synthetic session through normal
claude-mem capture; use an event its actual tool filter permits; trace the unique marker
through observation persistence and the normal retrieval API. A skipped event is not a
passed canary. Never insert rows directly or close an upstream issue on a port check.

No live model A/B benchmark has run for this pilot. Failure injection proves deterministic
contracts, not improved model compliance or measured token savings.
