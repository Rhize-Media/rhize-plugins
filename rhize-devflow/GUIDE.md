# rhize-devflow Plugin — User Guide

## Routing scope

Test-evidence routing retains `evidence` and `testing`; generic `review` no longer contributes a declared match. Regression-test evidence instructions and explicit-name routing are unchanged. This precision candidate passed the static routing harness; prospective paired real-traffic evaluation must still check false fires and legitimate recall.

This guide explains what the rhize-devflow plugin does, how its pieces fit together, and how to get the most out of it while building on Next.js/Sanity/Payload/Supabase stacks deployed on Vercel.

## What This Plugin Does

When a task needs stored credentials, use the `credential-access` skill. It starts with an
already authenticated service CLI, then uses an exact Keychain CLI lookup only if necessary.
Keep the value inside the consuming child process; report metadata only. Missing credentials
or OS consent stop that step rather than opening Keychain Access. Before renaming or deleting a Keychain item, list every reader of its name and verify each reader after the change; the skill's "Changing a credential name" section has the steps.

The auto-wired credential guard rejects explicit Keychain GUI selection/launch requests before
supported tools run, including during existing tasks. Codex must trust the current hook
definition first, and updated hosts must reload it. Verify both an allowed control and a
denied GUI request; an agent refusal before tool dispatch is not proof that the hook blocked
anything. Harmless native probe fixtures under `tests/rhize-devflow/fixtures/` record markers
and never execute supplied code or launch apps. Native proof and remaining coverage limits are
recorded in repository `STATE.md`. The guard cannot contain arbitrary encoded code or tools
that skip the hook path. Context Manager's separately activated credential workflow policy
can choose fixed CLI procedure guidance; it never clears this guard or grants permission.
The content/general measurement pilot remains in shadow. See the marketplace's
`docs/handoffs/credential-workflow-activation.md` for release and fresh-session verification.

rhize-devflow is Rhize's engineering control plane: the executable workflow that takes a change
from "what will this touch" through "does it pass" to "is it safe to ship" —

```text
impact-map → implement → simplify → check → review → release
```

— plus the production-grade development discipline Rhize expects around that spine: triaging and
root-causing a production error, keeping cache tags and query keys from drifting apart,
instrumenting code with Sentry the Rhize way, driving a real browser for acceptance testing, and
writing Sanity schemas and GROQ queries in house style.

It's for developers (and Claude, acting as one) who are shipping to production — not prototyping
in a vacuum. The plugin assumes real stakes: an unmapped change breaks an unexpected consumer, a
stale cache means a client sees wrong data, an uninstrumented error means nobody finds out until a
user complains, and a merge without an independent review is a merge nobody actually checked.
Every command and skill here exists to prevent one of those failure modes.

The plugin has two kinds of components, skills and commands — see
[START-HERE.md's glossary](../START-HERE.md#7-glossary) if those terms are new to you. All eight
overlay skills here (everything except `dev-flow-foundations`, which is pure reference) carry only
Rhize-specific policy or convention — they defer to the official `sentry:*`/`sanity:*` plugins and
the active browser tool's own skill for platform API reference. Commands (invoked explicitly, e.g.
`/rhize-devflow:check`) usually combine several skills and real tool calls (git, build commands,
browser automation, subagents).

## Where your data lives

Dev Flow keeps its working records in your home folder so every project and both hosts find the same state.

| Folder | What's in it | Safe to delete? |
| --- | --- | --- |
| `~/.claude/rhize-devflow/refactor-gate/` | Impact-map gate state | Yes, between tasks |
| `~/.rhize/test-evidence/` | Test evidence packets and receipts | Yes |
| `~/.local/share/rhize/plugin-updates/` | Automatic update helper and its status | Only after uninstalling the helper |

Override variables and the commands that create each folder: [README](README.md#where-your-data-lives).

## Getting Started

For installed Rhize updates, the coordinator installs the [automatic per-host helper](docs/plugin-update-safety.md)
without shifting existing native hook trust positions. Explicit `queue --reconcile` can archive
an obsolete unstarted queue; it cannot replace an active publication. The coordinator then reviews
native trust and queues approved versions. Codex can publish at a qualified idle boundary while retaining every
older cache version for open conversations. Missing turn IDs, unknown owners and legacy guards
wait for host closure; Claude also retains its native closed-host path. A resumed turn restarts
the quiet interval. No timeout declares an active chat idle, and no user Terminal handoff is
required. Native hook trust and fresh-session loading remain separate from source publication.
Dev Flow's missing-file fallback still denies tools and ends Stop handling without a retry loop.

If Dev Flow isn't installed yet, or you suspect a stale copy, see the [README's Install
section](./README.md#install) for the exact commands — the short version:

- **Claude Code**, marketplace already configured: `claude plugin install rhize-devflow@rhize-plugins`.
- **Claude Code**, updating: `claude plugin marketplace update rhize-plugins` then
  `claude plugin update rhize-devflow`.
- **Codex**: `codex plugin add rhize-devflow@rhize-plugins` (after `codex plugin marketplace add`
  once, the first time).

Then start a brand-new session (not a resumed one) — plugin caches only refresh at session
start. A quick way to tell it worked: ask "what `/rhize-devflow:` commands are available?" and
confirm you see `impact-map`, `simplify`, `check`, `test-evidence`, `review`, `mutation-check`, `browser-qa`,
`doctor`, and `devflow-setup` in the [Commands Reference](#commands-reference) below. If a command or skill is
missing after an update, run `/rhize-devflow:doctor` (or
`python3 "$CLAUDE_PLUGIN_ROOT/scripts/devflow.py" doctor` directly) — it names exactly what's
missing or stale — before assuming something is broken.

## Quick Mental Model

The control-plane sequence is the spine; eight overlay skills feed it or run alongside it:

| Stage/Cluster | Command or skills | Question it answers |
|---------|--------|----------------------|
| **1. Map** | `/rhize-devflow:impact-map` (backed by `dev-flow-foundations`) | "What already touches this area, and what's the intended change?" |
| **Post-implementation** | `/rhize-devflow:simplify` (backed by `simplify`) | "Can this exact change have fewer sources of truth or less duplication without changing behavior?" |
| **2. Validate** | `/rhize-devflow:check` | "Does this pass the tests and gates that actually apply to what changed?" |
| **Pre-review evidence** | `test-evidence`, `/rhize-devflow:test-evidence` | "Does this regression test protect behavior, an exact artifact, or only its current implementation?" |
| **3. Gate** | `/rhize-devflow:review` | "Is this safe to merge, and has someone other than me actually checked?" |
| **Release** | `completed-branch-promotion` | "The work is done and authorized; what exact PR/deployment sequence ships it safely?" |
| **Production errors** | `error-lifecycle-management`, `sentry-instrumentation` | "How do I instrument this so I find out when it breaks, and how do I triage it once it does?" |
| **Data-mutation consistency** | `data-mutation-consistency`, `/rhize-devflow:mutation-check` | "Will this mutation leave the cache and the UI in sync, or will someone have to hard-refresh?" |
| **Browser acceptance** | `chrome-devtools-mcp`, `/rhize-devflow:browser-qa` | "What does this actually look like/do in a real browser — network, console, accessibility, layout, performance?" |
| **CMS house style** | `sanity-development` | "What's the Rhize-opinionated way to model this in Sanity?" |

Session lifecycle (`/start`, `/done`, `/context-hygiene`) is owned by the paired
`rhize-context-manager` plugin, not this one — `/done` there delegates code-change review to
`/rhize-devflow:review` when Dev Flow is installed and code changed this session.

## Adding optional Skylos evidence

Use Skylos when static defect hints would help inspect a Python/JavaScript/TypeScript change.
Follow [setup and interpretation](docs/skylos-evidence.md), pass the same explicit base as review,
and save the report outside the target checkout. Review findings against each impact-map invariant;
retain incomplete coverage and unavailable execution as gaps. A clean report cannot approve a
release or establish that a regression test protects behavior.
An exited process leader is reaped before one cleanup retry on macOS. A persistent signal
denial remains an unavailable result, never a clean report.

## Skills Reference

### Optional Ponytail companion

Install `ponytail@ponytail` for both hosts and use its full default mode. Foundations defers the
implementation simplicity ladder to `ponytail:ponytail`; simplify and review use
`ponytail:ponytail-review` as advisory complexity input. All six upstream skills remain available.
See [setup, routing and conflict rules](docs/ponytail-integration.md). Explicit scope, behavior,
required checks and release policy remain constraints. The companion is optional.

### dev-flow-foundations

**When it activates:** You mention "design patterns", "workflow optimization", "prevent regression", "anti-patterns", "dependency mapping", "impact map", "CodeGraph", "component registry", "why did this break again", or want to set up durable development guardrails.

**What it knows:** Six foundational workflow problems and their fixes — CodeGraph-first (a local
indexed map of a codebase's symbols and call paths, in place of grep; see
[glossary](../START-HERE.md#7-glossary)) structural discovery paired with semantic impact mapping, a component/function registry to stop duplicate components from being built, context hygiene principles (CLAUDE.md as a <200-line router, not an essay), regression prevention (root-cause first, never patch blind), anti-pattern detection at write-time rather than at review, and a skill-refinement pattern for turning a repeated fix into a formal skill.

**How to use it effectively:**
- Run `/rhize-devflow:impact-map` before implementing or materially changing a feature, bug fix, refactor, schema, migration, cache path, authorization rule, or cross-repository contract — it uses CodeGraph for the current call/dependency surface, then records only the semantic delta, invariants, risks, and acceptance tests a graph cannot express.
- After implementation, the same command reconciles the completed graph and diff against the map — cleanly (`IN_SYNC`), with noted deviations worth a second look (`IN_SYNC_WITH_EXCEPTIONS`), or blocked until the map and the diff actually agree (`OUT_OF_SYNC`). A stale pre-change map is not completion evidence.
- Once reconciliation succeeds, the session closes that check out automatically — there's nothing for you to do. Editing more source afterward still invalidates it, and a genuinely new task always gets its own fresh check rather than reusing an old map.
- Ask "why does this keep breaking every time we touch it?" — it applies the regression-prevention protocol: root cause before fix, test before deploy.
- Ordinary Markdown notes in an Obsidian vault can be created or edited without an impact map, including notes in `Projects/` or other custom folders. Code, MDX, embedded repositories and plugin runtime files retain their existing checks; mixing code into a note patch still requires evidence.
- This is the reference layer behind the executable command, not a command surface itself — `/rhize-devflow:impact-map` (this plugin) implements the Dependency Graph foundation directly; `error-lifecycle-management` implements the Regression Prevention foundation as its triage workflow.

### simplify

**When it activates:** You ask to simplify, consolidate, deduplicate, reduce complexity, apply
React best practices, remove redundant state/Effects, or check whether recent work has a cleaner
behavior-preserving form.

**What it knows:** How to resolve the exact task diff, protect unrelated dirty work, review through
reuse/quality/efficiency lenses, and reject changes that weaken product behavior, authorization,
tenancy, audit, concurrency, accessibility, schemas, errors, or external side effects. Its
React/Next.js checks cover derived state, external-system Effects, Server/Client boundaries,
mutation refresh lifecycle, semantic controls, and evidence-backed memoization. It treats an
evidence-backed no-op as success and never rewrites an applied migration for cleanup.

**How to use it effectively:**
- Ask for edits when you want safe candidates applied and validated.
- Add "read-only" when you want a candidate report without source changes.
- Name a range or files when the task boundary is broader than the current session's changes.
- Run `/rhize-devflow:check` after applied simplifications and `/rhize-devflow:review` before a
  production release.

**Key insight:** Simplification is a behavior-preserving reduction, not a license for redesign.
Fewer lines are useful only when the resulting ownership and safeguards are at least as clear.

### test-evidence

**When it activates:** Tests changed, a change claims regression coverage, or you ask whether a test
actually protects behavior. It does not activate for cache/data mutation consistency.

**What it knows:** How to tell whether a test actually protects behavior — versus just an artifact
or today's implementation — and how to bind that judgment to the exact commit and files it was
made against; see [`docs/test-evidence.md`](./docs/test-evidence.md) for the full contract.
Without an explicitly selected usable local Docker image by sha256, execution remains unsupported.
The opt-in Python lane loads only the declared test file in a read-only snapshot, without network
or host credentials, and verifies container removal. Actual test-method assertion failures are
distinct from collection/import/setup errors and zero-test runs. Pytest counts the selected items
at collection completion, before pytest publishes its final session count. Package-script oracles can run
in the sandbox, but their failures cannot establish a killed mutant. Host execution is forbidden.
Receipts bind writer and adapter bytes plus the
packet, but do not attest against a malicious writer with the same user privileges.

**Example prompt:** "These new tests claim to prevent the query-key regression. Classify the
contract and produce test evidence before review."

### completed-branch-promotion

**When it activates:** Implementation is complete and you say "push to main", "push to dev and
main", or otherwise explicitly ask to ship/promote the completed feature or task branch.

**What it does:** Treats those phrases as the already-chosen release outcome, so it does not ask
you to restate the branch/PR menu. It verifies exact local and remote refs, protects unrelated
dirty work, runs the scoped simplify/check/review gates, publishes the task branch, uses a PR into
`dev` when the repository actually uses `dev`, verifies that deployment, then promotes through a
PR to `main` and correlates the exact production deployment and smoke checks. Repositories without
a `dev` flow use task branch -> PR -> `main`. A raw push or direct commit to a protected branch is
never the default meaning of "push to main".

Repository-specific manual/auto-push policy, migration order, merge method, deployment gates, and
an explicit different sequence still win. In a manual-push repository, either trigger phrase is
the explicit promotion authorization; without it, the skill does not invent permission. If Vercel
requires an authorized deployment commit author, the skill can use a content-neutral locally
authored release commit after verifying the local identity and identical tree, without rewriting
existing authors.

**Examples:**
- "The feature is finished. Push to main."
- "Everything is validated; push to dev and main."
- "Push to main, but skip dev for this repository-approved hotfix."

**Key insight:** This is the mutation-capable step after the read-only review gate. It builds on
Superpowers' generic branch-finishing mechanics, but Rhize owns the repository-policy-aware
promotion sequence and exact remote/deployment proof. If that maintained Superpowers skill is not
installed, promotion stops before mutation instead of duplicating its mechanics.

### error-lifecycle-management

**When it activates:** You mention an "error", "bug", "crash", "exception", "stack trace", "500/404", "timeout", "failed deployment", "production issue/incident", "memory leak", "bundle size", or say something is "slow" or "broken" — and especially when correlating an error spike to a recent deploy or commit.

**What it knows:** The full production error lifecycle for Next.js/TypeScript on Vercel — a decision tree for classifying an error as Runtime/Build/Performance, the Sentry → Vercel → GitHub correlation workflow (get the issue, check affected-user impact, correlate to recent commits, generate a fix), severity thresholds for triggering an incident response (>100 users affected, >20% performance regression, any data-corruption risk), and validation scripts for scanning error-handling and Server Action coverage.

**How to use it effectively:**
- Say "production is throwing 500s on checkout" — Claude runs the triage decision tree: identify source, fetch Sentry context, correlate to recent deploys, only then propose a fix.
- Say "did the last deploy cause this?" — it pulls Vercel deployment history and GitHub commits to correlate against the Sentry issue timeline.
- Say "check our error handling coverage" — it runs the validation scripts against Server Actions and React Query mutations to find silent-failure gaps before they hit production.

**Key insight:** This skill is the "respond to what Sentry told you" half of the pair. If you're writing the instrumentation itself (the try/catch, the span, the log line), that's `sentry-instrumentation` — this skill picks up once an alert has already fired.

### sentry-instrumentation

**When it activates:** You want to "add Sentry", "capture exception", "add tracing/spans", "instrument" an API call or user interaction, or "set up structured logging" in app code.

**What it knows:** Rhize's house conventions for the three pillars of Sentry instrumentation — `Sentry.captureException(error)` inside try/catch blocks, `Sentry.startSpan({ op, name }, ...)` for performance tracing on meaningful actions (clicks, API calls, nested operations), and `logger.fmt` template-literal structured logging with appropriate log levels (trace/debug/info/warn/error/fatal).

**How to use it effectively:**
- Say "add Sentry to this API route" — Claude wraps the risky operation in try/catch with `captureException`, rather than inventing an ad-hoc error-handling style.
- Say "add a span around this form submission" — it creates a `startSpan` with a descriptive `op` and `name` and attaches relevant attributes for later filtering in Sentry.
- Say "I need structured logs for this checkout flow" — it uses `logger.fmt` with variables rather than string concatenation, and picks an appropriate log level.

**Key insight:** This is the write-the-code companion to `error-lifecycle-management`, not a replacement for the official `sentry:*` plugin skills — for full per-framework SDK setup (installing the SDK, configuring `sentry.client.config.ts`, etc.) those official skills take over; this one is purely about Rhize's in-code instrumentation patterns once Sentry is already wired up.

### data-mutation-consistency

**When it activates:** You report "stale data", "not updating", "cache", "revalidate", "mutation", "optimistic update", "data is out of sync", "had to hard-refresh" — or when reviewing React Query, Server Actions, Payload hooks, or Sanity writes.

**What it knows:** How to keep cache tags (`revalidateTag`/`revalidatePath`) aligned with frontend query keys (React Query key factories) across Next.js + Vercel + Supabase/Sanity/Payload, a 0–10 scoring system for any given mutation (≥9.0 passing, 7.0–8.9 warning, <7.0 critical), sub-skills auto-detected from `package.json` for React Query mutations and Payload CMS lifecycle hooks, and cross-layer validation that catches a backend cache tag that doesn't match any frontend query key (the classic cause of "I had to hard-refresh to see my change").

**How to use it effectively:**
- Say "why isn't this update showing up without a refresh?" — Claude reasons about whether the mutation revalidates the right cache tag and whether the frontend query key factory actually matches it.
- Say "review this Server Action" or "check this mutation" — it scores the mutation against required elements (typed client, error handling, cache revalidation) and recommended ones (optimistic UI, rollback logic) via `/rhize-devflow:mutation-check`.
- This skill is advisory. `/rhize-devflow:mutation-check` reports gaps with a score, never edits source or adds a TODO comment — use `--fix-plan` for a proposed-changes report to apply yourself.

**Key insight:** The skill's real value is the *cross-layer* check — most mutation bugs aren't "forgot to revalidate," they're "revalidated tag X but the query key factory reads tag Y." That mismatch is invisible unless you're checking both sides at once.

### chrome-devtools-mcp

**When it activates:** You ask specifically about Chrome DevTools MCP tool names/parameters, connecting to a running Chrome instance, or MCP-level configuration/troubleshooting for that server. General "test in the browser" / "check performance" / "debug this page" requests go through `/rhize-devflow:browser-qa` instead — that command detects whichever browser capability is actually connected (Chrome DevTools MCP is one candidate, not an assumed default) and this skill supplies the DevTools-protocol mechanics only when that server is the active one.

**What it knows:** The Chrome DevTools Protocol tool surface via the official Puppeteer-backed MCP server — input automation (click, fill, drag, upload), navigation (multi-tab), performance tracing (Core Web Vitals — LCP, FID/INP, CLS), network inspection (request/response detail, CORS diagnosis), console/DOM debugging (screenshots, accessibility snapshots, arbitrary JS evaluation), and device emulation for responsive testing.

**How to use it effectively:**
- Ask "check the performance of my dashboard page" or "why is my login form failing silently" — these route through `/rhize-devflow:browser-qa`'s scenario list.
- Ask specifically "what's the Chrome DevTools MCP tool for X" or "why won't the DevTools MCP server connect" — this skill's own reference and troubleshooting docs take over.

**Key insight:** This is the mechanics layer behind one candidate implementation of `/rhize-devflow:browser-qa`, not a general browser-testing entry point — reach for `/rhize-devflow:browser-qa` for the acceptance workflow itself.

### sanity-development

**When it activates:** You're working in a Sanity codebase — writing or reviewing `defineType`/`defineField` schemas, GROQ/`defineQuery`, Studio structure, stega/visual editing, or a Sanity-powered Next.js frontend.

**What it knows:** Rhize's opinionated layer on top of Sanity's own best practices — model what things *are*, not what they *look like* (`heroStatement`, not `bigHeroText`); always use `defineType`/`defineField`/`defineArrayMember`; named exports only; `SCREAMING_SNAKE_CASE` for GROQ query constants; clean stega values with `stegaClean` before any logic comparison; prefer string-list fields over booleans and arrays over single references; never delete a field with production data (deprecate it instead); and the `defineLive` + `useCdn` rules for when to hit the CDN vs. bypass it (drafts, ISR webhooks, static-param generation always bypass).

**How to use it effectively:**
- Ask "create a schema for a testimonial" — it reaches for `defineType`/`defineField`, named exports, and a data-focused field name, not a presentation-focused one.
- Ask "write a GROQ query for published posts" — it produces an explicit projection (no `{ ... }` spreads), a `SCREAMING_SNAKE_CASE` constant name, and filters ordered so indexed fields (`_type`, `defined()`) run first.
- Ask "why isn't my draft content showing in preview?" — it checks whether the client is using `perspective: 'drafts'` with `useCdn: false`, since CDN reads never see unpublished content.

**Key insight:** This layers Rhize house style on top of the official `sanity:*` plugin — defer to that plugin for exhaustive API reference and version-specific docs; reach for this skill for the opinionated conventions (naming, boolean avoidance, error-handling pattern with safe fallbacks) that keep Sanity code consistent across Rhize projects.

## Commands Reference

### The control-plane sequence

#### /rhize-devflow:impact-map

**Usage:** `/rhize-devflow:impact-map` (no flags — describe the change in the prompt)

Maps a change before implementation, then reconciles the completed diff against the same
evidence. CodeGraph (when an existing healthy index is present) is authoritative for current
structural truth — symbols, callers, tests, dependency paths. The map itself is authoritative
for intended change — business behavior, invariants, planned symbols, operational effects, risks,
acceptance criteria. After implementation it confirms your actual changes matched the map —
cleanly, with noted deviations, or it blocks completion until they agree.

The always-loaded command stays at 500 words or fewer. Load
[`docs/impact-map-reference.md`](./docs/impact-map-reference.md) only for the full template,
multi-repository examples, context-pack bridge, fallback details, troubleshooting, and failure
modes; the compact command retains every required section, gate command, and reconciliation verdict.
Read saved private plans in the checkout that holds them. Git diff evidence covers tracked source,
while ignored plans are verified directly from the filesystem.

For material implementation/refactor/simplification prompts, the installed plugin enforces this sequence in
`auto` mode. Trusted orchestrators can invoke the same prompt hook with
`--activation-policy required --task-kind implementation` when task intent is already known and
issue-style prose would not match the selector. The control condition omits Devflow entirely;
the activation contract adds no runtime `off` switch to weaken an installed gate. The existing
documented emergency operator bypass remains separate.

The global ECC observer's exact background learning prompt does not request
an impact map. Appending a development task, running from a Git checkout or
forcing implementation mode retains the normal gate. A pending receipt still
blocks source writes, including in the observer directory.

Only a person's prompt arms the gate. A turn the host starts by itself (a background-task or
subagent hand-back, a system note) never does; it is recognised by the host's own envelope
tags or the exact wording of its hand-back notice, and any text beside an envelope still arms. For an unattended run (`claude -p`, a scheduled
job) the launcher sets `RHIZE_REFACTOR_GATE_AUTO_ARM=off` in its own environment, in the wrapper
script or launchd plist, so the launch prompt arms nothing; receipts that already exist stay
enforced. The switch is ignored when a Claude settings file declares it under `env`, and the
gate denies the plain ways a session could set or persist it (best effort, not a sandbox). Details: [README](./README.md#unattended-runs).
It allows the plan to be written, then blocks source edits until the command's `prepare` step has
validated the persisted map, queried every existing healthy CodeGraph index (or recorded the
fallback), and read any component registry. After source changes begin, commit/push/merge and
normal completion stay blocked until reconciliation confirms the diff matches the map — the gate
parses each shell command and blocks only a commit, push, or merge that would actually run, so a
command that merely mentions one in quoted text or a heredoc document passes; see the
[README](./README.md#doctor-evidence-and-refactor-gate-clis) for the exact verdict names. The
receipt is shared between Claude and Codex. New receipts keep only the prompt hash, activation
policy/fixed reason code/task kind, exact available source identity, active handler-invocation counts, and append-only phase
events; they do not retain raw task text.

**When the gate blocks you — what each message means and what to do.** The gate is five hooks
around one receipt file per workspace (`~/.claude/rhize-devflow/refactor-gate/`); every message
below names the next command, and `python3 "$CLAUDE_PLUGIN_ROOT/scripts/refactor_gate.py" status
--workspace <repo>` always tells you which state you are in.

| You see | It means | Do this |
| --- | --- | --- |
| `source edits require a prepared refactor-evidence receipt` | Your prompt was classed as material work and no map has been prepared yet | The first source-write hook prepares a single recent, complete map that includes the active `Preparation ID:` and `Discovery query:` lines. For missing or ambiguous maps, persist one under `.claude/plans/<name>.md` (with the five required sections) and run the exact `refactor_gate.py prepare --workspace <repo> --plan <that file> --query "<same query>"` command shown by the hook. |
| The same message on a Bash command (`Blocked paths:` names the files) | A shell command would write source while no map is prepared: a redirect, `tee`, `sed -i`, `cp`/`mv`, `git apply`, or a Python/Node heredoc or `-c` write | Same as above. Writes to scratch or `/tmp`, ignored build output, docs, and plans are not blocked |
| PostToolUse: `source changed while no impact map is prepared: <paths>` | A command the static check could not read (a script, `bash -c`, `npm run …`) changed source while the receipt was `pending`. The edit already happened | Stop editing source, write the map naming those files, `prepare`. The receipt keeps the pre-edit snapshot and the recorded paths, so `reconcile` requires them in the map |
| `impact map must be stored inside the workspace` | The `--plan` path is outside `--workspace` | Keep the map in the workspace. For a linked worktree, a map in its primary checkout (for example the orchestrator's `.claude/plans/`) is also accepted |
| `impact map changed after preparation; run prepare again` | You edited the map after preparing it (every source write is blocked until you do) | Run `prepare` again — it keeps the original baseline, so nothing already implemented is lost |
| `actual changed files are missing from the impact map: <paths>` (from `reconcile`) | Files changed that the map never named | Add those paths to the map, `prepare` again, then `reconcile` |
| `commit/push/merge requires a reconciled refactor-evidence receipt` | Source changed since `prepare` and you have not reconciled, or the receipt is still `pending` and the tree holds a non-exempt change | Follow the command the message prints. `pending` with no source edited under the receipt: `dismiss --workspace <repo> --if-unedited --reason "<why>"` (it refuses if source changed). A `git merge --ff-only` is held only by a modified or staged tracked file. Otherwise run `reconcile --workspace <repo>`; a leading `cd <other-repo> &&`/`cd <other-repo>;`, a `git -C <other-repo> …`, or a `--git-dir=`/`--work-tree=` flag is checked against *that repo's own* receipt — use a literal path. A shell variable or command substitution in the path, any further `cd` after the leading one (even separated by another command), a subshell (`(cd … )`), or `pushd` is ambiguous and keeps the payload's own cwd instead; a `cd`/flag target that isn't a real Git repo also falls back to cwd |
| Stop hook: `implementation changed after preparation but has not been reconciled` | Same as above, at the end of a turn. Since 2.25.4 it fires only for sessions that wrote under the receipt, plus any Stop without a `session_id` and receipts with no recorded owner (older receipts, or ones reached only through an `OUT_OF_SYNC` reconcile) | `reconcile`, then finish; if subagents are still writing, expect to reconcile again. A session that never wrote there is not blocked by another session's open receipt |
| `the refactor gate's switches (RHIZE_REFACTOR_GATE*) are set by the operator's launcher` | A command or write would set or persist a gate switch from inside a session | Do not retry in another form. Mentioning a switch (a search, documentation, a commit message) is allowed; setting one is the operator's job, in the launcher |
| `this receipt is not unedited` (from `dismiss --if-unedited`) | Source changed since the receipt was armed, or that cannot be established (no recorded starting tree, a local commit no remote has, a stash made since, a repository or worktree created afterwards, assume-unchanged or skip-worktree index entries) | Write the map, `prepare`, `reconcile`; or, for a real false positive, a plain `dismiss --reason` |
| `reconcile` says `no prepared impact-map receipt exists` | A reconciled receipt was closed as `completed` when a turn ended | Run `prepare` again (new baseline from the current tree), then `reconcile` |
| A release or write is blocked but `status --workspace <repo>` says `reconciled` | A cwd outside any repo matched a stale receipt at `/` written by an older version | Clear the stale file: `refactor_gate.py status --workspace /` then `dismiss --workspace /`, or delete it from `~/.claude/rhize-devflow/refactor-gate/`. Since 2.20.4 the gate refuses to arm at the filesystem root and ignores any root receipt |

Plan files under `.claude/plans/`, standard context Markdown files (`CLAUDE`, `AGENTS`,
`STATE`, `CURRENT_SPRINT`, `README`, `ROADMAP`, `GUIDE`, `CHANGELOG`, including nested files),
config files (`.json`, `.yaml`, `.toml`, lockfiles, ignore files), and prose under `.planning/`,
`docs/`, `claudedocs/`, `.claude/analyses/` or `.codex/analyses/` (`.md`, `.markdown`, `.txt`, `.rst`) are exempt from this source gate.
Git-ignored files that Git does not track (runtime output, caches) are exempt on native and shell
writes alike while the receipt is `pending`; a tracked file is gated whatever the ignore rules say.
Executable files and MDX in those documentation directories remain gated, as do mixed source
and context edits. The same classification applies to write, reconciliation, and release checks.
An untracked nested repository or worktree (for example `.claude/worktrees/<agent>/`) is not a
change in the parent repository, so it does not block a docs-only commit there.
To set a receipt aside deliberately, run
`refactor_gate.py dismiss --workspace <repo> --reason "<why>"`; `RHIZE_REFACTOR_GATE=off` in the
environment is the emergency bypass, and both leave a record. Bash commands whose text contains a
release command (`git commit`, `git push`, `git merge`) are checked even when they only write a file
that quotes those words — use the Write/Edit tools for such content.

**Examples:**
- "Map the impact of adding a `refundStatus` field to the order schema before I touch anything."
- "Reconcile the impact map against what actually changed" (after implementation).
- "Build a local context pack from this persisted impact map" (optional when
  `rhize-context-manager` is installed). The bridge passes the plan explicitly, records only
  hash/count provenance, preserves CodeGraph health semantics, and falls back to `rg` without
  initializing an index.

#### /rhize-devflow:check

**Usage:** `/rhize-devflow:check` (invoke mid-implementation, no flags)

Evidence-driven mid-implementation validation. Builds a deterministic evidence packet
(`devflow.py evidence --json`) — changed files, protected-file matches, declared package
scripts, package manager, impact-map status — then selects checks *only* from repository
instructions and known-safe declared checks. For an existing CodeGraph index, the packet trusts
the CLI's read-only pending-change/index-state report and uses timestamps only when that status is
unavailable; documentation files CodeGraph does not parse therefore cannot make a current index
look stale. Known-safe declared package-script names are `test`, `lint`, `typecheck`, `build`,
`schema`, and `codegen`. Never runs shell text parsed from a README, commit message, or generated
report. Runs focused tests first, then repository-mandated broader gates. Returns `PASS`,
`PASS_WITH_WARNINGS`, or `BLOCKED` with the exact evidence table.

**Examples:**
- "Run check — the failing test for refund calculation just started passing."
- "Check this before I pause for the day."

#### /rhize-devflow:simplify

**Usage:** `/rhize-devflow:simplify` followed by an optional range, file list, focus, or read-only
instruction. Run it after implementation and before the final `check`/`review` gates.

Reviews the exact task diff through reuse/consolidation, quality/correctness, and efficiency
lenses. A candidate lands only when it preserves product behavior and keeps authorization,
tenancy, audit, concurrency, accessibility, error, schema, and external-side-effect contracts at
least as strong. React/Next.js checks favor derived render values over mirrored state, Effects only
for external synchronization, narrow client boundaries, and evidence-backed memoization. It may
edit only when the surrounding request already authorizes edits; it never grants commit, push,
merge, deploy, migration, or external-write authority. A verified no-op is a successful outcome.

**Examples:**
- "Simplify the code from this task, apply only behavior-preserving improvements, and rerun the
  relevant tests."
- "Review `origin/dev..HEAD` for consolidation opportunities, but don't edit anything."
- "Check these React changes for redundant state or Effects before review."

#### /rhize-devflow:test-evidence

**Usage:** `/rhize-devflow:test-evidence` with one to three explicit regression claims and a local
run-spec boundary. Run it before `/review`, never from inside review.

The command classifies each claim and digest-binds its invocation. An explicitly selected local
Docker image enables an isolated package-script oracle or exact-file Python/Node test before review.
Only the Python harness classifies assertion failures for mutation evidence.
Dirty/protected/stale inputs, unavailable isolation, setup errors,
empty suites or unverified cleanup cannot support a regression claim. No host execution,
image pull or authority change occurs. See
[`docs/test-evidence.md`](./docs/test-evidence.md) for the full lifecycle and verdict contract.

**Example:** "Run test evidence for the exact cache-key bug these two tests claim to prevent."

#### /rhize-devflow:review

**Usage:** `/rhize-devflow:review` (invoke before merge/push/release)

The read-only production merge/release gate — the executable successor to the retired
`rhize-review` workflow (the repo-root compatibility adapter was removed in 2.20.0). Resolves
the exact base/head comparison range from explicit intent and
Git evidence (never assumes the default branch is the merge target), builds a risk map across
deployment/data/security/authorization/billing/migration/cache/external-write categories from
actual diff evidence, routes only the specialist reviews that risk map calls for, and requires an
independent skeptical reviewer for any non-trivial change (a disclosed cold review if none is
available). It clears you to merge (`PASS`), hands back a fixable punch list to close first
(`FAIL_WITH_FIXABLE_GAPS`), or stops and asks a person to weigh in (`FAIL_REQUIRES_HUMAN`). Never
commits, pushes, merges, or deploys. The actual ship step stays separate and is executed by
`completed-branch-promotion` only when the user or repository auto-push policy authorizes it.

**Examples:**
- "Review this before I merge to main — target branch is `dev`, per the repo's push policy."
- "Run review for the migration in this PR."

### Overlay commands

#### /rhize-devflow:mutation-check

**Usage:** `/rhize-devflow:mutation-check PATH...` | `--all [--focus <entity>]` | `--fix-plan [--priority P0|P1|P2] [--file <path>]`

Read-only data-mutation consistency check, replacing the former `mutation-analyze` /
`mutation-check` / `mutation-fix` split. `PATH...` is a fast scoped check with an inline score and
present/missing required elements; `--all` is a full-codebase sweep that writes a report to
`.claude/analysis/mutation-report-{date}.md`; `--fix-plan` writes a proposed-changes report to
`.claude/analysis/` without touching source. There is no `--add-todos`/`--apply` — this command
never edits files.

**Examples:**
- `/rhize-devflow:mutation-check app/actions/players.ts` right after editing it.
- `/rhize-devflow:mutation-check --all` for a full sweep before a release.
- `/rhize-devflow:mutation-check --fix-plan --priority P1` to get a fix plan after `--all` flags issues.

#### /rhize-devflow:browser-qa

**Usage:** `/rhize-devflow:browser-qa` (describe the URL/flow to exercise in the prompt)

One scenario-driven browser acceptance workflow, replacing the former `browser-help` /
`browser-debug` / `browser-perf` / `browser-test` split: functional path, console/network errors,
accessibility smoke, responsive layout (mobile/tablet/desktop presets), and performance (only on
request or when the change plausibly affects load/render). Detects whichever browser capability
is actually connected in the session rather than assuming a specific named MCP server, and
degrades explicitly (reports scenarios as unavailable, never fabricates a result) when none is
available.

**Examples:**
- "Run browser QA on `http://localhost:3000/checkout` after this form change."
- "Check performance on the dashboard page — I added a heavy chart component."

#### /rhize-devflow:devflow-setup

**Usage:** `/rhize-devflow:devflow-setup`

Interview-driven setup wizard that establishes the per-machine `.claude/*.local.md` tenant-file
convention — see the [README](./README.md#rhize-devflowdevflow-setup--local-tenant-file-convention)
for what the convention is.

**Examples:**
- "Set up the local tenant-file convention for this repo — new client project."

### Deprecated commands

`browser-debug`, `browser-help`, `browser-perf`, `browser-test`, `mutation-analyze`, and
`mutation-fix` are one-line deprecation adapters during the 2.12.0 compatibility window — invoking
one just tells you the canonical replacement rather than running any workflow itself. See the
[README's migration table](./README.md#migration-table) for the full old→new mapping. They will be
removed no earlier than Dev Flow 3.0.0.

## How the Skills and Commands Work Together

**The control-plane sequence is the backbone.** `/rhize-devflow:impact-map` maps a change before
implementation and reconciles it after; `/rhize-devflow:check` validates the in-progress work
against deterministic evidence; `/rhize-devflow:review` gates the actual merge/push/release
decision. Each stage expects the one before it to have already run, but none of the three commits,
pushes, or deploys. `completed-branch-promotion` owns that separate, explicitly authorized,
repository-governed action.

**Session lifecycle bookends live in the paired plugin:** `rhize-context-manager`'s `/start`,
`/done`, and `/context-hygiene` own session state. `/done` there delegates code-change review to
this plugin's `/rhize-devflow:review` when Dev Flow is installed and code changed this session —
otherwise it discloses a local fallback checklist rather than silently skipping review.

**Foundations feed the control-plane commands:** `dev-flow-foundations` is the reference layer,
not something you invoke directly — its dependency-graph pattern is exactly what
`/rhize-devflow:impact-map` executes, and its regression-prevention protocol (root cause before
fix) is what `error-lifecycle-management`'s triage workflow follows.

**Instrumentation feeds triage:** `sentry-instrumentation` is how the code gets Sentry coverage in
the first place (captureException, spans, structured logs); `error-lifecycle-management` is what
runs once one of those instrumented errors actually fires in production, correlating it against
Vercel deploys and GitHub commits.

**Mutation and browser overlays sit alongside the spine:** `/rhize-devflow:mutation-check` and
`/rhize-devflow:browser-qa` are scenario-driven acceptance checks you reach for during
implementation or as part of `/rhize-devflow:check`'s broader validation — not replacements for
it. `data-mutation-consistency` and `chrome-devtools-mcp` are the reference knowledge behind each.

**Test evidence is a separate pre-review lane:** use `/rhize-devflow:test-evidence` when changed
tests claim to prevent a regression. It distinguishes observable behavior from exact artifact and
structural contracts, then binds the classification and declared oracle to the exact Git state.
The current runner reports execution unavailable, and `/review` treats that packet as unsupported;
neither surface runs a mutant. This is intentionally separate from `/mutation-check`, which audits
cache and data-write consistency.

**Sanity development stands alongside, not inside:** `sanity-development` doesn't feed a slash
command in this plugin — it's pure reference knowledge Claude applies automatically whenever
you're editing schema or GROQ files in a Sanity codebase, the same way `sentry-instrumentation`
applies automatically when you're adding error tracking.

## Tips for Getting the Best Results

The optional local Laya pilot can rank legal tool-risk and approved browser QA
candidates after current evidence is recorded. It does not run a browser action,
clear a check, or approve release. See [the pilot matrix](../docs/typed-decision-layer.md)
and [the source-bound adapter](docs/typed-checkpoint.md).

**Run `/rhize-devflow:impact-map` before touching code on anything non-trivial.** The default-on
`auto` gate enforces that rule for explicit material-change prompts; an orchestrator with an
explicit implementation task kind can select `required` for wording-independent enforcement. If it classifies a genuinely
read-only task incorrectly, use the printed `dismiss --reason` command so the exception remains
reviewable; do not disable the gate silently.

**Use `/rhize-devflow:check` as a habit, not a one-time gate.** It's fast enough — evidence-driven,
no arbitrary command execution — to run every time a meaningful unit of change lands, not just
right before `/rhize-devflow:review`.

**Don't skip `/rhize-devflow:review` because `check` passed.** A green `check` is necessary but
not sufficient — it validates the in-progress change, not the shippability of the diff as a whole.
`review`'s independent-reviewer requirement exists specifically because the session that authored
a change is a bad judge of its own work.

**Decision previews do not replace release authority.** After review, an authenticated coordinator
may map the accepted Git/PR/deployment evidence and current policy/approval into
`rhize-context-manager`'s typed decision preview. Dev Flow never writes a second ledger and an
offline preview cannot be recorded or published; it cannot merge, deploy, or update Jira.

**Mention the platform when it matters for mutation work.** "Check this mutation" triggers a
generic pass; "check this Payload afterChange hook" or "check this React Query mutation" lets the
skill apply the sub-skill-specific checks (Payload's `afterDelete` cache invalidation vs. React
Query's rollback context) instead of only the generic ones.

**Pair `/rhize-devflow:browser-qa` with a running Sentry investigation.** If
`error-lifecycle-management` surfaces a client-side error, running browser QA on the same
URL/action is usually the fastest way to reproduce it live and see the console/network state
Sentry's stack trace alone doesn't show you.

**Be specific about viewport and device for browser QA's responsive scenario.** The default
presets (mobile/tablet/desktop) cover the common case; name an exact width/height if you need
something else.

## Troubleshooting

**A command or skill is missing after install/update:** Run `/rhize-devflow:doctor` (thin
adapter over `python3 "$CLAUDE_PLUGIN_ROOT/scripts/devflow.py" doctor`) — it validates
manifests, canonical commands, referenced assets, duplicate bodies, stale tokens, and
capability dependencies, and names exactly what's wrong instead of leaving you to guess.
Anything other than `HEALTHY` (plus
informational findings) means the plugin cache is stale — re-run
`claude plugin marketplace update rhize-plugins` then `claude plugin update rhize-devflow`, then
start a fresh session.

**`/rhize-devflow:check` reports a gate as skipped/unavailable when you expected it to run:** It
only selects checks from repository instructions (`CLAUDE.md`/`AGENTS.md`) and known-safe declared
package-script names — if the script isn't declared under one of those safe names, or the
repository doesn't require it, `check` reports it as unavailable rather than guessing at a command
from a README or comment. Declare the gate explicitly in the repository's own instructions or
`package.json` if it should always run.

**`/rhize-devflow:review` asks you to confirm the target branch:** This happens when base
resolution came from a guess (default-branch fallback) rather than an explicit signal (a stated
PR/branch or a tracked upstream) — name the actual target branch or PR and re-run rather than
letting it guess, since the wrong base silently narrows or widens the diff under review.

**`/rhize-devflow:review` reports no independent reviewer ran:** This is disclosed, not hidden —
check the output for which limitation applies. A disclosed cold review still happened; it's
weaker than a genuinely independent pass, not a skipped step.

**Browser commands fail or hang:** The active browser capability isn't installed or isn't running.
For Chrome DevTools MCP specifically: install with
`claude mcp add --scope user chrome-devtools npx chrome-devtools-mcp@latest`, then re-run
`/rhize-devflow:browser-qa` — it detects the connected tool rather than assuming one.

**"Element not found" during `/rhize-devflow:browser-qa`:** The page hadn't finished rendering
before the action ran. Ask Claude to wait on the target selector before the click/fill — this is
the single most common cause per the underlying tool's own troubleshooting notes.

**Screenshots come back blank:** Usually a GPU/headless rendering issue. Try adding `--disable-gpu`
to the Chrome launch args, or drop `--headless` for a visible browser window if you're debugging
locally.

**`/rhize-devflow:mutation-check` reports a low score but the app "works fine":** A passing score
isn't about whether the happy path works today — it's about whether the mutation is guaranteed to
keep the cache and UI in sync under retries, concurrent edits, or partial failures. Treat the
report as a leading indicator, not a false alarm.

**Mutation fix plan references a cache tag you don't recognize:** Check whether a query-key
factory was renamed on one side (frontend) but not the other (backend `revalidateTag`) — this
exact drift is what the cross-layer validation is built to catch, and it's usually the actual root
cause of "I had to hard-refresh."

**`rhize-context-manager`'s `/done` runs a local fallback instead of delegating to review:**
Expected when Dev Flow isn't installed, or no code changed this session — it discloses the
fallback explicitly rather than silently skipping independent review. Install `rhize-devflow` if
you expected delegation to happen.

**Sanity schema or query changes aren't reflected in TypeScript types:** Run the typegen workflow (`sanity schema extract` then `sanity typegen generate`), and if VS Code still shows stale types, restart the TS server (Cmd+Shift+P → "TypeScript: Restart TS Server").

**Sentry captures fire in code but nothing shows up in the dashboard:** This skill only covers in-code instrumentation conventions, not SDK setup — check `enableLogs: true` is set in your Sentry init (required for `logger.fmt` calls to actually ship), and if the issue is initialization itself, defer to the official `sentry:*` skills for full SDK configuration.

**Heavier guard hooks (prewrite mutation check, protect-files, mutation/sentry-stale-data suggesters) don't seem to be running:** They're opt-in by design — all four ship under `hooks/` but nothing is auto-wired. See the README's Hooks section (or `setup/manifest.json`, which the `/rhize-core:setup` wizard in `rhize-ops` reads) for the full list and exact commands, and wire in the ones you want per-project rather than expecting them to fire out of the box.

To get Laya's next-action signal, run `scripts/typed_checkpoint.py --mode advise` at existing Dev Flow stages per the [typed checkpoint contract](docs/typed-checkpoint.md). The registry decides what is shown (shadow until earned) and it never changes obligations; `--mode shadow` is the observational receipt for measured pilots. Unavailable responses leave the incumbent workflow in force.

`/rhize-devflow:check` can also run fewer routine checks on a low-risk diff: it asks `scripts/check_plan.py plan` which
checks to run and re-verifies the plan right before the verdict. Docs-only changes swap the full test suite for affected
tests, and a diff without UI or logic files skips browser QA or mutation analysis. Protected paths (CI, auth, env, lockfiles,
migrations, infra) and anything release-stage always get the full list, and Laya (`check-relaxation`, shadow until earned)
can only keep it. See [check relaxation](docs/check-relaxation.md).

## Local inference admission

The shared Python transport keeps immediate admission by default. Background development
research may opt into at most 2,000 ms of admission waiting inside its existing request
deadline. The local service must support that header; no request is retried. Native routing
and operational deadline benchmarks retain their existing budgets and default admission.
Waiting and unavailable responses do not establish model speed, acceptance or earned authority.

## Conditional frontend development

Project briefs override upstream house styles, media/motion quotas and inspector scores.
The coordinator rechecks these constraints after skill loading and leaves unsupported facts unresolved.
Current component claims need source evidence, and disclosure motion must preserve collapsed-content accessibility.

`rhize-devflow:frontend-development` selects the relevant installed skill families for design,
UI implementation, motion and visual review. Taste supplies direction, Designlang extracts a
supplied reference, React Bits supplies current component source, Transitions handles ordinary
CSS motion, GSAP handles justified choreography, Impeccable supplies craft review, Unslop fixes one AI-looking screen in nine passes and stops, and Playwright
CLI is one browser adapter. Upstream skills remain independently installed; read their actual
host-discovered files/names, respect disabled state, and do not infer native invocation from disk presence.

To reproduce an animation from a reference, ask for Reanimate with the source, target interaction
or time range, and destination component. It measures and compares the motion using your existing
tools. Motion-only is the default; ask for exact visual matching only when you have rights to the
reference's fonts, images, code and assets. Supply a recording for login-walled pages, YouTube or
Loom. Install it globally in a separate setup task, with Bun, ffmpeg/Chromium and a fresh-session
invocation test; a downloaded SKILL.md alone does not establish runtime compatibility.

For an original scroll-led marketing or editorial experience, choose [Scrollcraft](skills/scroll-craft/SKILL.md)
through `frontend-development` or request the bundled skill by name. It plans the story and
verifies mobile, keyboard, reduced-motion and failed-media behavior using the existing app
and browser tools. It does not install the upstream engine, scripts or paid asset services.

Example: “Use Scrollcraft for a scroll-driven launch page. Keep our existing React stack, use
our licensed imagery, and verify the primary action works with reduced motion.”

Keep the existing design system and framework authoritative. Backend-only and mechanical
nonvisual changes skip this workflow. Substantive UI changes enter `review`'s UI risk category;
`browser-qa` observes affected states, screenshots, keyboard/focus and reduced-motion behavior.
Its output binds URL/build, viewport, action/state and observed result. Static detectors, local
performance traces and approved visual plans do not establish rendered-product or field acceptance.

`doctor` reports optional Designlang and Playwright CLI availability independently. The command's
frontend follow-up uses native skill discovery; CLI PATH checks do not prove enabled skills or
hook execution. See `evals/rhize-devflow/frontend_cases.json` in the source repository for the
manual cross-host case matrix; source contracts and native observations are separate evidence.

Native Node evidence uses an exact `node_test` file and a trusted test-summary driver. Optional
`snapshot_files` binds an explicit tracked dependency closure, including ancestor package metadata;
empty/skipped/incomplete tests remain unsupported. See [the evidence contract](docs/test-evidence.md).
