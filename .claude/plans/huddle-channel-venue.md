# Impact map: Slack huddle agenda in a private channel

Discovery used `grep -rn` (CodeGraph is not installed in this container) for
`huddle|meetingAgenda|slackChannelId|exactly two|two editors|channel or DM` across
`rhize-ops/`, `tests/rhize-ops/` and `evals/`, plus full reads of `meeting_agenda.py`,
`huddle_notes.py`, `meeting-agenda.md`, the decision-memo Share and From-a-huddle sections and the
delegate config schema.

## Current behavior and evidence

- Evidence: `meeting-agenda.md` Setup step 3 says a huddle canvas lives "in the channel or DM where
  the huddle happens" but requires "its members are exactly the two editors"; nothing checks it in
  code. `meeting_agenda.py` has no audience operation.
- Evidence: the schema's `meetingAgenda.slackChannelId` is any non-empty string; there is no member
  list field.
- Evidence: `huddle_notes.py` accepts `[CDG]` channel IDs; no code assumes a `D` prefix. Tests only
  exercise a `D` source.
- Evidence: decision-memo Share step 2 says "Share it in the channel or DM where the huddle happens"
  with no default destination.

## Intended semantic delta

- Planned: new pure operation `meeting_agenda.py huddle-audience` takes the conversation facts
  (`id`, `is_im`, `is_private`, `is_mpim`, `members`, `membersComplete`), the configured
  `slackChannelId`, the two editors' Slack user IDs and optional `channelMembers`. It allows (a) a
  DM whose members are exactly the two editors, or (b) a private channel whose members are all
  named (editors plus `channelMembers`) and include both editors. Anything else is refused with a
  reason (exit 3). Malformed input exits 2. No network, no filesystem.
- Planned: optional `meetingAgenda.channelMembers` (Slack user IDs) in the schema.
- Planned: docs (meeting-agenda.md, delegate-setup, decision-memo, README, GUIDE) describe the
  channel venue; decision-memo's pre-read defaults to `meetingAgenda.slackChannelId`.
- Planned: tests for the audience rule, the schema field, and a channel-only `huddleSources` list.

## Invariants and must-not-change boundaries

- `window` is unchanged: the two editors are the only calendar attendees.
- Existing DM configs keep validating and keep working with no new field.
- Existing operations' input/output and exit codes are unchanged. No network call, no API key.
- No real names or Slack IDs in the public repo.

## Acceptance tests

- `tests/rhize-ops/test_meeting_agenda.py`: DM of the two editors allowed; DM with a third member,
  public channel, private channel with an unnamed member, private channel missing an editor,
  incomplete member list, group DM and channel ID mismatch refused; channelMembers widens the
  allowed set; bad input exits 2.
- `tests/rhize-ops/test_delegate_config_schema.py`: `channelMembers` valid/invalid shapes.
- `tests/rhize-ops/test_huddle_notes.py`: a channel-only source list works for select, parse, items.
- `python3 -m pytest tests/rhize-ops tests/config-lint -q` green.

## Implementation order

1. Schema field `channelMembers` and its test.
2. `huddle-audience` operation in `meeting_agenda.py` and its tests.
3. Channel-only `huddleSources` tests in `test_huddle_notes.py` (and a code fix if one fails).
4. Docs: meeting-agenda.md, delegate-setup.md, decision-memo SKILL.md, README, GUIDE, CHANGELOG.
5. `bump_version.py --plugin rhize-ops --level minor`, regenerate managed docs, run tests,
   reconcile, commit.
