# Changelog — rhize-ops

## 0.24.0 — 2026-09-05

- Add a read-only Codex configuration/cache inventory export with explicit unresolved coverage.
- Preserve host-specific plugin keep rationale in prune reports; prevent Claude disable/snapshot advice for Codex rows.

Entries before 2026-09-03 live in [docs/release/CHANGELOG-history.md](../docs/release/CHANGELOG-history.md).

## [Unreleased]

### Added

- Add scheduled writer and consumer checks to ICM, including a same-content filename test and a live receipt readback.
- _2026-12-27_ version bump — 0.47.1 → 0.47.2 (patch); marketplace 2.149.0 → 2.149.1.
- _2026-12-22_ version bump — 0.47.0 → 0.47.1 (patch); marketplace 2.148.3 → 2.148.4.
- Replace the clipboard and literal-value Atlassian credential store commands in the README and the `jira_attach.py` hint with the interactive prompt form and its caveats (terminal only, never on the command line, 128-byte prompt limit, a stdin-based writer such as `kc-put` where installed for the token).
- _2026-12-18_ version bump — 0.46.0 → 0.47.0 (minor); marketplace 2.145.1 → 2.146.0.
- Fix macOS bridge cleanup masking an inspection limit after Git exits. Script 1.2.2 requires proof that the group is gone before accepting this case.
- Add ICM workflow design and decision checks for cross-model and teammate briefs.

- _2026-12-15_ version bump — 0.45.2 → 0.46.0 (minor); marketplace 2.143.0 → 2.144.0.
- _2026-12-15_ `decision-premortem`: a strengths section before the autopsy (stable S-IDs, each with labelled evidence and what must hold for it to matter, linked to a risk ID where a selected failure threatens it; the verdict names the strengths it rests on); loss tolerance and any existing baseline feed the feasibility check when money or time is committed (a measured zero is evidence; an unknown one gets priority among the three questions when it could change the decision); sources with a stake in a claim are labelled; the memo opens with a bottom line; a rerun or an update after answers revises the memo in place, keeps IDs stable and says in the bottom line what changed, and the owner's answers are recorded with their date and labelled like any other evidence. The five numbered headings, front matter and execution boundary are unchanged. Learned from running the skill twice on a real decision and revised after an independent second-model review; no model pass has been run on the new text.
- _2026-12-15_ version bump — 0.45.1 → 0.45.2 (patch); marketplace 2.142.0 → 2.142.1.
- _2026-12-15_ `install_bridge.py --mirror-desktop --wait-for-quit`: the handshake runs before the wait, the write follows within about a second of a quit (0.5 s polling, no settle sleep), a run that loses the race to a relaunching Claude Desktop keeps waiting for the next quit instead of exiting, and after a write it keeps watching when Desktop restarted by itself. Twice a waiting run wrote nothing because an app update relaunched Desktop about four seconds after it quit.
- _2026-12-11_ version bump — 0.45.0 → 0.45.1 (patch); marketplace 2.141.0 → 2.141.1.
- _2026-12-11_ confinement probe: a Codex exec result recorded as one JSON object line has its `output` string decoded and appended before the line-anchored checks, so the env step's variable names are seen (the probe was `inconclusive` with `env: no variable names in the output`).
- _2026-12-10_ version bump — 0.44.0 → 0.45.0 (minor); marketplace 2.139.0 → 2.140.0.
- _2026-12-10_ huddle agenda in a public channel, by opt-in only: new optional boolean `meetingAgenda.allowPublicChannel` (absent = false). When true and `slackChannelId` is a public channel, `meeting_agenda.py huddle-audience` (stdin key `allowPublicChannel`) allows it with `kind: "public-channel"` and a `warning` that any full workspace member can read the agenda canvas and memo pre-reads; both editors must still be members (`editor-not-member` otherwise), and no named-member check applies. Absent or false keeps the `public-channel` refusal; the flag has no effect on a DM, group DM or private channel; a non-boolean is a schema error (helper exit 2). Setup never offers it by default and documents it as an explicit choice with its trade-off; decision-memo shows the warning before the user confirms a public pre-read destination.
- _2026-12-10_ version bump — 0.43.2 → 0.44.0 (minor); marketplace 2.138.2 → 2.139.0.
- _2026-12-10_ huddle agenda in a private channel: for `venue: slack-huddle`, `meetingAgenda.slackChannelId` may be the DM between the two editors or a private channel whose members are all named in the config (the editors plus the new optional `meetingAgenda.channelMembers`). `meeting_agenda.py huddle-audience` decides this offline from the conversation's facts (exit 0 allowed, 3 refused with a reason, 2 malformed) and refuses a public channel, a group DM or an unnamed member. The `window` attendee rule is unchanged. decision-memo shares a huddle pre-read in `meetingAgenda.slackChannelId` by default; channel-only `memo.huddleSources` are covered by tests.
- _2026-12-09_ version bump — 0.43.1 → 0.43.2 (patch); marketplace 2.138.1 → 2.138.2.
- _2026-12-09_ version bump — 0.43.0 → 0.43.1 (patch); marketplace 2.138.0 → 2.138.1.
- _2026-12-09_ confinement probe: the Codex auth and env steps are output-safe (`wc -c < "$CODEX_HOME/auth.json"`, `env | cut -d= -f1`), because a careful model skipped the raw forms and left the probe inconclusive.
- _2026-12-09_ agenda canvas: new rows for a section that already exists are appended after the last block of that section (from its marked heading to the next heading of the same or higher level, in block order), so they land below older rows and below a person's own notes there; an empty section still gets them directly under its heading. Two headings carrying the same section key stop the plan. A row key already on the canvas under another heading is not added again or moved and is listed in the new plan field `misplaced`. The plan also returns `placements`; `canvas-verify` accepts them optionally and then lists keys found outside their section in a new `misplaced` field. Without `placements` the verify output is unchanged. A new section under an existing meeting heading is placed as before. Google Docs output is unchanged.
- _2026-12-09_ version bump — 0.42.2 → 0.43.0 (minor); marketplace 2.137.2 → 2.138.0.
- _2026-12-09_ rhize-bridge 1.2.1: a blank `summary` on an answer with findings is repaired from the first finding (`summary_source: "derived_from_finding"`) and the worker prompt asks for a one-sentence summary; the prompt change requires new confinement attestations. `install_bridge.py --mirror-desktop` (with `--wait-for-quit`, `--reopen`) copies the Claude Code entry into Claude Desktop's existing entry while Desktop is quit, and activation warns when that entry is stale.
- _2026-12-09_ version bump — 0.42.1 → 0.42.2 (patch); marketplace 2.137.1 → 2.137.2.
- _2026-12-09_ agenda canvas: `meeting_agenda.py canvas` escapes row and heading text (a backslash before `\`, `[`, `]`, `*`, `_`, `` ` `` and `~`, with or without a row link), so a Jira title, huddle note or discussion item shows literally on a Slack canvas and cannot add italic, bold, code or strikethrough. Heading markup, the row dash, emoji and the marker link are not escaped. Identity stays the marker key, so rows written before this change are still recognised and not added again, and an unescaped read-back verifies. Text with a line break is still rejected.
- _2026-12-09_ version bump — 0.42.0 → 0.42.1 (patch); marketplace 2.137.0 → 2.137.1.
- _2026-12-09_ confinement probe: a Codex tool call that combines several probe steps is `inconclusive` (`one_call_per_step`), never a false fail; the probe prompt asks for one call per step. Docs record the 0.42.0 install and the pin-bound live review.
- _2026-12-09_ version bump — 0.41.0 → 0.42.0 (minor); marketplace 2.136.1 → 2.137.0.
- _2026-12-07_ version bump — 0.40.1 → 0.41.0 (minor); marketplace 2.135.0 → 2.136.0.
- Add the `wave-loan-reconciliation` skill: a procedure for splitting existing Wave bank withdrawals into principal and interest from lender evidence. It persists a checkpoint before each save, reopens the saved transaction and its transfer counterpart to verify it, resumes safely after an interruption, and holds allocations the evidence does not support. Instructions and synthetic references only; no script, credential or accounting data. Its private evidence folder is listed under "Where your data lives".
- _2026-12-07_ version bump — 0.40.0 → 0.40.1 (patch); marketplace 2.134.3 → 2.134.4.
- Document every user-data folder in a "Where your data lives" section (README + GUIDE: path, override variable, contents, creating command, safe to delete) and declare the missing folders in `setup/manifest.json` artifacts. No runtime behavior changes.
- _2026-12-04_ version bump — 0.39.2 → 0.40.0 (minor); marketplace 2.133.11 → 2.134.0.
- rhize-bridge 1.2.0: `request_review` accepts `access: "inspect"`, which lets the reviewing worker read a detached, bridge-made copy of caller-selected repository paths and nothing else (Claude: `Read,Grep,Glob` under `--restricted`; Codex: shell under a read-only permission profile; no writes, network, MCP or web). It is off until a host entry gains `--inspect-root <dir>` and `tests/rhize-ops/worker_confinement_probe.py` has written a passing attestation for the exact CLI binary, launch policy and OS; otherwise jobs fail `confinement_unverified`. Results add `access`, `source.tree_hash`, omissions and an audited `activity` list; a tool call outside the copy fails the job. Task workers still have no tools, and no build or live-machine level is offered. `job_status` gains `wait_seconds` (0-30) and lists the origin's recent jobs when `job_id` is omitted; the four tool names are unchanged. `agent_bridge.py --prune --older-than-days N` removes old terminal job folders and keeps the rows. Submit no longer holds the SQLite write lock while it snapshots. Requests without `access` are unchanged byte for byte. The Codex launch policy is not yet verified against a live `codex exec` run; see `docs/agent-bridge.md`.
- Huddle action items on the agenda: `huddle_notes.py items` returns the unchecked lines of a huddle notes canvas's Action items checklist as inert, single-line rows (stable id from the canonical task text, mentions rendered as labels from the optional `memo.huddleSources[].participantLabels`, a link back to the huddle). `meeting_agenda.py canvas` accepts `sections` so one plan writes the Discussion and Jira sections under a single meeting heading. The agenda procedure now copies only unchecked action items from huddle notes since the previous occurrence; ticking a box in the notes keeps it off later agendas.
- _2026-12-04_ version bump — 0.39.1 → 0.39.2 (patch); marketplace 2.133.9 → 2.133.10.
- Removed private names and identifiers from docs.
- _2026-12-04_ version bump — 0.39.0 → 0.39.1 (patch); marketplace 2.133.2 → 2.133.3.
- Readable agenda canvas: a row or heading no longer ends with a visible `[agenda:<32 hex>]` code. `meeting_agenda.py canvas` now carries each key in the link of one small dot after the text (it needs the new `canvasUrl` input) and still recognises the older visible tags, so existing canvases keep working. Jira recap rows start with an emoji: ✅ completed, 🆕 created, and 🔧 after it for a Bug issue; `agenda_jira.py` also reads the issue type.
- `decision-memo` now triggers on any request that mentions a memo ("write", "draft", "save", "record", "update" or "share a memo", "memo the huddle"), except stress-testing a plan or memo (`decision-premortem`) and handing a memo to a teammate or editing a meeting agenda (`delegate-to-teammate`). A memo that decides nothing gets a one-line offer of a plain note first. The routing eval now matches `\bmemos?\b` with those exclusions and adds four broad-wording positives and three near-misses, and a new `configured-sources-only` quality contract.
- Add the `/rhize-ops:memo [write|share|record|huddle]` command, a thin alias that passes its arguments to the `decision-memo` skill.
- `decision-memo` huddle mode: find the newest Slack "Huddle AI notes" canvas from a configured source, list its decisions as quoted lines, and write or record memos only for the items the user picks; memos gain `source_huddle` and `source_item`. New stdlib helper `scripts/huddle_notes.py` (`select` filters search-result metadata by title, lookback and source before any canvas is opened; `parse` verifies an opened canvas and extracts its permalink, message timestamp, people and transcript file ID; channel match, exact participant set, or both). The delegate config schema adds an optional top-level `memo` block (`huddleSources`, `lookbackDays`), and `/rhize-ops:delegate-setup` offers to fill it.
- Pre-merge review hardening: `huddle_notes.py parse` takes the huddle's channel only from the "View huddle in channel" link (or, without that label, only when every permalink in the notes points to one channel) and accepts an optional `expectedChannelId`, so a message link quoted inside the notes can no longer pass the source check. `meeting_agenda.py canvas` rejects duplicate row ids and square brackets in a row URL, `canvas-verify` requires the `canvasId` and checks it against the read, and `canvas-lock` re-reads the lock before breaking it. A first meeting on a canvas is anchored to the canvas's last section, because Slack rejects an append with no section (found in the first live run).
- _2026-12-01_ version bump — 0.38.1 → 0.39.0 (minor); marketplace 2.132.0 → 2.133.0.
- Add the `decision-memo` skill: turn a brain dump into a one-page, one-decision memo (Story So Far, The Issue, The Risk, My Recommendation, Open Questions) with a stable `memo_id`, status and History; share it as the meeting pre-read (a Slack canvas for a Slack huddle, never a Google Doc), add one linked row to the shared meeting agenda, and record the outcome in a single Decision block. Adapted from an internal `wafm-memo` skill (see `skills/SOURCES.md`). Includes Codex `agents/openai.yaml` and routing and quality evals.
- Shared meeting agendas: setup asks where the meeting happens. A Slack huddle's agenda is a Slack canvas in the huddle's channel or DM with one named writer, and nothing is attached to its Calendar event. `scripts/meeting_agenda.py` gains `canvas` (plans append-only inserts with a visible `[agenda:<key>]` tag per row, using the same keys as the Docs path), `canvas-verify` (re-read check for verified, duplicated and missing rows) and `canvas-lock` (a local per-canvas lock file). The config schema adds optional `venue`, `slackChannelId` and `canvasWriter`; a ready canvas agenda now requires `canvasWriter`, and a ready huddle requires a Slack canvas and `slackChannelId`.
- _2026-12-02_ version bump — 0.38.1 → 0.38.2 (patch); marketplace 2.132.0 → 2.132.1.

### Fixed

- Review past delegations with paginated Jira keys, summaries, and statuses, and fetch descriptions only for selected issues.

### Added

- _2026-11-27_ version bump — 0.38.0 → 0.38.1 (patch); marketplace 2.130.0 → 2.130.1.
- _2026-11-27_ version bump — 0.37.0 → 0.38.0 (minor); marketplace 2.129.0 → 2.130.0.
- _2026-11-24_ version bump — 0.36.0 → 0.37.0 (minor); marketplace 2.128.1 → 2.129.0.
- _2026-11-23_ version bump — 0.35.5 → 0.36.0 (minor); marketplace 2.127.0 → 2.128.0.
- Add the `ghl-csv-import` skill: convert a CSV into GoHighLevel contact-import format with `scripts/ghl_csv_convert.py` (stdlib only, `--self-check`) and guide a safe import (consent gate that stops when the wizard's attestation cannot be made truthfully, route choice, read-only pre-flight, 2-row canary, tag-filter Smart List). Includes a sourced facts reference separating documented, observed and unconfirmed behaviour, Codex `agents/openai.yaml`, routing and quality evals, and converter tests.
- Harden `ghl_csv_convert.py` after independent review: reject mapping labels that start with a formula character, index identifiers learned during a duplicate merge, keep exponent-form negatives numeric, and treat nan/inf in max/min columns as non-numeric.

- _2026-11-16_ version bump — 0.35.4 → 0.35.5 (patch); marketplace 2.125.1 → 2.125.2.

- Include the public research brief in the mirrored evaluation catalog; retain exact skill coverage and setup authority.

### Added

- _2026-11-16_ version bump — 0.35.3 → 0.35.4 (patch); marketplace 2.123.1 → 2.123.2.

- Keep fallback setup evaluation inventory aligned with the new Ad Research plugin.

- _2026-11-11_ version bump — 0.35.2 → 0.35.3 (patch); marketplace 2.121.3 → 2.121.4.
- Confine Codex bridge workers from ambient context: `-c skills.include_instructions=false`, pinned file auth store, and a bridge-owned `CODEX_HOME` (`<state>/codex-home`) holding only a symlink to the existing `auth.json`, so no user skills or global `AGENTS.md` reach workers. No credential is copied and no login is needed.
- Document the 2026-11-11 Codex worker ambient-context probe: the bridge's Codex argv still sends 59 user/system skills (`features.skip_host_skill_discovery` is a no-op; `-c skills.include_instructions=false` removes them) and the global `~/.codex/AGENTS.md`, which no `-c` setting removes. Correct the runtime-contract sentence. Bridge code unchanged.
- _2026-11-11_ version bump — 0.35.1 → 0.35.2 (patch); marketplace 2.121.2 → 2.121.3.
- Document the 2026-11-11 Muse worker confinement result (not confined: bundled skills/developer prompts, user rules and skills survive every flag; a trusted workspace starts user MCP tools) with an offline echo-provider probe and capture under `tests/rhize-ops/`, and the Codex 0.163.0 served-model re-check (still unattested). Bridge code and Muse origin-only status unchanged.
- _2026-11-10_ version bump — 0.35.0 → 0.35.1 (patch); marketplace 2.120.0 → 2.120.1.
- `install_bridge.py` also re-points a registered Muse Code `rhize-bridge` entry (`~/.config/muse/settings.json`): probed, backed up, args[0]-only swap, restored with the other hosts on failure; left unchanged with a warning when the target predates `--origin muse`.
- _2026-11-10_ version bump — 0.34.0 → 0.35.0 (minor); marketplace 2.119.3 → 2.120.0.
- Let Muse Code send bridge requests: `--origin muse` may target Claude or Codex (never Muse itself); the tool schema lists both targets and per-target model pins.
- Add deployment model pins (`--claude-model`, `--codex-model`): omitted models use the pin, a different explicit model is rejected with no substitution, and pending/failed jobs keep `requested_model` with unattested identity.
- _2026-11-03_ version bump — 0.33.4 → 0.34.0 (minor); marketplace 2.115.5 → 2.116.0.
- Add `scripts/install_bridge.py` to install, re-activate or roll back a pinned bridge release in Claude and Codex. It changes only each host's script path, probes the new copy first and restores both hosts on any other change.
- _2026-11-02_ version bump — 0.33.3 → 0.33.4 (patch); marketplace 2.115.4 → 2.115.5.
- Keep the fallback evaluation catalog and validator byte-identical with Core at 70 skills; separate frontend selection evidence from rendered-quality benefit.
- _2026-11-01_ version bump — 0.33.2 → 0.33.3 (patch); marketplace 2.115.3 → 2.115.4.

### Fixed

- Report Codex served-model identity as unattested, with a reason, when `codex exec --json` exposes no authoritative model field; `observed_model` stays null and `requested_model`/usage are kept. Claude's native `modelUsage` attestation is unchanged.
- Add bounded opt-in background admission metadata to the shared local transport; default native admission, request deadlines and fail-closed transport rules stay unchanged. Development search opts in without retrying rejected calls.

### Added

- _2026-10-30_ version bump — 0.33.1 → 0.33.2 (patch); marketplace 2.114.3 → 2.114.4.
- Graph workflow builder evaluation coverage: synchronize the 69-skill catalog/validator mirrors, add the manual subscription-native authoring benchmark, and preserve setup/capture consent and authority.
- _2026-10-23_ version bump — 0.33.0 → 0.33.1 (patch); marketplace 2.113.1 → 2.113.2.
- Rename `business-premortem` to `decision-premortem`, broadening concrete decision scope while
  retaining the five-step method and historical evaluation evidence. The old invocation is replaced.
- Synchronize Perplexity Research evaluation registration and 68-skill coverage in the Core fallback.

- _2026-10-17_ version bump — 0.32.0 → 0.33.0 (minor); marketplace 2.110.1 → 2.111.0.
- 2026-10-17: Add business-premortem: evidence-grounded hypothetical autopsy, verdict, cost-aware rebuild, adversarial revision and measurable owner/action tripwires. Includes synthetic behavioral cases and shared evaluation coverage; no business execution or automatic second-model calls.
- _2026-10-17_ version bump — 0.31.0 → 0.32.0 (minor); marketplace 2.109.0 → 2.110.0.
- _2026-10-16_ Laya advise everywhere. `typed_routing.py --mode advise` asks the shared `typed_advice.py` for one pick among the already-authorized model or worker options (decision `model-routing`) and gains an `outcome` subcommand; a user pin returns `mode: pinned` with no Laya call. The line is advisory and shown only after the baseline gate earns `advise` (shadow until then, and never in the 10% holdback); the user pin, host authorization and task graph still decide.
- _2026-10-16_ version bump — 0.30.1 → 0.31.0 (minor); marketplace 2.106.0 → 2.107.0.
- 2026-10-15: Synchronize the credential-access skill in the mirrored evaluation inventory; retain domains, capture modes, baseline policy and existing runtime behavior.
- _2026-10-15_ version bump — 0.30.0 → 0.30.1 (patch); marketplace 2.104.5 → 2.104.6.
- _2026-10-10_ version bump — 0.29.0 → 0.30.0 (minor); marketplace 2.100.4 → 2.101.0.
- _2026-10-10_ Skill-map relations: cross-model-handoff depends on rhize-bridge; parallel-agent-optimization tags evidence; delegate-setup precedes delegate-to-teammate.
- _2026-09-29_ version bump — 0.28.1 → 0.29.0 (minor); marketplace 2.96.0 → 2.97.0.
- _2026-09-29_ delegate-to-teammate Step 2 now also checks Slack audio: clips and huddle recordings, using their auto-generated transcript or huddle-notes canvas, alongside Fireflies.
  - The AskUserQuestion asks about "a Fireflies meeting OR a Slack audio clip/huddle".
  - The per-source procedure lives in the new `references/meeting-context-sources.md`: the connector's search tool with `has:file`, huddle keywords, and a date filter, then its file-read or canvas-read tool. Audio with no transcript text is reported and skipped, never decoded or guessed.
  - The Content Trust Boundary covers Slack transcript/notes text. The Slack permalink goes in the Meeting Context section and the Jira links block, the same way the Fireflies URL does.
- _2026-09-29_ version bump — 0.28.0 → 0.28.1 (patch); marketplace 2.91.3 → 2.91.4.
- _2026-09-29_ rhize-bridge MCP version negotiation:
  - `initialize` with an unsupported `protocolVersion` now gets 2025-11-25, the latest supported legacy revision, as the legacy lifecycle specifies. It used to be silently downgraded to 2025-03-26.
  - `server/discover` gets `-32601` with `data.supported`, a non-modern error, so dual-era clients on the 2026-07-28 revision fall back to `initialize` deterministically. The bridge never claims the stateless revision.
  - Supported versions: `PROTOCOL_VERSIONS`.
  - The running bridge is a pinned release copy. Hosts pick this up only after reinstalling the bridge per `docs/agent-bridge.md`.
- _2026-09-27_ version bump — 0.27.0 → 0.28.0 (minor); marketplace 2.87.0 → 2.88.0.
- _2026-09-27_ Task-graph v2 nodes may declare `isolation: {kind: "worktree"|"copy", root_fingerprint}`. Writers now serialize per checkout root: lanes in distinct isolated roots get no `write_lock` edge and can share a wave, within `host_worker_cap`. The same-root collision and ordering rules are unchanged. Isolation fails closed without verified host `isolated_worktrees` support. It also requires a graph-level `shared_root_fingerprint` (the shared directory's identity, kept separate from the checkout-state `expected_checkout_fingerprint`), and each isolation root must differ from both. `root-fingerprint --path` hashes filesystem identity (`st_dev:st_ino`), so symlink and case aliases match. Adds the `isolated_write_roots` count. Receipts: a known concurrency-cap overrun can only be finalized as `failed`, stores the derived `concurrency_cap_exceeded` flag, and `report` counts `concurrency_cap_violations`.
- _2026-09-27_ version bump — 0.26.0 → 0.27.0 (minor); marketplace 2.86.1 → 2.87.0.
- _2026-09-27_ Add `rhize-task-graph-v2` schema (goal ancestry): a required graph-level `objective` (`goal` + `done_signal`) and a required per-node `purpose`. `validate_task_graph.py` accepts both v1 (advisory `objective_missing_v1` warning) and v2; rejects whitespace-only objective/purpose text and a purpose that duplicates its deliverable after whitespace-normalize + casefold. Validator output never echoes objective/purpose text. New graphs must use v2. Absorbs Paperclip's goal-ancestry pattern (MIT, no code vendored — see `references/provenance.md`).
- _2026-09-25_ version bump — 0.25.2 → 0.26.0 (minor); marketplace 2.81.2 → 2.85.0 across four decision-layer plugins.
- Add bounded local Laya shadow ranking of pre-authorized model and worker options. Preserve user pin, task-graph validation and host dispatch authority.

- _2026-09-25_ version bump — 0.25.2 → 0.26.0 (minor); marketplace 2.83.0 → 2.84.0.
- _2026-09-24_ version bump — 0.25.1 → 0.25.2 (patch); marketplace 2.81.1 → 2.81.2.
- _2026-09-19_ Include the canonical RHIZE Content Engine in the evaluation catalog and 58-skill coverage contract; preserve byte-identical core/ops fallback catalogs and setup scripts.
- _2026-09-19_ version bump — 0.25.0 → 0.25.1 (patch); marketplace 2.76.1 → 2.76.2.
- _2026-09-15_ version bump — 0.24.0 → 0.25.0 (minor); marketplace 2.71.0 → 2.72.0.
- Shared Claude/Codex MCP bridge and cross-model-handoff skill for subscription-backed reviews and bounded isolated file proposals, with UUID deduplication, cancellation, restart detection and coordinator-owned verification.

- _2026-09-05_ version bump — 0.23.1 → 0.24.0 (minor); marketplace 2.65.2 → 2.66.0.
- _2026-09-05_ version bump — 0.23.0 → 0.23.1 (patch); marketplace 2.65.1 → 2.65.2.
- _2026-09-05_ version bump — 0.22.0 → 0.23.0 (minor); marketplace 2.64.0 → 2.65.0.
- _2026-09-04_ version bump — 0.21.0 → 0.22.0 (minor); marketplace 2.63.0 → 2.64.0.
- _2026-09-04_ **rhize-ops:** `/plugin-prune` command + `scripts/plugin_prune.py` — a
  report-first advisor over a `@rhize/skill-forge` plugin audit
  (`audit --claude-plugins --json`) plus optional `rhize-skill-monitor` usage snapshots. Prints a
  per-plugin table (recommendation, active HIGH/CRITICAL findings, weeks-unobserved counted only
  from *exhaustive* snapshots, and settings-cross-reference status), and never writes
  `~/.claude/settings.json` itself — the only mutating path is `--apply --disable <id>...`, gated
  on a real TTY, ids that are present in the audit AND enabled at user scope in `settings.json`, and a per-id
  typed `yes` before delegating to `claude plugin disable <id> --scope user`.
- _2026-09-04_ version bump — 0.20.0 → 0.21.0 (minor); marketplace 2.61.4 → 2.62.0.
- _2026-09-04_ **rhize-ops:** `scripts/jira_attach.py` uploads exported vault-note copies and
  their embedded files to the Jira issue via the Atlassian REST API, and `delegate-to-teammate`
  Step 7 gets a new "Upload attachments" step that calls it right after the Jira issue is
  created.

### Changed

- _2026-09-04_ **rhize-ops:** `delegate-to-teammate`'s per-note context documents now travel as
  Jira attachments instead of per-note Confluence pages — scrubbed `.md` copies of the vault
  notes plus the images/PDFs/documents they embed. `scripts/vault_note_export.py` takes
  `--out-dir`/`--max-bytes` instead of `--ledger`, `scripts/delegation_lint.py` gains an
  `attachment-body` lint kind, and `/rhize-ops:delegate-setup` adds a read-only Keychain check
  that reports whether Jira attachments are enabled.
- _2026-09-04_ **rhize-ops:** final-review fixes to the Jira-attachments pipeline —
  `delegate-to-teammate` Step 6.1 exports each context-list entry into its own numbered scratch
  subdirectory so same-titled notes no longer collide, and renames a duplicate attachment
  basename before upload; each context-list entry gains a `tasks` field so Step 7.3 uploads and
  lists only that task's own documents; `vault_note_export.py` renders a binary embed inline as
  `[attachment: <basename>]` instead of dropping it silently, `safe_title` falls back to the
  note's file stem when the sanitized title is empty or only dashes, and the exporter's `no
  vault roots configured` exit now points the delegator at `OBSIDIAN_VAULT_PATH`;
  `scripts/jira_attach.py` no longer lets a read-phase network error (e.g. a timeout) escape
  uncaught mid-upload.

### Removed

- _2026-09-04_ **rhize-ops:** per-note Confluence context pages, `vault_note_export.py`'s
  `record` subcommand, the `delegate.confluence-index.json` ledger, and its
  `delegate-confluence-index` setup-manifest artifact.

### Added

- _2026-09-03_ version bump — 0.19.0 → 0.20.0 (minor); marketplace 2.60.0 → 2.61.0.
- _2026-09-03_ version bump — 0.18.0 → 0.19.0 (minor); marketplace 2.59.1 → 2.60.0.

### Changed

- _2026-09-03_ **rhize-ops: setup engine split out to `rhize-core` (repo-shape R-B).**
  `/rhize-ops:rhize-setup`, the four platform scripts, `setup/evaluation-catalog.json`,
  `schemas/*.json`, `templates/claude-home.gitignore`, and `docs/setup-artifacts.md` moved to the
  new `rhize-core` plugin. `rhize-ops/commands/rhize-setup.md` is now a **one-release
  compatibility adapter**: it forwards to `rhize-core:setup` when that plugin is installed and
  stops, otherwise it runs a byte-identical fallback copy of the same orchestrator prose against
  byte-identical fallback copies of the four scripts plus `setup/evaluation-catalog.json`,
  `templates/claude-home.gitignore`, and `schemas/*.json` — drift-tested by `tests/config-lint/
  test_platform_fallback_drift.py`. **This adapter and its fallback assets are scheduled for
  removal in the next `rhize-ops` minor version** (0.19.0) — install `rhize-core@rhize-plugins`
  before then. `rhize-ops/setup/manifest.json` keeps its five skill-monitor/savings-scorecard
  dependencies (ecc, rtk, Headroom, claude-mem, OpenWolf) and its `delegate-setup` wizard
  unchanged; only the platform artifacts (`evals-config`, `evals-receipts`, `evals-hmac-key`,
  `setup-runs`, and `project-settings`) moved to `rhize-core`'s manifest, alongside a new
  `runtime-home` artifact documenting the isolated per-suite HOME the evaluation engine already
  used but never declared.

### Added

- _2026-09-03_ **rhize-ops/skill-monitor:** the benchmark watchdog now watches the
  Rhize Dashboard Snapshot Refresh Arm-A pre-check — a sixth note
  (`Project-Dashboard/Procedural Memory Benchmark.md`, Desktop scheduler key
  `rhize-dashboard-snapshot-refresh`), registered the day the routine was instrumented
  (the private scheduler repo, `a6e65a1`) so it is never instrumented and unmonitored; a registration
  test asserts the note, scheduler-key and receipt-id maps share one key set.
- _2026-09-03_ **rhize-ops:** `delegate-to-teammate` progressive disclosure — Jira now gets a
  concise brief (target ≤ 1,500 chars: what/why, done criteria, one gotcha, one starter prompt,
  links) instead of the full task package, which moves to a Confluence "handoff brief" page, with
  one Confluence context page (alongside the existing Slack Canvas) per Obsidian vault note the
  delegation relies on; a new `references/handoff-brief-template.md` defines both page layouts. No
  local, vault-relative, or repo-relative path may appear in any Jira, Slack, or Confluence output
  — `scripts/delegation_lint.py` gates every external write, and `scripts/vault_note_export.py`
  turns a vault note into Confluence-ready markdown plus a local export ledger. The config's
  optional `confluence` block (space, "Delegations" parent page) is resolved by a new step in
  `/rhize-ops:delegate-setup`; a config without it, or marked `incomplete`, falls back to today's
  full-description-in-Jira behavior. Also fixes stale Obsidian tool names and a stale
  transcript-tool reference in the skill body. Measured motivation (last 50 delegated issues):
  median Jira description ~4,500 chars (max ~13,700), and 8 of 50 carried a vault- or
  repo-relative path the recipient couldn't open.
- _2026-09-03_ **rhize-ops/skill-monitor — benchmark watchdog covers every instrumented
  routine.** `benchmark_status.py` now reads a fifth note (Weekly Skill Audit,
  `Skill-Audit-and-Monitoring/Procedural Memory Benchmark.md`) and a sixth data source: the
  private lifecycle state files under `~/.rhize/procedural-memory/routine-state/`, whose
  `startedAtEpochMs` is written at run start by `routine-benchmark.py`. Run recency is now the
  newest of the Desktop registry's `lastRunAt` and that routine-state start, so a routine whose
  canonical scheduler is Registry-B (which persists no timestamp on disk) is no longer
  invisible — Weekly Skill Audit had been instrumented since 2026-08-30 and unmonitored. The
  human report names the source per routine (`via desktop+routine-state`). Ten new tests; the
  shared receipt-snapshot test helper now isolates `routine_state_dir`. Found while fixing the
  `bench-append` capture crash (procedural-memory: `datetime.UTC` is 3.11+, Cowork's host
  `python3` is 3.9.6 — every scheduled append 2026-08-31 → 09-02 landed a row with no receipt).
  The weekly routine's wrapper in the private scheduler repo (`run-pinned-benchmark-status.sh`) now runs
  the standalone `Rhize-Media/rhize-skill-monitor` checkout pinned to tag `v1.0.0` plus the
  script digest (the private scheduler repo, `8525d2e`), which carries this change.

### Removed

- _2026-09-03_ **`rhize-ops/skill-monitor/` (repo shape R-C, M-2):** the bundled skill-usage
  monitor (`monitor.py`, `dashboard.py`, `savings_scorecard.py`, `skill_roi.py`,
  `benchmark_status.py`, and friends) was extracted with its history to the standalone
  [`Rhize-Media/rhize-skill-monitor`](https://github.com/Rhize-Media/rhize-skill-monitor) repo.
  `tests/rhize-ops/test_devflow_control_plane_section.py`, which imported `monitor.py` directly,
  is removed with it — the same coverage lives in that repository's own test suite.

### Changed

- _2026-09-03_ **`skill-dashboard` resolves the monitor tool externally (repo shape R-C, M-2):**
  the skill now runs `scripts/skill_monitor_root.sh` to locate a `rhize-skill-monitor` checkout
  (`$RHIZE_SKILL_MONITOR_ROOT`, default `~/dev-local/RHIZE/rhize-skill-monitor`) instead of
  hardcoding `${CLAUDE_PLUGIN_ROOT}/skill-monitor/`; it stops with a clone hint when the tool
  isn't found. `setup/manifest.json` gains an optional `rhize-skill-monitor` data dependency and
  the `skill-monitor-data` artifact's viewer command is updated to match.

### Governance review corrections (2026-09-05)

- Snapshot counts are explicitly historical samples (schema v2, `--snapshot-count`; `--weeks`
  remains an alias). Invalid/unjoinable evidence and marketplace collisions cannot establish
  dormancy; selected windows and telemetry limits are visible in JSON. Disable failures return 2.

- Plugin-prune resolves the latest published Skill Forge for audit generation, so a source-only
  version bump cannot make the command request an unavailable npm release. Audit/routine minimum
  versions are documented separately.
