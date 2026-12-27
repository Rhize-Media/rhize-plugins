# rhize-ops

Rhize Media's **operations** plugin — decision reviews, internal delegation, hand-offs, loan-payment reconciliation, and team-workflow automation. Distinct from `rhize-devflow` (which is about *building* software); `rhize-ops` is about *running the team*.

## Workflow design

Claude and Codex use [ICM workflow design](skills/icm-workflow/SKILL.md) when creating or changing a workflow or automation. It adds a decision check to the existing work surface and a redacted reader test. Execution, approval, retries and schedules remain with their owners.

For scheduled outputs, ICM checks that the consuming watchdog or lifecycle reader recognizes the writer's terminal evidence. The review includes a same-content rename and an incomplete write in isolation.

## Graph workflow evaluation coverage

The shared evaluation catalog includes `rhize-ops:icm-workflow` and Procedural Memory's
`graph-workflow-builder`. Its authoring benchmark uses the separate cross-domain protocol and
requires an explicitly confirmed baseline and subscription-native trials; it is not eligible
for automatic natural capture. An existing component-level registry baseline does not confirm
this authoring comparison; confirm the exact trial baseline in its protocol. Free static
checks establish coverage, not model quality or
measured task benefit. No setup, model trial or hook starts from this inventory update.

## Setup

`delegate-to-teammate` needs a one-time setup before first use — see [Commands](#commands) below.
`cross-model-handoff` needs both native subscription logins and the shared MCP registration described in [bridge operations](docs/agent-bridge.md). The remaining skills and commands work with no prior configuration. `parallel-agent-optimization`
stores opt-in, privacy-safe v2 lifecycle receipts under `~/.rhize/parallel-agent-optimization/`
only when it runs. Fleet-level setup (picking which plugins to set up, reviewing guardrail hooks,
evaluation baselines) moved to the `rhize-core` plugin's `/rhize-core:setup` — see
[Setup moved to rhize-core](#setup-moved-to-rhize-core) below.

Claude Code loads the thin commands plus canonical skills from `.claude-plugin/plugin.json`.
Codex loads the same skill bodies from `.codex-plugin/plugin.json`; skills with Codex-specific
interface metadata also ship a `skills/<skill>/agents/openai.yaml` (`decision-premortem`, `parallel-agent-optimization`, `cross-model-handoff`, `ghl-csv-import`, `decision-memo` and `wave-loan-reconciliation`).
After installing or updating either host, start a fresh session before checking discovery so a
previously cached plugin snapshot is not mistaken for the release.

## Where your data lives

Every default is under your home directory, so Claude Code and Codex on the same machine use the same folders; nothing depends on the current directory. Nothing is created at install time. Full list across plugins: the [cross-plugin index](../START-HERE.md#where-your-data-lives); machine-readable: the [setup-artifacts inventory](../rhize-core/docs/setup-artifacts.md).

| Path | Override | Contents | Created by | Safe to delete? |
| --- | --- | --- | --- | --- |
| `~/.claude/rhize-ops/delegate.config.json` | none | Delegation targets and Jira base URL (redact before sharing) | `/rhize-ops:delegate-setup` | Yes; rerun setup |
| `~/.rhize/agent-bridge/` | `--state-dir` (CLI only) | Cross-model bridge jobs and artifacts (may hold code and prompts) | `rhize-bridge` MCP tools | Yes, when no job is pending |
| `~/.rhize/agent-bridge-releases/` | none | Installed bridge releases and install receipt | `scripts/install_bridge.py` | No while a host points at it |
| `~/.rhize/parallel-agent-optimization/` | none | Parallel-agent metrics receipts | `/rhize-ops:parallel-optimize` | Yes; loses history |
| `~/.claude/rhize-ops/locks/` | `RHIZE_AGENDA_LOCK_DIR` | Short-lived meeting-agenda locks | `scripts/meeting_agenda.py` | Yes, when no run is active |
| `~/.local/share/rhize/typed-decisions/routing/` | `--receipt-root` (CLI only; `RHIZE_TYPED_DECISIONS_ROOT` does not move it) | Typed routing receipts (shared root owned by rhize-context-manager) | `scripts/typed_routing.py` | Yes |
| `~/.rhize/skill-monitor/` | `RHIZE_SKILL_MONITOR_HOME` | Data of the separate rhize-skill-monitor tool | that tool (`/rhize-ops:skill-dashboard` renders it) | Yes; regenerated |
| `<project>/work/wave-loan-reconciliation/` | none (the private project is chosen by the user) | Private payment queue, pending-save checkpoints, provider readbacks and evidence hashes; the one entry here that is not under the home directory | the `wave-loan-reconciliation` skill, from its audit template | No; it is the record of applied edits. Keep it outside Git or ignored |

The skill-monitor **checkout** is found through `RHIZE_SKILL_MONITOR_ROOT` (see `scripts/skill_monitor_root.sh`). If that checkout has its own `data/` folder, the tool uses it instead of `~/.rhize/skill-monitor/`; set `RHIZE_SKILL_MONITOR_HOME` to pin one location.

## Skills

<!-- SKILL-MAP:BEGIN -->
| Skill | Description | Topics |
| --- | --- | --- |
| `cross-model-handoff` | Request an independent review (optionally with read-only inspect access to selected files) or bounded file task from the other provider thr… | automation, review, testing, workflow-patterns |
| `decision-memo` | Write, draft, save, record, update, share or find a memo. | evidence, project-planning, workflow-patterns |
| `decision-premortem` | Stress-test a concrete decision or plan before committing. | evidence, project-planning, review |
| `delegate-to-teammate` | Delegate tasks to a configured teammate by gathering session context, formatting clear instructions, creating a Jira issue, publishing the… | automation, obsidian, workflow-patterns |
| `ghl-csv-import` | Convert a CSV, spreadsheet or contact list into GoHighLevel (GHL, HighLevel, LeadConnector) contact-import format and guide a safe import. | automation, python, workflow-patterns |
| `icm-workflow` | Design or revise a workflow or automation using ICM. | automation, evidence, review, workflow-patterns |
| `parallel-agent-optimization` | Required whenever parallel or multi-agent work is mentioned, discussed, proposed, planned, reviewed, benchmarked, optimized, or employed—in… | automation, evidence, observability, testing, workflow-patterns |
| `skill-dashboard` | Render the live skill-monitor audit dashboard. | observability, visualization |
| `wave-loan-reconciliation` | This skill should be used when the user asks to "split a loan payment in Wave", "reconcile monthly loan payments", or "resume a Wave paymen… | automation, data-consistency, evidence |
<!-- SKILL-MAP:END -->

### `decision-premortem`

Stress-tests a decision before committing resources: hypothetical autopsy → verdict →
rebuild → adversary → tripwires. Covers business, project, team-process and personal decisions.
Separates evidence from assumptions, checks constraints, preserves residual risks, and gives
pre-commitment checks plus measurable signals, proposed owners and actions. No setup or model
handoff is required; it produces a proposed decision memo without executing the plan.
The memo opens with a bottom line and lists the plan's strengths before the autopsy, each with
evidence and what must hold for it to matter. When money or time is committed it uses loss
tolerance and any existing baseline, asking for them first when they are unknown and could
change the decision. It flags sources with a stake in a claim, and on a rerun or after the
owner answers its questions it keeps IDs stable and revises the memo in place.

**Invoked as:** `rhize-ops:decision-premortem` in Claude Code, or `$decision-premortem` in Codex.
Replaces `business-premortem`; update saved invocations to the new name.
Supply the plan, dates, relevant constraints, success criteria and alternatives. See the
[skill](skills/decision-premortem/SKILL.md), [user guide](GUIDE.md#decision-premortem), and
[behavioral checks](../evals/business-premortem/README.md). Static checks do not prove real-world outcomes.

### `delegate-to-teammate`

Turns the work from the current session into a clearly structured hand-off package for a configured teammate. Handles the full delegation pipeline: context gathering, meeting-context lookup (Fireflies transcripts, or Slack audio clips and huddles that have a transcript or huddle-notes canvas), task formatting, tracker issue creation, Confluence handoff-brief publishing, Jira attachments, and Slack notification with an @mention.

**What it writes where:**

| Output | Contains | Where |
| --- | --- | --- |
| Jira description | Concise brief — what/why, done criteria, one gotcha, one starter prompt, links to the rest (target ≤ 1,500 chars) | The tracker issue |
| Confluence handoff brief | The full task package — step-by-step instructions, all starter prompts, all gotchas | One page per task, under the configured "Delegations" parent page |
| Attachments on the Jira issue | One scrubbed `.md` copy per Obsidian vault note the delegation relies on, plus the images/PDFs/documents it embeds | The tracker issue (Slack Canvas per document in the recipient's channel stays) |

No local, vault-relative, or repo-relative path ever appears in Jira, Slack, or Confluence output — a file the exporter can't attach is listed under "Files to request from the delegator" instead.

Config-driven — recipient identity, tracker (Jira) IDs, Slack channel, and project mapping live in `~/.claude/rhize-ops/delegate.config.json`, generated by `/rhize-ops:delegate-setup` (see [Commands](#commands)). That file lives outside this repo entirely, so it survives plugin updates and is never published. Nothing recipient-specific is hardcoded in the skill itself; `references/delegate.config.schema.json` is a real JSON Schema documenting the shape with placeholder values. The config also carries an optional [`confluence` block](./skills/delegate-to-teammate/references/delegate.config.schema.json) — the workspace's space and "Delegations" parent page, written by `/rhize-ops:delegate-setup` — and falls back to today's full-description-in-Jira behavior when that block is absent or `incomplete`. Vault note attachments additionally need the colon-separated `OBSIDIAN_VAULT_PATH` environment variable set in your Claude settings so `vault_note_export.py` can find your notes.

To review past delegations, the skill pages through Jira issue keys, summaries, and statuses, then fetches descriptions only for selected issues that need them. [Review past delegations](skills/delegate-to-teammate/references/past-delegations.md)

Optionally associate a recipient with recurring meetings and a shared Google Doc or Slack Canvas in delegate setup. Setup asks where the meeting happens. A meeting held in a Slack huddle keeps its agenda in a Slack Canvas in the huddle's conversation, and nothing is attached to the Calendar event. That conversation is either the DM between the two editors or a private channel whose members are all named in the config (the two editors plus the optional `meetingAgenda.channelMembers` list of Slack user IDs); `scripts/meeting_agenda.py huddle-audience` checks this from the conversation's facts and refuses a public channel, a group DM or an unnamed member with a reason. A public channel is allowed only by an explicit per-recipient opt-in, `meetingAgenda.allowPublicChannel: true` (setup never offers it): both editors must be members, other members are not checked, and the allowed result carries a `warning` that any full workspace member can read the agenda canvas and memo pre-reads; a Google Doc agenda is for Google Meet meetings. One named account writes to a canvas agenda. `scripts/meeting_agenda.py` plans append-only canvas inserts (`canvas`), checks them after the write (`canvas-verify`) and holds a local per-canvas lock (`canvas-lock`). New rows for a section that already exists go after the last block under that section heading, so they land below older rows and below any notes a person added there. Row and heading text is written with a backslash before `\`, `[`, `]`, `*`, `_`, `` ` `` and `~`, so a Jira title, huddle note or discussion item shows literally and cannot add formatting. Choose which handoff items to discuss at the next meeting. A refresh can also copy the unchecked action items from huddle notes made since the previous meeting into the Discussion section (`scripts/huddle_notes.py items`), each linking back to the huddle; ticking the box in the notes keeps an item off later agendas. An optional Jira section lists shared issues created or completed since the previous meeting. You can also ask to refresh the agenda on its own. Single-tab Docs work through the native API or a tab-aware connector. See [meeting agendas](skills/delegate-to-teammate/references/meeting-agenda.md).

Each approved task also emits the strict [`rhize-delegation:v1` protocol](./skills/delegate-to-teammate/references/rhize-delegation-v1.md): one stable lowercase UUIDv4 is generated before external writes, then reused in the Jira description and that task's Slack thread reply. The reply starts with anchored Task, Due, Priority, and Jira fields and ends with the matching marker. If Jira is unavailable or its result cannot be confirmed, the reply says `*Jira:* needs_jira` and keeps the same ID. The shared multi-task root remains unmarked. This lets Rhize Tasks recognize a Jira-less delegation without treating arbitrary Slack messages as work, and later merge it automatically only when Jira carries the exact same ID.

**Scripts:**

| Script | Purpose |
| --- | --- |
| `scripts/vault_note_export.py` | Turns one Obsidian note into a scrubbed markdown copy (`--out-dir`) plus a JSON manifest that resolves the files it embeds for attachment. |
| `scripts/jira_attach.py` | Uploads the note copies and embedded files to the Jira issue with the Atlassian REST API, using the Keychain token; exit 2 means attachments are disabled and the skill falls back to the request list. |
| `scripts/delegation_lint.py` | Pre-write gate — run before every Jira, Confluence, attachment-body, and Slack write — catches path leaks, delegation-marker placement, and brief-length violations. |

**Invoked as:** `rhize-ops:delegate-to-teammate`

**Triggers:** "delegate this to [name]", "hand this off to [name]", "assign this to [name]", "[name] should handle this", or a bare "delegate"/"hand off"/"assign" where the configured recipient is the default.

### `decision-memo`

Turns a brain dump (a voice transcript, rambling notes, a Slack thread or meeting notes) into a
one-page decision memo with five parts: Story So Far, The Issue, The Risk, My Recommendation and
Open Questions. One memo holds one decision. The markdown note is the authoritative copy and
carries a stable `memo_id`, a status and a History list. For an internal meeting held in a Slack
huddle, the shared pre-read is a Slack canvas in that huddle's conversation, never a Google Doc. It
defaults to the reader's `meetingAgenda.slackChannelId` (the editors' DM or a private channel, or a
public channel only under `meetingAgenda.allowPublicChannel`, in which case the warning is shown
before you confirm).
If the reader has a ready meeting agenda (see `delegate-to-teammate`), the memo joins the next
meeting as one linked row that carries only its question and link. After the meeting, the skill
records the outcome in a single Decision block on the same note. For a hard-to-reverse decision it
offers `decision-premortem` on the recommendation and runs it only when you agree.

**Huddle mode.** The skill can also start from a finished Slack huddle. It searches for the
huddle's "Huddle AI notes" canvas, lists the decisions in it as quoted lines, and writes or updates
a memo only for the items you pick. It reads only the huddle sources you configured: the optional
top-level `memo` block in `~/.claude/rhize-ops/delegate.config.json` holds `huddleSources` (each a
`label` plus a Slack `channelId`, an exact set of `participantSlackUserIds`, or both, in which case
both must match, with optional `participantLabels` naming each user ID for agenda rows) and `lookbackDays` (1 to 30, default 7). A recipient whose meeting agenda venue is
`slack-huddle` is included automatically from its `slackChannelId`, whether that is a DM or a private channel. `/rhize-ops:delegate-setup` writes the block. The
stdlib helper `scripts/huddle_notes.py` does the checks without network or file access: `select`
filters Slack search results by title, date and source before any canvas is opened, and `parse`
confirms that an opened notes canvas belongs to a configured source and returns its canvas ID,
permalink, people and transcript file ID; `items` returns its unchecked action items as inert agenda rows. A memo made from a huddle records the canvas ID in
`source_huddle` and the quoted item with its timestamp in `source_item`.

**Invoked as:** `/rhize-ops:decision-memo` or `/rhize-ops:memo [write|share|record|huddle]` in
Claude Code. Codex loads the same skill; its `agents/openai.yaml` default prompt names it
`$decision-memo`, but the exact picker spelling on the Codex host has not been confirmed.

**Triggers:** any request that mentions a memo, such as "write a memo", "draft a memo", "save a memo", "record a memo", "memo this", "memo the huddle", "turn this into a memo", "update the memo" or "WAFM". Two exceptions apply even when the word "memo" is used: stress-testing a plan or memo goes to `decision-premortem`, and handing a memo or its follow-ups to a teammate, or editing a meeting agenda, goes to `delegate-to-teammate`.

### `ghl-csv-import`

Converts any contact CSV into GoHighLevel (HighLevel, LeadConnector) import format and guides a
safe import: a consent gate first (the wizard makes the user attest the list consented; the skill
never ticks it and stops if the user cannot), then the route (import wizard by default, API upsert
only on explicit request), convert with
`scripts/ghl_csv_convert.py`, read-only pre-flight, a 2-row canary, the full import, then a Smart
List as a tag filter. Facts, sources and what is only observed in one account live in
`skills/ghl-csv-import/references/ghl-import-facts.md`.

**Invoked as:** `rhize-ops:ghl-csv-import`

**Triggers:** a request to import, upload or bulk-add a CSV, spreadsheet or contact list into GoHighLevel, HighLevel, LeadConnector or GHL; turn a list into a Smart List; map columns to GHL fields, tags or custom fields; or clean a CSV for GHL import.

**Converter:** `python3 scripts/ghl_csv_convert.py --input in.csv --output out.csv --mapping map.json`
(standard library only; `--self-check` runs built-in assertions). It lower-cases and validates
emails, de-duplicates on email then phone (unioning tags, max or min for numeric columns), splits
full names with a warning list for anomalies, builds one `Tags` cell, normalises US phones to E.164
without inventing any, and writes a JSON report. It exits 1 when a row has no first name, email or
phone. It never emits DND or consent columns unless you map one, and never calls the GHL API. Tests:
`tests/rhize-ops/test_ghl_csv_convert.py`.

### `skill-dashboard`

Renders the live skill-monitor audit dashboard — aggregates every per-run snapshot into one interactive view (weekly trend, top skills with rank deltas, direct/indirect leverage, prune candidates, subagent-type breakdown, project rollup, host/Cowork split, week-over-week delta). Renders as a Claude Artifact when the surface supports it, or as external HTML otherwise.

**Invoked as:** `rhize-ops:skill-dashboard`

**Triggers:** "show the skill dashboard", "render the audit dashboard", "skill usage dashboard", "/skill-dashboard", or a request to visualize skill-monitor data.

### `parallel-agent-optimization`

Applies one self-contained Rhize routing strategy and records a strict lifecycle receipt so future
runs compound into evidence. Ordinary `apply` runs execute once and remain observational.

For a local Laya pilot, `scripts/typed_routing.py --mode shadow` ranks only pre-authorized
model or worker options from bounded metadata. It records the incumbent and user pin, but
cannot dispatch an agent or override either. `--mode advise` asks the shared `typed_advice.py` client
for one recommendation among those same authorized options (candidate criteria come from each option's
optional `description`/`hints`; `taskId` or the envelope hash is the decision key). It stays shadow
until the baseline gate earns `advise` for `model-routing`: before that, and in the 10% holdback, Laya is
still consulted and recorded but no advice is shown. A user pin returns `mode: pinned` with no Laya call and
no record. When advice is shown it is one uncalibrated line; the user pin, host authorization and task graph
still decide. Report what was actually used with `typed_routing.py outcome --decision-id <id> --chosen <option>`.
See [the decision layer contract](../docs/typed-decision-layer.md).

An explicit `compare` runs baseline and Rhize as separate, counterbalanced arms only in fresh
replayable environments; it never repeats a live task. ECC and Superpowers are attribution/update
references, not runtime resources.

Every accepted v2 run begins as a reservation and finalizes as `completed`, `failed`, or
`incomplete`; `audit-pending` exposes stale reservations. Receipts contain counts, coarse task
class, timing intervals, verification, collisions/rework, and availability-marked token/tool
metrics. They reject prompts, code, commands, repository/file paths, names, URLs, and
session/thread/issue identifiers. Archived v1 candidate smoke stays readable but non-comparable.

Before dispatch, real work also passes through an ephemeral task graph that validates data and
hidden shared-resource edges, host concurrency, coordinator capacity, authority gates, bounded
outputs, retry safety, lifecycle state, and complete fan-in. Claude Code and Codex use the same
schemas and Python validator. The host still schedules agents; only content-free receipt-v2 counts
persist, while historical v1 receipts remain readable and labeled legacy.

The task graph carries goal ancestry: schema `rhize-task-graph-v2` (new graphs must use v2) requires
a graph-level `objective` (`goal` + `done_signal`) and a per-node `purpose` stating why that lane
serves the objective, not just what it delivers. A legacy `rhize-task-graph-v1` graph still validates
for back-compat, returning the advisory warning `objective_missing_v1`. Objective and purpose text
follows the same rule as every other task-content field: the validator never echoes it back in
`validate`/`next-wave`/`validate-results` output. See
[task-graph-contract.md](skills/parallel-agent-optimization/references/task-graph-contract.md).

A v2 writer node that runs in its own git worktree or copy declares
`isolation: {kind: "worktree"|"copy", root_fingerprint}`, and the graph then also declares
`shared_root_fingerprint` for the shared checkout directory. Get both from
`validate_task_graph.py root-fingerprint --path <root>`, which prints sha256 of the root's filesystem
identity (`st_dev:st_ino`), so symlinks and case aliases of one directory match.
- Writers serialize only within one root, so lanes in distinct roots can share a wave (still within
  `host_worker_cap`).
- Isolation requires verified host `isolated_worktrees` support, and each root must differ from
  `shared_root_fingerprint` (the lock identity) and `expected_checkout_fingerprint` (which only binds
  checkout state for drift detection).
- `validate` reports only an `isolated_write_roots` count.

On the receipt side, a known concurrency-cap overrun can only be finalized as `failed`. Receipts
store a derived `concurrency_cap_exceeded` flag, and `report` counts `concurrency_cap_violations`.

**Invoked as:** `rhize-ops:parallel-agent-optimization`

**Required triggers:** any mention, discussion, proposal, plan, review, benchmark, optimization, or
use of parallel agents, multi-agent work, subagents, concurrent agent dispatch, or delegation to
multiple agents. Invoke it before the first dispatch even when the user does not name the skill.
Discussion-only requests use `assess` and create no receipt. For execution, parallel agents are the
default when at least two independent bounded lanes pass the isolation and coordination-benefit
gates; otherwise the skill selects sequential or gated execution and explains why.

### `cross-model-handoff`

Request an independent review or bounded file task from Claude in Codex, or Codex in
Claude. Both use the same `rhize-bridge` MCP contract. Workers have no tools by default; a review may opt in
to read-only `access: "inspect"` of a detached copy of selected files (this release; needs a deployment
`--inspect-root` and a per-binary confinement attestation, see [inspect access](docs/agent-bridge.md#inspect-access-bridge-script-120)). Task workers never get tools. Task results
are validated file proposals in an isolated copy. The coordinator owns testing,
integration and existing approval gates. Native subscription logins are required;
there is no API-key or model fallback. The bridge is a legacy stdio MCP server (up to protocol 2025-11-25). It sends dual-era clients back to `initialize` rather than claiming the stateless 2026-07-28 revision. See [operations and rollback](docs/agent-bridge.md).

Completed Codex jobs explicitly report the served model as unattested with a reason,
keeping the requested model separate from the null observed model. Claude retains
native model-usage attestation. See [identity fields](docs/agent-bridge.md#model-identity).

`scripts/install_bridge.py <version>` installs a release's pinned bridge copy in Claude and Codex (and a registered Muse Code entry),
changing only the script path, and `--rollback` returns to the previous release.

Deployments can pin each worker's model (`--claude-model`, `--codex-model`); a different explicit
model is rejected, never substituted. Muse Code can register the bridge with `--origin muse`
to send requests to Claude or Codex; Muse is never a worker. See
[Muse Code as a request origin](docs/agent-bridge.md#muse-code-as-a-request-origin-2026-11-10).
Muse Code 1.4.15 cannot be confined as a no-tools worker; see the
[confinement probe](docs/agent-bridge.md#muse-worker-confinement-probe-2026-11-11-not-confined).
Codex workers run in a bridge-owned `CODEX_HOME` that holds only an `auth.json` symlink, so they load
no user skills or global `AGENTS.md` ([details](docs/agent-bridge.md#codex-worker-ambient-context-probe-2026-11-11-skills-and-global-agentsmd-reach-workers)).

### `wave-loan-reconciliation`

Matches lender evidence to existing bank withdrawals, applies authorized principal/interest
splits through supported Wave controls, and verifies exact saved IDs, transfer counterparts
and ledger/lender totals. Includes a private audit template and bounded browser recovery
guidance. Unsupported allocations and historical differences remain held. No runtime helper,
credentials or accounting data are bundled; execution needs authorized evidence and available
Wave controls. Email collection uses Gmail MCP, never browser email.

**Invoked as:** `rhize-ops:wave-loan-reconciliation` in Claude Code, or
`$wave-loan-reconciliation` in Codex after a release is installed and discovery is verified.
See the [skill](skills/wave-loan-reconciliation/SKILL.md) and
[guide](GUIDE.md#wave-loan-payments). Source validation does not prove live browser behavior
or activate a new skill in an already running session.

## Commands

### `/parallel-optimize`

Thin command adapter for `parallel-agent-optimization`. Use `assess <question or task>` for a
non-executing routing decision, `apply <task>` for one real-task strategy, `compare <replayable task
or fixture>` for an explicit isolated baseline-versus-Rhize comparison, `report
[observational|controlled|all]` to inspect evidence, or `audit-pending` to find unfinished
reservations. The command grants no new production, external-write, commit, push, merge, or deploy
authority.

**Invoked as:** `/rhize-ops:parallel-optimize`

### `/delegate-setup`

Interview-driven setup wizard for `delegate-to-teammate`. Asks who the recipient is and their technical context, then looks up Jira/Slack identifiers automatically where those MCP servers are connected (cloud ID, account ID, channel ID) instead of making you hunt for them by hand. It also resolves the Confluence space and "Delegations" parent page (same Atlassian MCP as Jira), and runs a read-only Keychain check to report whether Jira attachments are enabled. If Jira, Slack, or Confluence isn't connected, marks that integration `incomplete` rather than guessing. Writes `~/.claude/rhize-ops/delegate.config.json` — outside this repo, so it's never published if you fork or contribute back to this plugin. Re-run any time to update the recipient or fix a stale ID.

**Invoked as:** `/rhize-ops:delegate-setup`

#### Atlassian API token (Jira attachments)

`delegate-to-teammate` uploads exported vault-note copies and their embedded files as Jira attachments using the Atlassian REST API, not the Atlassian MCP. Store a token once:

1. Create a token at <https://id.atlassian.com/manage-profile/security/api-tokens> and copy it.
2. `security add-generic-password -a "$USER" -s "claude-code:ATLASSIAN_API_TOKEN" -l "Atlassian API token" -U -w`, then type or paste the token at the prompt. Run it yourself in a terminal: never put the token on the command line, and never run it from a script or an agent shell, because a non-interactive shell stores an empty secret.
3. `security add-generic-password -a "$USER" -s "claude-code:ATLASSIAN_EMAIL" -l "Atlassian account email" -U -w`, then type the account email at the prompt.

**Caveat:** the interactive `-w` prompt truncates a value over 128 bytes, and a real token is about 190 characters. Store the token with a tool that writes through `security -i` stdin, such as `kc-put ATLASSIAN_API_TOKEN` where it is installed, then confirm the stored length: `security find-generic-password -a "$USER" -s "claude-code:ATLASSIAN_API_TOKEN" -w | wc -c` (a real token is ~190 characters). Without a stored token, the skill still delegates — it just lists every attachment under "Files to request from the delegator" instead of uploading.

### `/memo`

Short alias for the `decision-memo` skill. It holds no procedure of its own and passes its
arguments through. A first word of `write`, `share`, `record` or `huddle` runs that part of the
skill directly; with no mode word, the skill works out which part the conversation calls for.
`/rhize-ops:memo huddle` finds the latest Slack huddle notes from a configured source and offers
its decisions as memos.

**Invoked as:** `/rhize-ops:memo`

### `/bump-version`

Coordinated semver bump for the `rhize-plugins` marketplace. Wraps `scripts/bump_version.py`, which auto-discovers plugins and keeps each plugin's version, the marketplace manifest, and the CHANGELOG in sync. Never pushes.

**Invoked as:** `/rhize-ops:bump-version`

### `/plugin-prune`

Report-first plugin-prune advisor. Wraps `scripts/plugin_prune.py` against a `@rhize/skill-forge`
plugin audit (`audit --claude-plugins --json`) plus optional `rhize-skill-monitor` usage
snapshots: a per-plugin table of recommendation, active HIGH/CRITICAL findings, and how many of
the last N *exhaustive* snapshots (`skill_totals`, not the top-50-capped `top_skills`) never
observed the plugin's skills fire. Every `pluginId` is cross-referenced against
`~/.claude/settings.json`'s `enabledPlugins`; an id the settings file doesn't know about is
flagged not actionable. Advisory only — it never writes settings.json itself, and dormancy from a
non-exhaustive snapshot is never treated as "unused." The only mutating path is
`--apply --disable <id>...`, which requires a real TTY, requires each id to already be present in
the audit and enabled at user scope in `settings.json`, and only runs `claude plugin disable <id> --scope user` after a
per-id typed `yes`.

**Invoked as:** `/rhize-ops:plugin-prune`

### Setup moved to rhize-core

The fleet-level setup wizard (`/rhize-setup`), its "What setup writes" artifact table, the
Rollback recipe, the setup manifest schema, and the evaluation setup engine all moved to the new
`rhize-core` plugin as `/rhize-core:setup` (repo-shape R-B, 2026-09-03) — see [rhize-core's
README](../rhize-core/README.md). `rhize-ops/commands/rhize-setup.md` keeps a **working,
drift-tested fallback copy for one release**: it forwards to `rhize-core:setup` when that plugin
is installed, otherwise it runs the same orchestrator prose from byte-identical fallback copies
of the four platform scripts and their static assets, scheduled for removal in the next
`rhize-ops` minor — see `CHANGELOG.md`. Install `rhize-core@rhize-plugins` to get the canonical,
actively-developed copy.

## Decision-accountability adapter

Ops may map a predeclared experiment adoption/promotion/hold decision into the shared graph-memory
proposal using the Jira measurement revision, privacy-safe receipt/report digests, fixed thresholds,
current policy, and explicit approval. It never upgrades observational evidence, mutates Jira, or
creates a decision store. The canonical
[typed adapter contract](../rhize-context-manager/skills/graph-memory/references/typed-decision-adapters.md)
owns preview/record semantics and returns `unavailable` while projection operations are disabled.

## Data Subsystem

The skill-usage audit tool `skill-dashboard` reads from — `monitor.py`, `dashboard.py`, `savings_scorecard.py`, `skill_roi.py`, `benchmark_status.py`, and friends — is not bundled in this plugin. It lives in the standalone [`Rhize-Media/rhize-skill-monitor`](https://github.com/Rhize-Media/rhize-skill-monitor) repository, cloned locally at `~/dev-local/RHIZE/rhize-skill-monitor` by default (override with `RHIZE_SKILL_MONITOR_ROOT`). `scripts/skill_monitor_root.sh` resolves that checkout for any skill or command that needs it — it prints the root and exits `0` when `<root>/monitor.py` exists, or exits `78` with the clone command when it doesn't. `skill-dashboard` and the `/plugin-prune` command are the only things in this plugin that depend on it; nothing else in `rhize-ops` does.

`monitor.py` walks Claude Code/Cowork transcripts to produce JSON snapshots (`data/snapshots/`), and `dashboard.py` aggregates those snapshots into the rendered dashboard. Two companion scripts add cost visibility on top of that usage data: `savings_scorecard.py` (two-tier measured-vs-estimated token/cost savings across ecc, rtk, Headroom, claude-mem, and OpenWolf) and `skill_roi.py` (joins skill invocations to session cost for a per-skill ROI view). `benchmark_status.py` validates timestamped, exact-row benchmark receipts, invokes the context experiment's real capture-health eval, emits stable path-redacted measurement incidents, and closes with a Sentry Cron check-in only after alert delivery succeeds. `monitor.py` also writes a counts-only session-level skill co-occurrence snapshot (`data/skill-cooccurrence.json`) consumed by `rhize-context-manager/scripts/build_local_skill_map.py` (also reachable via a compatibility shim at `scripts/build_local_skill_map.py` in the repo root) to build the skill map's local overlay (see `docs/skill-map.md`). These monitors remain separate from the structured `parallel-agent-optimization` receipt store: invocation counts and outcome evidence answer different questions and are never silently joined. See that repository's own `README.md` for the exact contracts.


Snapshot history uses `--snapshot-count N` (`--weeks` remains a legacy alias). Output schema
`rhize-plugin-prune-v2` uses `snapshotsUnobserved`/`snapshotsTotal`, reports each selected window's
timestamp and duration, and includes telemetry scope in JSON. Overlapping or old samples are
not weeks of inactivity. Invalid, incomplete, bare-key or wholly unjoinable snapshots cannot
establish dormancy; same plugin names across marketplaces remain unknown. Failed disable
subprocesses return exit 2 while remaining requested IDs still get their own confirmation.

The audit command resolves the latest published Skill Forge package (audit JSON needs 0.17+;
routine JSON needs 0.18+). A newer source version alone does not imply npm publication.

## Host inventory and explicit retention

Export Codex user config/cache evidence with
`python3 scripts/host_inventory.py --project /absolute/project > codex-inventory.json`
(Python 3.11+), then use Skill Forge 0.19+
`audit --plugin-inventory codex-inventory.json --yes --json`. Unresolved or multiple
cached versions remain unknown; installed files do not prove host invocation.
Claude audits continue to use `--claude-plugins`; audit the hosts independently.

`skill-forge plugins keep <plugin@marketplace> --host claude|codex --category
essential|project-specific|intentionally-infrequent --reason '<rationale>'` records
explicit retention. Add `--project /absolute/project` for project-specific decisions.
Use `plugins list` to review and `plugins forget` to remove a decision. Keep never
suppresses safety findings. Plugin-prune displays the rationale and refuses Claude
disable actions for Codex rows; Claude snapshots cannot establish Codex dormancy.

## Content workflow evaluation coverage

The evaluation catalog includes the canonical `procedural-memory:rhize-content-engine` skill.
Local coverage checks do not execute or approve its graph, enable capture, or establish task benefit.

## Credential workflow evaluation coverage

The shared evaluation inventory includes `rhize-devflow:credential-access`. Coverage checks
do not retrieve credentials, activate native hooks, or establish baseline benefit. Existing
domains, capture modes and user-confirmed baseline decisions are unchanged.

## Local inference admission

The shared Python transport keeps immediate admission by default. Background development
research may opt into at most 2,000 ms of admission waiting inside its existing request
deadline. The local service must support that header; no request is retried. Native routing
and operational deadline benchmarks retain their existing budgets and default admission.
Waiting and unavailable responses do not establish model speed, acceptance or earned authority.

The shared evaluation inventory includes `rhize-devflow:frontend-development` (76 marketplace
skills total). Its conditional seven-family native cases are manual; coverage does not establish
rendered quality, host activation or measured benefit.

The fallback setup catalog includes experimental Ad Research and its offline checks. Its failed live provider qualification remains a separate rollout hold.
