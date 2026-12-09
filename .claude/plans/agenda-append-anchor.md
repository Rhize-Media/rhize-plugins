# Impact map: agenda canvas appends land below older rows

Discovery used `grep -rn` with the query passed to `refactor_gate.py prepare` (CodeGraph is not
installed in this cloud container). Consumer read (read-only): claude-routines
`scheduled/codex/huddle-agenda-refresh/refresh.py`.

## Current behavior
- `rhize-ops/scripts/meeting_agenda.py` `canvas_update` appends new rows to an existing section with
  `{"edit_type": "append", "section_id": <section heading block>}`. On a real canvas that inserts a new
  list block directly after the heading, so new rows land ABOVE older rows of the same section.
- A row key counts as present if it appears anywhere in the canvas (`present`), regardless of which
  heading it sits under. A section is located by `locate`: exactly one mapping block containing the
  marker, otherwise exit 2.
- A new section for an existing meeting is appended after the meeting heading block, so it lands
  directly under the meeting heading, above older sections of that meeting.
- `canvas-verify` returns `{verified, duplicated, missing}` by whole-canvas key count. `refresh.py`
  reads `missing` and `duplicated` and builds `{k: len(v) for k, v in verify.items()}` into
  `summary.json`, so every verify field must be sized and adding a field changes that summary.

## Intended semantic delta
- Slack canvas path only: a section is the block range from its marked heading (exactly one heading
  line carries the marker; zero is absent, more than one is refused with exit 2) to the next heading
  of the same or higher level, in `section_id_mapping` order. New rows are appended after the LAST
  block of that range (a person's unmarked bullet or text included; the heading itself when empty).
- Keys are matched inside the section range. A key the plan would add that is present elsewhere in
  the canvas (under a different heading, or with no section yet) is not added and not moved; it is
  reported in a new plan field `misplaced: [{key, group}]`.
- The plan gains `placements: {rowKey: sectionKey}` for its written keys. `canvas-verify` accepts an
  optional `placements`; when given, a key found exactly once but outside its expected section range
  is reported in a new `misplaced` list (and not in `verified`). Without `placements` the output is
  byte-identical to before (no `misplaced` field), so `refresh.py` is unaffected.
- New section under an existing meeting: unchanged (anchor stays the meeting heading). Reported.

## Invariants
- Google Docs output (`docs_update`) unchanged. Keys, marker format and the edit types
  (`append`/`prepend`) unchanged; plans never replace or delete.
- Existing block ids and text are never touched; nothing moves.
- Existing plan fields (`operations`, `keys`, `sections`, `conflicts`, `warnings`, `status`) and verify
  fields (`verified`, `duplicated`, `missing`) keep their names and meaning for current callers.
- A rerun after a write is a no-op.

## Acceptance tests
- `tests/rhize-ops/test_meeting_agenda.py`: anchor is the last list block of a section with rows; a
  human unmarked bullet block after the rows is the anchor; two adjacent list blocks (keys found in
  either); empty section anchors on the heading; duplicate marked headings exit 2; a key already under
  another heading is flagged in `misplaced` and not re-added; the simulator `apply` inserts a new block
  directly after the anchor and splits content into one block per paragraph; ORDER within a section
  (older rows first) asserted after apply; verify with `placements` reports `misplaced` distinctly and
  without `placements` keeps the old exact output.
- `python3 -m pytest tests/rhize-ops -q`, `python3 -m pytest tests/config-lint -q`.

## Implementation order
1. Impact map and gate prepare. 2. Simulator and new tests. 3. Section range, anchor, misplaced flag
and verify placements in `meeting_agenda.py`. 4. Docs (README, GUIDE, meeting-agenda reference).
5. Version bump, skill map, validators, full test runs, gate reconcile, commit.

## Changed paths
- `rhize-ops/scripts/meeting_agenda.py`
- `tests/rhize-ops/test_meeting_agenda.py`
- `rhize-ops/README.md`, `rhize-ops/GUIDE.md`,
  `rhize-ops/skills/delegate-to-teammate/references/meeting-agenda.md`
- Version bump (0.43.0 to 0.43.1, marketplace 2.138.1) through `bump_version.py`: `CHANGELOG.md`,
  `rhize-ops/CHANGELOG.md` (plus the hand-written entry), `rhize-ops/.claude-plugin/plugin.json`,
  `rhize-ops/.codex-plugin/plugin.json`, `.claude-plugin/marketplace.json`.
- Regenerated skill map and docs: `generated/skill-map.static.json`, `README.md`, `docs/README.md`.
- `.claude/plans/agenda-append-anchor.md`
