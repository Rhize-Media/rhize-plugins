# procedural-memory — User Guide

## What problem does this solve?

An agent re-solving a task from scratch every time it comes up is slow and inconsistent — the
same n8n deploy guard, the same vault tagging script, the same PDF-to-markdown conversion, each
recomposed fresh instead of reused. The `procedural-memory` registry keeps proven, working code
for tasks like these, each one carrying a real safety contract (what it needs, what it touches,
how it's been verified). This plugin is how you reach that registry from either Claude Code or
Codex: find the right artifact, run it with the registry's trust/health gates intact, or add a new
one once you've captured working code worth reusing. A second, deliberately separate skill can
Functionize repeated CLI usage into an inert proposal for measurement without adding anything to
that registry.

For a scheduled job, give recall the consumer name and the expected output. Check the
writer against that reader in isolation. For example, if it watches for `summary.json`,
try a valid summary and the same bytes under a different name. Preserve the results
with the procedure's verification evidence and hold an incompatible match.

Claude Code provides the four `/procedural-memory:*` registry commands and advisory session hooks.
Claude Code and Codex share the `procedural-memory` and `functionize` natural-language skills through
self-relative launchers. Slash commands remain Claude-specific; where Codex enables the native
hooks, Stop also recognizes session-bound Codex command completion records. Hook enablement and
trust remain host-controlled.

## When to reach for what

- **"Build a reusable graph workflow" / "add dynamic tasks with finished criteria"**
  → use `graph-workflow-builder`. It freezes the goal, named acceptance checks, template
  permissions and budgets; builds/validates by default; and runs only when requested.
  Dynamic membership is admitted atomically from approved templates, then checked at its
  parent barrier and final integrated join. Subscription-native workers each own a worktree.
  It requires a runtime with `graph validate`/`graph workflow`; an older CLI is unavailable,
  never a reason to use an API fallback. See the [skill](skills/graph-workflow-builder/SKILL.md).
  Completion requires evidence, integration and capture. Quota, missing evidence, failed
  children and unresolved effects remain incomplete/failed. Publishing/approval rules persist.

- **"Functionize this repeated CLI pattern" / "compile a safe wrapper proposal"**
  → use the `functionize` skill. `mine` reads and redacts local history shapes, `generate`
  compiles one candidate manifest, and `review` records a digest-bound decision. The result is an
  inert proposal only: no registry entry, trust, approval, promotion, verification, or target
  execution is created. A later registry action is a separate request through `procedural-memory`.
  *Example: "Use Functionize to compile repeated `git status` usage into an inert proposal."*

- **"Has this been automated before?" / "is there already a tool for X?"**
  → `/procedural-memory:recall "<task description>"`. Returns ranked hits with similarity
  score, trust tier, health, and success rate — not just a name. A hit that's `unreviewed` or
  `degraded` is flagged, not silently offered as safe to run.
  *Example: "Recall a proven artifact for deploying an n8n workflow safely."*

- **"Show my recipe review queue" / "record this recipe decision"**
  → use Functionize `recipe-status --ledger <path> --json` or `recipe-review`. Record only the
  human's explicit decision for that bundle; never infer approval, reviewer identity or risk
  acknowledgement. Inspection and review do not stage or promote anything.

- **"Stage this approved recipe as a skill"**
  → use procedural-memory `recipe-stage`, after that explicit staging request. It creates
  documentation only and remains unverified. Promotion and execution are separate requests.

- **"Run the registry version of X"**
  → `/procedural-memory:run <name> [args]`. Registry-only — never a caller-supplied path.
  Refuses if the artifact's content digest, trust tier, or health don't clear the gate; the
  refusal names the exact reason and how to fix it. This plugin will never quietly add a
  bypass flag on your behalf — that decision is yours.
  *Example: "Run vault-tag-merger with --dry-run first."*

- **"I just wrote something reusable — add it to the registry"**
  → `/procedural-memory:promote <path>`. Verifies the artifact's provenance shape (no hardcoded
  paths, no literal secrets), classifies its trust tier statically, commits, and indexes it.
  Does **not** run the smoke test — the artifact lands `unverified`, not `ok`.
  *Example: "Promote registry/skills/apply-client-tags into the registry."*

- **"Is this artifact actually still healthy?" / recovering a self-quarantined artifact**
  → `/procedural-memory:verify <name>`. Re-runs the sandboxed smoke test and every declared
  assertion, and is the only command that ever sets a real `health=ok`/`health=degraded` with
  a fresh `last_verified` date. Add `--offline` to recover an artifact that self-quarantined
  during an offline run, without needing a live Postgres connection.
  *Example: "Verify n8n-safe-deploy — I think it self-quarantined."*

## The session automatically notices when you might have something to promote

Stop confirms completion before surfacing a candidate. Codex needs a matching native session and
an explicit terminal command exit code: success is surfaced, failure rejected, and missing or
ambiguous evidence stays pending. Queue updates preserve malformed/unrelated lines and concurrent
appends. Surfacing is advisory and never promotes or verifies a registry artifact.

Functionize is not connected to this promotion nudge. Proposal compilation stops at its own output
directory; the hooks do not register, trust, approve, promote, verify, or run it.

In Claude Code, you don't have to remember to run `/procedural-memory:promote` right after writing
something reusable. Four advisory hooks run in the background: a SessionStart hook that exports
`PROCEDURAL_MEMORY_PLUGIN_ROOT` for Bash tool calls (Claude Code does not export
`${CLAUDE_PLUGIN_ROOT}` to the shell), the two candidate-capture hooks, and a separate async hook
(`functionize-capture.py`) that feeds the `functionize` skill's agent source — see below. Codex
does not wire these Claude Code hooks; invoke the shared skill explicitly when you want to recall,
run, promote, or verify.

- Every time a Bash call in your session matches a known test/build command (`pytest`, `npm
  test`, `cargo test`, `go test`, `vitest`, `tsc`, and a few others) and completes, it's quietly
  noted.
- When the session ends (or a turn finishes with nothing else pending), if anything was noted
  *this session*, you'll see a short summary: which commands passed, which files you wrote or
  edited alongside them, and a reminder that `/procedural-memory:promote <path>` is there if you
  want to capture it.

This is a nudge, not an automation — nothing gets promoted, committed, or indexed on your
behalf. "Passed its test command this session" is not the same claim as "registry-verified";
only `/procedural-memory:verify` (or a fresh `/procedural-memory:promote`) ever makes the latter
claim. If you don't want to capture something, just ignore the nudge — nothing else happens.

**Feeding Functionize from an agent session.** Every successful Bash call also gets one line
(the raw command text, redacted later when mined) appended, in the background, to a local capture file
(`~/.local/share/rhize/functionize/agent-bash.jsonl` by default) — just the command text and its
two correlation ids, never any tool output. This is what lets
`bash scripts/functionize.sh mine <cli> --source agent` mine agent-run commands the way it mines
shell history, alongside Claude Code transcripts and Codex session files. It has nothing to do
with the promotion nudge above; opt out with `RHIZE_FUNCTIONIZE_CAPTURE=off`.

**Finding procedures worth keeping.** `bash scripts/functionize.sh recipes --since 30d --eligible-only`
ranks the multi-step procedures agents keep repeating, such as refactor-gate `prepare` then
`reconcile`, or a commit followed by `git show --stat`. A `possibly_covered_by` hint means a
registry artifact or learned skill already has those steps: reuse it rather than rebuilding it.
Export one with `--export <fingerprint> --proposal-dir <dir>` to get a review sheet. Promoting it into
the registry is still a separate, human-approved step.

**Procedures across multiple calls.** Add `--cross-call --max-calls 4 --max-glue 1` to `recipes`
to find adjacent-call procedures within a session. These flags bound the call window and intervening
exploration. Clean-subset eligibility may retain safe repeated calls while refusing unsafe
occurrences; unsafe steps never become safe merely because another call in the group is harmless.

**Review → stage → consider promotion.** Use the self-relative scripts from the named skill:

1. Functionize: `bash scripts/functionize.sh recipe-status --ledger <path> --json`.
2. Read the exported `REVIEW.md`, `recipe.json` and `review.json`. Obtain the human's decision,
   reason code, reviewer handle and approval risk acknowledgements for that exact bundle.
3. Functionize: `bash scripts/functionize.sh recipe-review <bundle> --ledger <path> --decision
   <approve|reject|defer> --reason-code <code> --reviewer <handle>`. For approve, valid codes are
   `steps_reviewed` and `useful_procedure`; use command help for reject/defer codes. The handle is
   informational, and general agreement is not a per-recipe decision.
4. Only after a separate staging request, procedural-memory:
   `bash scripts/procedural-memory.sh recipe-stage <bundle> --ledger <path> --name <slug>`.
5. Procedural-memory: `bash scripts/procedural-memory.sh recipe-stage --check <slug> --ledger <path>`.
   Changed bytes, a later reject/defer or stage conflicts are refusals, not reasons to bypass checks.
6. Only after a separate promotion request, procedural-memory:
   `bash scripts/procedural-memory.sh promote <reported-staged-path> --recipe-ledger <path>`.

Staging creates documentation-only files, not executable code. It does not grant execution approval
or healthy status. Keep registry verification and execution gates intact; do not try to run a
documentation-only recipe. Unsupported new commands refuse with exit 78 instead of silently
dropping the ledger or using an older path.

## Where your data lives

Procedural Memory notes candidates in your home folder; the scripts themselves live in the `rhize-skill` registry.

| Folder | What's in it | Safe to delete? |
| --- | --- | --- |
| `~/.claude/procedural-memory/` | Candidate queue | Yes |
| `~/.local/share/rhize/functionize/` | Captured repeated commands | Yes |

Override variables and the commands that create each folder: [README](README.md#where-your-data-lives).

## What this plugin is not

It doesn't retrieve past conversations or session history — that's claude-mem's job (its
search/recall skills). It doesn't build a knowledge graph over notes — that's `graphify`
(rhize-context-manager). If the request is "what did we decide last week," you want claude-mem.
If it's "is there working code for this, and can I just run it," you want this plugin.

Unified memory (a cross-plugin feature still being built) isn't wired up to this registry yet —
that adapter doesn't exist, so it correctly reports the procedural lane as unavailable rather than
guessing at what's in here. When it does land, it will only ever read through a versioned recall
contract, never scrape prose or query the registry's tables directly, and it still won't bypass
the normal digest, trust, health, or user-approval gates. See the [README](./README.md) for the
exact contract name.

It also doesn't implement pruning or deletion. `rhize-skill stale` (a read-only decay report) is
reachable directly through the launcher script if you want it; see
`docs/decisions/0001-no-prune-command.md` for why a `/prune` command was deliberately not built.

It doesn't dedupe promotions itself (that's already inside `rhize-skill promote` via the
skill-forge gate), and it can't make `skill-monitor` score what an artifact's script actually
does (that requires a Skill-tool call, and artifacts run as Bash subprocesses) — see the
README's "Governance & integrations" section if you need the detail behind either of those.

## Tips

- Trust the refusal messages. When `/run` or `/promote` refuses, the CLI names the exact field
  or check that failed and the remediation command — read it rather than asking this plugin to
  work around it.
- `/recall`'s similarity score is not a safety signal by itself. Always look at trust and health
  together with it before treating a hit as "the answer."
- If a command errors with a message starting `rhize-skill-launcher.sh: cannot find the
  rhize-skill CLI`, the registry CLI isn't built/discoverable on this machine yet — follow the
  remediation it prints (build it, or set `RHIZE_SKILL_BIN`). See this plugin's `README.md`
  ("How the CLI is resolved") for the full story.

## Troubleshooting

**"rhize-skill CLI is older than this plugin expects"** — the plugin was built against a newer
`rhize-skill` command surface than what's installed. Update the registry checkout
(`git pull` + reinstall) or point `RHIZE_SKILL_BIN` at a build that already meets the minimum.

**A refusal names "trust: ... was approved for digest X but the current digest is Y"** — the
artifact's code or provenance changed since it was approved. That's the registry working as
designed (an approval is bound to specific bytes, not a name/version forever) — someone with
context needs to re-review and re-approve; this plugin won't do that silently.

**Nothing meaningful comes back from `/recall`** — the registry may genuinely not have anything
close to the task yet. That's a real answer, not a failure; consider whether the task is worth
capturing and promoting once you've solved it by hand.

## Workflow discovery and content drafting

The `rhize-content-engine` skill is the canonical RHIZE article entrypoint on both hosts,
distinct from ECC content-engine. It selects local-draft or explicitly authorized CMS-draft
scope, uses fresh offline registry metadata, and requires validation plus canonical benchmark
capture. Full public publishing is unsupported. Changed graphs retain normal live-review,
health and digest-bound approval gates. The authored `content-engine-local` graph is staged
through `rhize-skill graph stage`; staging is not promotion or execution approval.

The skill requires a reader brief before outlining: audience, natural-language question,
practical outcome and evidence limits. Titles, opening answers, examples, SEO metadata and
requested social derivatives must serve that question. Its bundled
[reader-focused workflow](skills/rhize-content-engine/references/reader-focused-workflow.md)
includes framing examples and a pass/revise/hold review before handoff. Editorial correction
history stays in the private packet; material caveats and necessary disclosure remain visible.
This coordinator gate applies to manual and graph outputs without altering frozen registry graphs.

Context Manager records opportunities and explicit workflow decisions before composition.
Failed/partial outcomes remain separate from successful article benchmarks. Future manual
rows use `run bench-append --offline` through the launcher; never replay an existing legacy row
merely to obtain a newer receipt.
