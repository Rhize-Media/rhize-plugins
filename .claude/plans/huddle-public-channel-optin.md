# Impact map: per-recipient opt-in for a public huddle channel

Discovery used `grep -rn` with the query passed to `refactor_gate.py prepare` (CodeGraph is not
installed in this cloud container). Consumer read (read-only): claude-routines
`scheduled/codex/huddle-agenda-refresh/dry_run.py` (matching change in its own branch).

## Current behavior
- `rhize-ops/scripts/meeting_agenda.py` `huddle_audience` refuses a public channel with reason
  `public-channel` (exit 3). Allowed kinds are `dm` and `private-channel`.
- `delegate.config.schema.json` `meetingAgenda` has no public-channel option (additionalProperties false).

## Intended semantic delta
- New optional boolean `meetingAgenda.allowPublicChannel` (absent = false). `huddle-audience` stdin
  gains an optional `allowPublicChannel` key.
- When true and the conversation is a public channel (not IM, not MPIM, `is_private` false): allowed
  with `{"allowed": true, "kind": "public-channel", "channelId", "members", "warning"}`, provided both
  editors are members (otherwise `editor-not-member`, exit 3). No named-member check for a public
  channel. `channel-mismatch`, `membership-incomplete` and `privacy-unknown` still apply first.
- When false/absent: unchanged. When true but the venue is a DM, group DM or private channel: no effect.
- A non-boolean `allowPublicChannel` is a schema error and exits 2 in the helper.

## Invariants
- DM, group DM and private-channel decisions byte-identical to before. Exit codes 0/2/3 unchanged.
- The ID prefix is never used. No network, no file access added.
- Setup never offers the flag by default; decision-memo shows the warning before the user confirms.

## Acceptance tests
- tests/rhize-ops/test_meeting_agenda.py: public allowed with flag (kind, warning), editor missing
  refused, flag false/absent refused (existing), flag no effect on DM/private/group DM, non-boolean exit 2.
- tests/rhize-ops/test_delegate_config_schema.py: boolean valid, non-boolean invalid.
- `python3 -m pytest tests/rhize-ops tests/config-lint -q`; `python3 scripts/bump_version.py --check`.

## Implementation order
1. Helper + tests. 2. Schema + schema test. 3. Rule text, setup, decision-memo, README/GUIDE, CHANGELOG bullet. 4. bump_version.py --plugin rhize-ops --level minor; regenerate managed docs. 5. reconcile, commit.

## Paths
rhize-ops/scripts/meeting_agenda.py, rhize-ops/skills/delegate-to-teammate/references/{meeting-agenda.md,
delegate.config.schema.json}, rhize-ops/commands/delegate-setup.md, rhize-ops/skills/decision-memo/SKILL.md,
rhize-ops/{README.md,GUIDE.md,CHANGELOG.md}, version files via bump_version.py, managed docs,
tests/rhize-ops/{test_meeting_agenda.py,test_delegate_config_schema.py}.
