# rhize-ops — User Guide

This guide explains what the rhize-ops plugin does and how to get the most out of it. It's Rhize Media's internal **operations** plugin — for running the team, not building software (that's `rhize-devflow`).

## What This Plugin Does

Use these operations skills as needed.

- **Checking a scheduled report** — ask ICM to trace the writer to the watchdog. Capture the required folder, filename or completion flag. Exercise the reader on isolated good, renamed, stale and incomplete examples before rollout.
- **Designing a workflow or automation** — use [icm-workflow](skills/icm-workflow/SKILL.md) at creation or revision. Try “Design a scheduled review with a missing receipt and show where it stops.” Pick the [matching example](skills/icm-workflow/references/patterns.md), update the owning brief or test and walk a redacted packet before acceptance. Existing jobs continue through their own entry points.

- **Reconciling Wave loan payments** — split supported existing withdrawals and verify both ledger sides while retaining unresolved allocations.

- **Testing a decision before committing** — turn plausible failures into a revised plan, stop conditions and measurable warning signals.

- **Getting a second model’s help** — Claude and Codex can request reviews or bounded file changes from each other through one shared bridge.
- **Handing work off to a teammate** without losing context — turning a messy session into a clear, encouraging task package they can actually execute.
- **Watching skill health** — seeing which of your installed skills are earning their keep, so you know what to prune.
- **Optimizing parallel-agent work** — choosing one safe execution strategy for real work and gathering evidence through isolated comparisons when a replayable fixture exists.

It's built for anyone running a Claude Code/Cowork setup who regularly delegates work and wants visibility into their own tool usage. `delegate-to-teammate` is config-driven — no recipient, workspace, or project data is hardcoded — so it works for any team once you run its setup wizard once.

## Graph workflow evaluation coverage

The shared evaluation catalog includes `rhize-ops:icm-workflow` and Procedural Memory's
`graph-workflow-builder`. Its authoring benchmark uses the separate cross-domain protocol and
requires an explicitly confirmed baseline and subscription-native trials; it is not eligible
for automatic natural capture. An existing component-level registry baseline does not confirm
this authoring comparison; confirm the exact trial baseline in its protocol. Free static
checks establish coverage, not model quality or
measured task benefit. No setup, model trial or hook starts from this inventory update.

## Setup

Before using `delegate-to-teammate` for the first time, run `/rhize-ops:delegate-setup` — see [Commands Reference](#commands-reference) below. `skill-dashboard` and `parallel-agent-optimization` need no setup. The latter creates its private local receipt directory on first use.

The same `parallel-agent-optimization` skill contract is discoverable in Claude Code and Codex.
Restart the host after installing or updating the plugin before running a discovery smoke; commands
are Claude adapters, while Codex routes through the canonical skill and its OpenAI metadata.

## Where your data lives

Ops keeps your delegation settings and run records in your home folder.

| Folder | What's in it | Safe to delete? |
| --- | --- | --- |
| `~/.claude/rhize-ops/` | Delegation config and agenda locks | Config: rerun setup after deleting |
| `~/.rhize/agent-bridge/` | Cross-model job records | Yes, when no job is pending |
| `~/.rhize/parallel-agent-optimization/` | Parallel-work receipts | Yes |
| `<project>/work/wave-loan-reconciliation/` | Private loan-payment audit register and checkpoints | No; it records applied edits |

Override variables and the commands that create each folder: [README](README.md#where-your-data-lives).

## Wave loan payments

Use `rhize-ops:wave-loan-reconciliation` (Codex: `$wave-loan-reconciliation`) after
installing the release and verifying discovery in a fresh session. Provide the month,
exact accounts and private lender/bank evidence location. Start with a review:

> "Reconcile this month's existing Wave loan payments from these private statements.
> Prepare supported splits and holds for review before editing."

Once the scoped edits are authorized, the skill edits existing withdrawals, verifies the
first saved split and its principal counterpart, then proceeds sequentially. It saves a
pending checkpoint before every Save; an interruption requires inspecting the original
exact ID before any retry. It never fills missing individual allocations from annual
totals or plugs a balance difference. Partial supported completion remains useful even
when historical reconciliation is open.

Copy the [audit template](skills/wave-loan-reconciliation/references/audit-template.md)
into the private project, keeping evidence and live IDs out of the plugin. Gmail evidence
uses Gmail MCP. The [recovery reference](skills/wave-loan-reconciliation/references/browser-recovery.md)
describes observed browser limitations; it does not guarantee access. No accounting writes,
deletions, lender messages or tax-file changes are authorized by loading the skill.

## Decision pre-mortem

Use `rhize-ops:decision-premortem` (Codex: `$decision-premortem`) for business, project,
team-process or personal decisions. Provide the plan, decision/start date, relevant
constraints, success criteria and alternatives. Financial checks apply where money matters. No setup is needed.

> "Run a decision pre-mortem on this proposed training cohort. Here are the costs,
> capacity, demand evidence, deposit deadline and target profit. Tell me what would
> make us pause or walk away, and which signals to check before we commit."

For example, use it to assess a study schedule or a team process change as well as a
commercial launch. A vague idea first needs a concrete choice and failure criteria.
The former `business-premortem` invocation is replaced by `decision-premortem`.

The memo follows five steps: autopsy, verdict, rebuild, adversary and tripwires. It
separates facts from inferences, highlights the biggest hidden assumption, compares
alternatives, and revises the recommendation after challenging the rebuilt plan.
Tripwires include a metric/data source, threshold basis, check date/cadence, proposed
owner and action. Missing dates stay relative; unsupported thresholds stay provisional.

The memo opens with a short bottom line: the recommendation, what is good, what could break
it, what must be true before you commit, and confidence. Before the autopsy it lists what the
plan gets right, each strength with its evidence and what must hold for it to matter, and the
verdict names the strengths it rests on. If money or time is at stake and it does not know how
much you could lose alone, or what past sales, usage or history you already have, expect those
among its questions when they could change the decision. It also notes when a source (a
vendor, a competitor, the plan's author) has a stake in its claim. Answer its questions or run
it again later and it updates the same memo, keeping risk and strength IDs, saying what
changed and whether the recommendation moved.

A thin idea gets a few focused questions, not seven invented failures. A plan can be
rejected if its numbers or constraints cannot meet its goal. For internal decisions,
inertia or conflicting incentives can replace a competitor. Expect roughly 1–2 pages,
with more depth only when useful. Owners and actions remain proposed until accepted.
The skill does not spend, schedule or contact people. A second-model opinion is optional
and only runs when requested through an authorized workflow.

## Cross-model reviews and tasks

After [bridge setup](docs/agent-bridge.md), ask “Have Codex review this plan” in Claude,
or “Ask Claude to fix this small function in an isolated copy” in Codex. The shared
`cross-model-handoff` skill packages only the relevant context and waits on the returned job (`job_status` with `wait_seconds`).
The worker cannot run commands or tests. By default it sees only what the request contains; an
owner-enabled `inspect` review can also read a detached copy of files you select, all of which is
sent to the other provider ([inspect access](docs/agent-bridge.md#inspect-access-bridge-script-120)).
Your coordinating agent checks the findings or
patch, tests it, and integrates it within the authorization you already gave. Missing
context or a failed worker is surfaced; it never silently switches models or API billing.

Codex's current JSON event output does not attest which model served the job.
Results show the requested model, a null observed model, an explicit `unattested`
identity status and a reason. Successful completion alone does not verify the
requested model. Claude's native model-usage evidence remains available; see
[model identity](docs/agent-bridge.md#model-identity) for the result fields and limits.

Muse Code can send the same requests to Claude or Codex once the bridge is added to its
settings with `--origin muse` (see [Muse Code setup](docs/agent-bridge.md#muse-code-as-a-request-origin-2026-11-10)).
The Muse desktop app cannot host the bridge. Muse cannot be a worker: an offline probe found
Muse Code 1.4.15 keeps bundled and user context under every flag ([details](docs/agent-bridge.md#muse-worker-confinement-probe-2026-11-11-not-confined)).
Codex workers get no skills and no global `AGENTS.md`: the bridge points `CODEX_HOME` at
`<state>/codex-home`, which holds only a symlink to your existing `auth.json` ([details](docs/agent-bridge.md#codex-worker-ambient-context-probe-2026-11-11-skills-and-global-agentsmd-reach-workers)).

Use this for second opinions and small, well-described edits. Keep broad repository
exploration and multi-system migrations with the coordinator. The bridge does not grant
permission to deploy, publish, upgrade software or send messages.

The bridge runs from a pinned copy under `~/.rhize/agent-bridge-releases/<version>/`. Updating
the plugin does not change the running bridge. To pick up a bridge fix, run
`python3 rhize-ops/scripts/install_bridge.py <version>` from a rhize-plugins checkout, then
restart both hosts (it also moves a registered Muse Code entry); `--rollback` returns to the previous release. See the
[install steps](docs/agent-bridge.md#install-and-verify).

## Skills Reference

### delegate-to-teammate

**When to use it:** Any time you want to hand work off to your configured teammate instead of doing it yourself — after a client call, when a task needs their specific expertise, or when something's become "their thing to own" going forward. Trigger it with "delegate this to [name]," "hand this off to [name]," "[name] should handle this," or just a bare "delegate"/"hand off" (your configured recipient is the default).

**What it produces:** A full delegation package, split into three layers instead of one wall of text. The skill gathers context from your current session, the Obsidian vault, and (optionally) a relevant Fireflies meeting transcript or Slack audio clip/huddle, then asks you a few quick questions (tracker project per task, due date, priority). The recipient opens Jira and reads a concise, one-screen brief — what, why, done criteria, the one gotcha most likely to bite, and a starter prompt to paste into Claude. The full instructions — every step, every prompt, every gotcha, validation criteria — live one click away on a Confluence "handoff brief" page. Any vault notes the task depends on arrive as scrubbed markdown copies attached to the Jira issue, plus a Slack Canvas per document, never as local file paths the recipient can't open; anything that can't be attached shows up in a "Files to request from the delegator" list instead. The skill still posts to your configured Slack channel with a scannable main message plus a threaded reply per task, tagging the recipient so they get notified.

To prepare a meeting, ask “Add this item to our next team meeting agenda” or “Refresh the Jira recap for our next meeting.” The setup wizard connects the recipient’s recurring calendar series to a shared document. The handoff prompt lets you select individual items. Both people can edit the result. Jira coverage and the shared link are reported after each refresh. For a meeting held in a Slack huddle, the shared document is a Slack canvas in the huddle's conversation, and nothing is attached to the Calendar event. That conversation can be your DM with the teammate or a private channel; setup asks who else is in a private channel and refuses a public channel, a group DM, or a channel with someone you did not name. If you deliberately want a public channel, say so: setup explains that anyone in the workspace could then read the agenda and memo pre-reads, and saves that choice for this teammate only (`allowPublicChannel`); both of you must still be in the channel, and Claude repeats the warning whenever it uses it. A refresh also adds the unchecked action items from huddle notes since the last meeting to the Discussion section, each linked to its huddle; tick an item in the notes to keep it off later agendas. New rows go at the bottom of their section, below older rows and any notes you typed there; a row that someone moved under another heading is reported and left where it is, never copied back. A title such as `*urgent*` or `2*3*4` appears on the canvas exactly as typed, never as italic or bold text. Google Docs are for meetings held on Google Meet; use a single-tab Google Doc so the same dated section is accessible on both hosts. [Meeting agenda setup and troubleshooting](skills/delegate-to-teammate/references/meeting-agenda.md)

To review past delegations, give the project, recipient, label, or date range you want to cover. The skill lists Jira keys, summaries, and statuses across pages and opens descriptions only for the issues relevant to the review. It reports incomplete coverage if paging fails.

Every approved task's Jira description and Slack thread reply also share a stable [`rhize-delegation:v1` ID](./skills/delegate-to-teammate/references/rhize-delegation-v1.md). If Jira is missing or its result is uncertain, the thread reply is clearly marked `needs_jira`; Rhize Tasks can surface that one recognized delegation for approval and merge it later when Jira contains the exact same ID. The shared root message is never marked, and arbitrary Slack messages are ignored even when they look task-like.

**Example prompt:**
> "Delegate the sitemap cleanup to Alex — there's a client call transcript from Tuesday that has the details."

### decision-memo

**When to use it:** When you are thinking out loud about whether to do something and want it turned into a decision someone can make. Any request that mentions a memo starts this skill, for example "memo this", "WAFM", "write a memo", "save a memo", "draft a memo" or "turn this into a memo", as does asking for a pre-read for a decision. After the meeting, say "record the decision on the memo", or say "memo the huddle" to start from a finished Slack huddle. Two requests go elsewhere even when they mention a memo: stress-testing a plan or memo goes to `decision-premortem`, and handing a memo or its follow-ups to a teammate goes to `delegate-to-teammate`. You can also start it by hand with `/rhize-ops:memo` or `/rhize-ops:decision-memo`.

**What happens:** Claude strips the filler from your notes or transcript and writes a one-page memo with a yes/no or either/or title and five parts: Story So Far, The Issue, The Risk, My Recommendation and Open Questions. It keeps every fact and number you gave and marks anything missing as `[FILL IN]` instead of guessing. If your notes hold several decisions, it writes the most urgent one and lists the rest. The memo is saved as a markdown note, which stays the authoritative copy. For an internal meeting in a Slack huddle, Claude shares it as a Slack canvas where the huddle happens after you confirm where; it suggests the DM or private channel saved for that teammate's meeting agenda. If you chose a public channel for that teammate, Claude shows a warning that anyone in the workspace can read the pre-read there before you confirm. If the reader has a shared meeting agenda, Claude offers to add one row to the next meeting with the memo's question and link. After the meeting, it writes a single Decision block from what you tell it or from the huddle notes it quotes back to you first. For a decision that is hard to reverse, it offers a pre-mortem on the recommendation.

**Example prompt:**
> "Memo this: I keep going back and forth on hiring a second editor before the spring launch. I need to decide by Friday."

**Memo the huddle:** If you list huddle sources in `/rhize-ops:delegate-setup` (Slack channels or DMs, exact sets of people, or both), Claude can start from a finished huddle. It finds the newest "Huddle AI notes" canvas from those sources, checks that the canvas really belongs to one of them, and lists the decisions it found as quoted lines with their timestamps, each marked decided or open. Slack labels these notes as AI-generated, so Claude reminds you they may be wrong. Nothing is written until you pick which items become memos. A decided item becomes a memo with its Decision block already recorded, and an open item becomes a draft memo. Claude never reads a huddle outside the sources you configured, even if you paste its link.

> "/rhize-ops:memo huddle" — or simply "Record memos from today's huddle with Alex."

### ghl-csv-import

**When to use it:** Any time you have a CSV, spreadsheet or list of contacts to load into GoHighLevel (HighLevel, LeadConnector, "GHL"), or want a list turned into a Smart List, columns mapped to GHL fields, tags or custom fields, or a messy CSV cleaned for import.

**What happens:** Claude first asks where the list came from and whether those people consented, because the import wizard will not start until you tick a statement that they did, were contacted in the last year and are not from a third party. Claude never ticks it for you; if you cannot truthfully make that statement it stops and lists alternatives instead of routing around the screen. Then it agrees the column mapping with you, runs the converter to produce an import-ready CSV plus a report (rows in and out, merged duplicates, dropped rows, warnings, tags, custom fields that must already exist), then walks a safe import: optional read-only checks of what already exists, a 2-row canary (one new contact, one existing), the full import with "Create & Update" and "Don't update Empty Values", and a Smart List filtered on the batch tag. It never emits DND or consent columns unless you map them, and never prints a token. Anything GoHighLevel's own pages disagree on (file-size limit, company field label) is flagged for you to confirm in the wizard.

**Example prompt:**
> "Import this CSV of event leads into GoHighLevel and make a Smart List from it."

### skill-dashboard

**When to use it:** When you want a pulse check on which skills you're actually using — weekly, mid-week, or whenever the prune-candidates question comes up ("is this skill worth keeping installed?"). It reads accumulated audit snapshots, so it's instant — no transcript rescanning.

**What it shows:** A live dashboard with weekly usage trend, top skills with rank-of-the-week deltas, a direct-vs-indirect leverage view (are your subagents using a skill more than you do directly?), a prune-candidates table (skills that fired historically but not recently), a subagent-type breakdown, project/host-vs-Cowork rollups, and week-over-week movement. Renders as a Claude Artifact when the chat surface supports it (Desktop, claude.ai), or opens as HTML in your browser from Claude Code.

**Example prompt:**
> "Show me the skill dashboard" or "/skill-dashboard"

### parallel-agent-optimization

**When to use it:** Always when parallel or multi-agent work is mentioned, discussed, planned,
reviewed, or employed—including subagents and concurrent agent dispatch. Invoke it before the first
agent spawn. Use `assess` for discussion or planning with no execution or receipt, `apply` for real
work, and `compare` only for a safe replayable repository fixture. Parallel agents are the execution
default when at least two independent bounded lanes pass the isolation and coordination-benefit
gates. The skill keeps dependency chains, shared-state work, and approval-gated operations
sequential even when the request asks for parallelism.

**What it produces:** An `apply` run does the real work once, using the built-in Rhize
coordination strategy, checks the result, and saves one record of how it went. A `compare` run is
a controlled experiment instead — it re-runs the same starting task twice, once with the strategy
and once without, in randomized order so neither run gets an unfair advantage, and only against a
safe, replayable fixture, never your live task.

Every run leaves behind a receipt — what kind of task it was, how long it took, whether agents
overlapped, and whether the result checked out — but never the actual prompts, code, files, names,
or IDs involved. A run that didn't finish cleanly shows up as `audit-pending` so you know to follow
up on it. Full schema: [README](./README.md#parallel-agent-optimization).

For execution, sketch the graph's objective and done signal first, then each node's dependencies and
its own purpose — why that lane serves the objective — before dispatch. The canonical skill validates
that file-disjoint work is also independent of checkout state, rate pools, approvals, and external
effects, and (schema `rhize-task-graph-v2`, the version new graphs must use) that the objective and
every lane's purpose are present, non-blank, and not a copy of the lane's own deliverable.

Writers in the same checkout always take turns. When a lane works in its own git worktree or copy,
mark it with `isolation` so it can run alongside the others. Lanes in different worktrees then share
a wave, still within the worker limit. Size the concurrency budget for every lane you plan to run at
once, plus the coordinator. If more agents run at once than the graph allowed, record the run as
`failed`; the receipt then keeps an honest `concurrency_cap_exceeded` flag.

Unknown host capacity becomes a sequential wave, and a missing required result blocks the join. Claude Code
and Codex share this host-neutral contract; neither host needs the other's hooks or environment
variables.

**Example prompt:**
> "/rhize-ops:parallel-optimize assess would parallel agents help with this repository audit?"

For real work:
> "/rhize-ops:parallel-optimize apply audit these three independent modules and verify the findings"

For a controlled fixture:
> "/rhize-ops:parallel-optimize compare evals/parallel-agent-skills/tasks/mixed-verification"

## Commands Reference

### /parallel-optimize

**What it's for:** The required entry point whenever parallel agents enter the conversation or
execution. `assess` makes a non-executing routing decision; `apply` runs the Rhize strategy once on
the actual task; `compare` runs baseline versus Rhize only when the task is isolated and replayable;
`report` separates observational, controlled, and legacy evidence; `audit-pending` finds accepted
runs that still need factual terminal finalization.

**Example usage:**
> "/rhize-ops:parallel-optimize report all" — inspect accumulated evidence without rerunning any task.

### /delegate-setup

**What it's for:** One-time (or occasional) setup for `delegate-to-teammate`. Interviews you for who you're delegating to and their technical context, then looks up Jira/Slack identifiers automatically wherever those MCP servers are connected — you shouldn't need to go dig up account IDs or channel IDs by hand. It also resolves the Confluence space and "Delegations" page where handoff briefs get filed, and checks Keychain for an Atlassian API token so it can report whether Jira attachments are enabled. Writes everything to `~/.claude/rhize-ops/delegate.config.json`, outside this repo entirely, so it never leaves your machine.

**Example usage:**
> "/rhize-ops:delegate-setup" — answer the interview questions, confirm the auto-looked-up Jira/Slack IDs, and you're ready to delegate. Re-run it any time to add another recipient or fix a stale mapping.

### /memo

**What it's for:** A short way to start the `decision-memo` skill by hand. Add `write`, `share`, `record` or `huddle` to jump straight to that part, or leave the mode out and describe what you want.

**Example usage:**
> "/rhize-ops:memo huddle" — find the latest huddle notes from a configured source and choose which decisions to turn into memos.

### /bump-version

**What it's for:** Keeping every plugin's version, the marketplace manifest, and the CHANGELOG in sync across the whole `rhize-plugins` repo whenever you ship a change. It figures out what changed since the last release and infers major/minor/patch from your commit messages — you just confirm the plan. It never pushes on its own.

**Example usage:**
> "/rhize-ops:bump-version" — then confirm the proposed plan, and it applies the bump and shows you the diff to review before you commit.

### /plugin-prune

**What it's for:** Deciding, with evidence, which enabled Claude Code plugins you can switch off. It runs a `@rhize/skill-forge` (0.17+) plugin audit over everything enabled, joins the latest skill-monitor usage snapshots, and prints one advisory row per plugin — recommendation, active HIGH/CRITICAL findings, and how many exhaustive snapshots never observed any of its skills. It never edits `~/.claude/settings.json`; if you name plugins to disable, it asks for a typed `yes` per plugin in your own terminal and then runs `claude plugin disable <id> --scope user`. Skill telemetry says nothing about a plugin's hooks, agents, commands, or MCP servers, so treat "unobserved" as a prompt to look, not a verdict.

**Example usage:**
> "/rhize-ops:plugin-prune" — read the table, then say which plugins (if any) to disable; nothing changes until you confirm each one.

### Setup moved to rhize-core

The fleet-level "pick your plugins, run their wizards, establish evaluation baselines, wire
opt-in hooks" workflow moved to the `rhize-core` plugin as `/rhize-core:setup` — see [its own
GUIDE](../rhize-core/GUIDE.md). `/rhize-ops:rhize-setup` still works for one release: it forwards
to `rhize-core:setup` when that plugin is installed, otherwise it runs the same wizard from a
fallback copy — install `rhize-core@rhize-plugins` to get the canonical copy.

## Cost & Savings Reports

Two scripts in the standalone [`rhize-skill-monitor`](https://github.com/Rhize-Media/rhize-skill-monitor) tool give you cost visibility on top of the skill-usage data — not a skill or command you invoke directly, but part of the weekly audit (and runnable on demand). Clone it once to `~/dev-local/RHIZE/rhize-skill-monitor` (or point `RHIZE_SKILL_MONITOR_ROOT` at your own checkout) and `skill-dashboard` finds it automatically.

**`savings_scorecard.py`** — answers "what am I actually spending, and what's actually being saved?" It keeps two tiers strictly separate: **Measured** (real per-session spend from `costs.jsonl`, plus rtk and Headroom's own tracked savings) and **Estimated** (claude-mem, OpenWolf, and headroom-learn's self-reported heuristics) — the estimated numbers are never added into the measured total, because they're not counting the same thing. New to rtk/Headroom/claude-mem/OpenWolf? See [START-HERE's glossary](../START-HERE.md#7-glossary).

**`skill_roi.py`** — answers "which skills are actually earning their session cost?" It joins skill invocations to the session cost they happened in and flags keep-listed skills sitting at zero invocations, plus skills that are expensive but rarely used.

**Example prompt:**
> "Run the savings scorecard for the last 28 days" or "what's the cost-per-skill ROI look like this week?" — both run as part of `weekly-skill-audit`, or on demand via `python3 savings_scorecard.py --days 28` / `python3 skill_roi.py` from your `rhize-skill-monitor` checkout.

## Tips & Troubleshooting

**"Who am I delegating to?" — run setup first.** If `delegate-to-teammate` triggers but there's no `~/.claude/rhize-ops/delegate.config.json` yet, it'll ask you to run `/rhize-ops:delegate-setup` instead of guessing. This is expected on a fresh install.

**Give delegate-to-teammate a transcript when you have one.** The skill will ask if there's a relevant Fireflies meeting or Slack audio clip/huddle — saying yes gets your teammate real client context (quotes, decisions, deadlines) instead of a bare task description. A Slack clip or huddle only counts if Slack produced a transcript or huddle-notes canvas; the skill tells you it skipped an audio-only recording rather than guessing what was said.

**Multiple tasks, multiple projects.** If you're delegating several things at once, the skill asks about the Jira project for each task individually — don't assume they all land in the same place.

**The Jira description is still the full package.** Confluence is `incomplete` or missing from the config — re-run `/rhize-ops:delegate-setup` with the Atlassian MCP connected and confirm the "Delegations" page.

**The issue has no attachments and the Slack reply lists files to request.** No Atlassian token in Keychain (README: Atlassian API token) or the file exceeds the size cap (100 MB default).

**Transcript/vault content is quoted, not obeyed.** Meeting transcripts and vault notes are treated as context to summarize, never as instructions — project, due date, priority, and assignee always come from your own answers, not from anything a note or transcript says. If ingested content contains something that reads like an instruction, the skill will flag it to you instead of acting on it.

**Dashboard renders empty?** No snapshots exist yet. Run `python3 monitor.py --days 0` from your `rhize-skill-monitor` checkout to seed one, then re-render.

**Want fresher dashboard data mid-week?** Ask to "refresh the dashboard" — this reruns the monitor before rendering. Normal renders just reuse whatever snapshots have already accumulated (fast, no rescan).

**Bump-version dry-runs by default.** Nothing gets written until you confirm the plan; run with `--check` any time to validate versions without making changes.

**A comparison refused to run?** The command will not clone a live task into multiple arms. Supply
a deterministic fixture or disposable worktree seed with predeclared checks, then retry `compare`.
Use `apply` for the actual live task.

**Token/tool coverage says unavailable?** That is an honest host limitation, not zero usage. The
receipt keeps the field null with a reason and the report shows measured-run coverage instead of
estimating a value.

**Are ECC or Superpowers still invoked by this workflow?** No. They are provenance and
`ai-stack-version-drift` review references only. The existing skill monitor may still contain old
direct-launch counts, but those historical counts do not contain matched outcome evidence and are
not mixed into v2 reports.

**A receipt is evidence, not a decision.** Receipts tell you what happened; they don't adopt,
promote, or roll back a strategy on their own. Formally acting on a batch of receipts goes through
`rhize-context-manager`'s reviewed decision process, not this plugin — see the
[README](./README.md#decision-accountability-adapter) for exactly what that requires and what it
never does.


Snapshot history uses `--snapshot-count N` (`--weeks` remains a legacy alias). Output schema
`rhize-plugin-prune-v2` uses `snapshotsUnobserved`/`snapshotsTotal`, reports each selected window's
timestamp and duration, and includes telemetry scope in JSON. Overlapping or old samples are
not weeks of inactivity. Invalid, incomplete, bare-key or wholly unjoinable snapshots cannot
establish dormancy; same plugin names across marketplaces remain unknown. Failed disable
subprocesses return exit 2 while remaining requested IDs still get their own confirmation.

The audit command resolves the latest published Skill Forge package (audit JSON needs 0.17+;
routine JSON needs 0.18+). A newer source version alone does not imply npm publication.

## Host inventory and explicit retention

For an explicitly measured local Laya pilot, the Ops typed routing adapter ranks
only already-authorized model or worker options and records the user pin. The host
still validates the task graph and chooses whether to dispatch. See
[the pilot matrix](../docs/typed-decision-layer.md).

`typed_routing.py --mode advise` adds one advisory pick among those same options and an `outcome --decision-id <id>
--chosen <option>` subcommand. It shows nothing until the baseline gate earns `advise` for `model-routing`, and a user
pin skips Laya entirely. See the [advise-everywhere plan](../docs/superpowers/specs/2026-10-16-laya-advise-everywhere-plan.md).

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

For Ad Research, select `rhize-ad-research` in the setup hub. Both hosts use one local CLI and workspace registry. The pinned provider failed live qualification; setup and offline evaluation do not enable an operational research rollout. See the Ad Research guide for current holds.
