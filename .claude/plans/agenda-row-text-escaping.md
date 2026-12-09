# Impact map: agenda canvas rows render external text literally

Discovery used `grep -rn` with the query passed to `refactor_gate.py prepare` (CodeGraph is not
installed in this cloud container).

## Current behavior and evidence
- `rhize-ops/scripts/meeting_agenda.py` `canvas_update.row_line` escapes `\`, `[` and `]` only in the
  link label of a row that has a `url`. A row with no `url`, and the meeting and section heading labels,
  are written unescaped. A Jira title or discussion item holding `*x*`, `_x_`, `` `x` ``, `~~x~~` or
  `2*3*4` therefore renders as formatting on a Slack canvas.
- `canvas_text` and `line` already reject non-printable text, so a row holding a newline exits 2;
  `jira_rows` and `huddle_notes.inert` collapse whitespace before that.
- Row identity, duplicate and conflict detection and `canvas-verify` count the marker key only
  (`tag_pattern`). The legacy visible tag pattern accepts the backslash-escaped `\[agenda:...\]`
  read-back form. No path compares row text.

## Intended semantic delta
- One escape function for canvas text: backslash before `\ [ ] * _ ` ~`, applied to every row label
  (with or without a URL) and to the label text of the meeting and section headings. The heading
  markup (`##`, `###`), the leading `- `, the emoji and the marker link `[·](url#agenda-<key>)` stay
  unescaped. Google Docs output is unchanged (Docs inserts text literally).

## Invariants and must-not-change boundaries
- Keys, marker format, operation shapes and anchoring are unchanged.
- A row already on the canvas in the older unescaped form is recognised by key: not re-added and not a
  conflict.
- `#agenda-` and `[agenda:` in external text are still rejected; a newline is still rejected.

## Acceptance tests
- New tests in `tests/rhize-ops/test_meeting_agenda.py`: each special character and combinations,
  `2*3*4`, a title with a newline (rejected on canvas, collapsed by `jira`), forged marker and heading
  text, round trip of planned escaped content against a simulated unescaped read-back (bullets `* `,
  backslash doubled) through `canvas` and `canvas-verify`, and an old unescaped row not duplicated.
- `python3 -m pytest tests/rhize-ops -q` and `python3 -m pytest tests/config-lint -q`.

## Explicitly unaffected paths
- `huddle_notes.py` and `agenda_jira.py`: they produce plain row text; escaping happens once, when the
  canvas plan renders it. `docs_update` (Google Docs) is unchanged.

## Unknowns and confidence
- Slack's handling of `\#` and other block-start escapes was not observed, so a leading `#`, `>` or
  `1.` in a row label is left as is (it sits after the helper's `- `). High confidence for the four
  observed characters.

## Implementation order
1. Impact map and gate prepare. 2. Tests that fail on main. 3. `canvas_escape` in `meeting_agenda.py`.
4. Docs. 5. Version bump, skill map, validators, full test runs, gate reconcile, commit.

## Changed paths
- `rhize-ops/scripts/meeting_agenda.py`
- `tests/rhize-ops/test_meeting_agenda.py`
- `rhize-ops/README.md`, `rhize-ops/GUIDE.md`,
  `rhize-ops/skills/delegate-to-teammate/references/meeting-agenda.md`
- Version bump files through `bump_version.py --plugin rhize-ops --level patch`:
  `rhize-ops/CHANGELOG.md`, `rhize-ops/.claude-plugin/plugin.json`, `rhize-ops/.codex-plugin/plugin.json`,
  `.claude-plugin/marketplace.json` and generated skill-map docs.
- `.claude/plans/agenda-row-text-escaping.md`
