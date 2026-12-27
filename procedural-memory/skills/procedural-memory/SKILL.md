---
name: procedural-memory
description: >-
  Execute a proven artifact from the procedural-memory registry instead of recomposing a task.
  Use when the registry may already contain working code: recall ranks matches with trust, health,
  and success signals, while run stays registry-only, digest-checked, and trust/health-gated. Also
  use to promote a newly captured script or re-run an artifact's sandboxed verification. This skill
  executes code with a provenance contract; it does not retrieve past conversations or build vault
  knowledge graphs. Trigger on "is there already a tool for this", "run the registry version",
  "promote this script", "recall a proven artifact", "re-verify an artifact", or "has this been
  automated before". Also use for an explicit request to stage an already human-approved
  Functionize recipe as a documentation-only registry skill.
metadata:
  rhize:
    topics: [automation, workflow-patterns]
    stacks: []

---

# procedural-memory: execute proven registry artifacts

Wraps the `rhize-skill` CLI (Rhize-Media/procedural-memory) so a task that looks like something
already solved re-executes the artifact that solved it, instead of an LLM recomposing the
workflow from scratch. Every artifact carries a provenance contract — input schema, required
environment as *parameters* (never a baked-in path), declared secrets (Keychain references
only), a verification spec, and a trust tier — and `run`/`run --offline` refuse unconditionally
if the on-disk content digest no longer matches what was verified.

Claude Code and Codex use this same canonical skill and launcher contract; neither host gets a
weaker recall or execution path. Claude Code's slash commands and hooks remain host-specific;
Codex invokes this skill directly.

## This is execution, not retrieval — pick the right tool

| You want to... | Use |
| --- | --- |
| Re-run proven code that already does the task | **this skill** (`/procedural-memory:recall`, `/procedural-memory:run`) |
| Recall what happened in a past session/conversation | claude-mem's search/recall skills |
| Build or query a knowledge graph over vault notes | `graphify` (rhize-context-manager) |
| Store/retrieve general declarative facts | claude-mem, or the vault (`obsidian-second-brain`) |

If a request is genuinely "what did we do/decide before", that's claude-mem's job. If it's "is
there already working code for this, and can I just run it", that's this skill's job.

## All invocations go through the launcher, never a raw path

Use the self-relative `scripts/procedural-memory.sh` from this skill. It resolves the installed
plugin root and delegates to the canonical `scripts/rhize-skill-launcher.sh`, which finds the
`rhize-skill` binary portably (env override -> PATH -> known dev-machine default -> loud refusal)
and checks it is not older than this plugin expects before every call. Never construct or hardcode a
path to `rhize-skill` directly. Claude Code's slash commands continue to reach the same canonical
launcher through `${CLAUDE_PLUGIN_ROOT}` (substituted into command text at load time). From a Bash
tool call, that variable is not exported; use `$PROCEDURAL_MEMORY_PLUGIN_ROOT` instead, which this
plugin's SessionStart hook exports for the session:
`"$PROCEDURAL_MEMORY_PLUGIN_ROOT/scripts/rhize-skill-launcher.sh" recall "<task>"`.

```
bash scripts/procedural-memory.sh recall "<task description>"
bash scripts/procedural-memory.sh run <name> [args...] [--offline]
bash scripts/procedural-memory.sh promote <path>
bash scripts/procedural-memory.sh verify <name> | --cli <cli> [--offline]
bash scripts/procedural-memory.sh recipe-stage <bundle> --ledger <path> [--name <skill-slug>]
bash scripts/procedural-memory.sh recipe-stage --check <skill-slug> --ledger <path>
```

The four slash commands (`/procedural-memory:recall`, `/procedural-memory:run`,
`/procedural-memory:promote`, `/procedural-memory:verify`) are thin wrappers around exactly
these four calls — reach for this skill when the trigger is natural language rather than an
explicit slash command, and follow the same rules either way.

## The trust/health gate is not optional and not this skill's to bypass

- `promote` commits and indexes unconditionally but never executes the smoke test — it lands
  `health=unverified`, not `health=ok`. Don't describe a freshly promoted artifact as verified.
- `run`/`run --offline` refuse an `unreviewed` artifact unless it has a valid, digest-bound
  approval (`rhize-skill approve`, not wrapped by a slash command here — run it directly via
  Bash only if the user explicitly asks for a durable approval) or the caller passes the
  one-shot `--approve-unreviewed` bypass.
- **Never add `--approve-unreviewed` on the user's behalf.** Surface the refusal verbatim — it
  names the exact reason (trust, digest mismatch, degraded/missing/corrupt health) and the
  remediation command — and let the user decide whether to bypass or fix it.
- A passing exit code with a failing assertion is still `degraded`, never `ok` — report which
  specific assertion failed, not just pass/fail.

## Stage an approved recipe (explicit request only)

Use `recipe-stage` only after the human explicitly requests staging that recipe. Recipe discovery,
export, a review approval, and general agreement do not authorize this registry write. This is an
agent instruction; the launcher cannot authenticate user intent. The convenience alias maps to
`rhize-skill functionize-recipe-stage` after probing command support; older runtimes refuse with
exit 78. Existing raw CLI passthrough remains available and does not weaken the runtime gates.

The runtime requires the latest ledger decision to be approve for the bundle's exact digest.
It stages `SKILL.md`, draft provenance and a review marker without scripts or an execution block.
It records the stage, refuses conflicts/overwrites, and leaves the artifact unverified. Do not
hand-edit the registry, invent human review entries, or call this documentation-only output
verified executable code.

After staging, run `recipe-stage --check <skill-slug> --ledger <path>` to verify the files, stage
record and current ledger binding. Report failures, including changed bundle/staged bytes or a
later reject/defer. Promotion requires a separate user request and the ledger-bound command:

```bash
bash scripts/procedural-memory.sh promote <reported-staged-path> --recipe-ledger <path>
```

Use the exact staged path reported by the runtime. Promotion rechecks the recipe stage/ledger
binding and does not establish successful health verification or execution approval. Keep verification, digest-bound
approval and execution behind their existing gates; a documentation-only recipe has no runnable
artifact to smoke-test or execute. To inspect or record recipe decisions, use the separate
[`functionize` skill](../functionize/SKILL.md#human-recipe-decisions-and-review-status).

## Recall results carry their own honesty signal

`recall`'s output already reports trust, health, last-verified date, and success rate per hit —
surface all of it, not just the name and similarity score. A high-similarity hit with
`trust=unreviewed` or `health=degraded` is not a safe recommendation to run without saying so.

## Unified-memory adapter boundary

`rhize-context-manager:memory-context` may consume procedural metadata only through a supported,
versioned, machine-readable read contract (`rhize-procedural-recall-v1`). The adapter is recall-only:
it may expose artifact identity, trust, health, verification revision, and provenance as a
`procedure-reference`, but it never runs the artifact or turns similarity into execution authority.

`recall "<task>" --json` exposes that offline metadata contract on supported runtimes. It reads current
registry identities rather than the potentially stale embedding index. Use the supported metadata
adapter; an absent/older CLI remains `unavailable`. Do not scrape this skill, parse human CLI prose,
query registry tables directly, or call `run` as a fallback. Execution remains exclusively behind this skill's existing digest,
trust, health, and user-approval gates.

## Scheduled procedure reuse and capture

For a scheduled report or automation, include the consumer and its completion rule in
the recall query. Compare the candidate's outputs with the current reader before reuse.
Check the slot, time zone, run identity, exact filename or pattern, directory and
required terminal fields. A lifecycle writer may use a finish flag instead of a file.
A trusted digest and a successful process exit alone cannot establish compatibility.

At capture or revision, preserve the consumer rule and its revision in the procedure's
verification evidence. Exercise the real reader with isolated fixtures from the writer.
Cover the expected output, a renamed file with identical bytes, a wrong slot, a partial
write and a duplicate. Record observed results, including any condition enforced only
by the writer. Keep drafts outside the watched pattern. A missing check stays unverified.
On a mismatch, hold reuse, retain the original receipt and use the normal successor
process. Never repair a historical run by writing a new completion marker.

## Read the registry, never write to it directly

This plugin only ever talks to the registry through `rhize-skill`. Never hand-edit files under
`~/dev-local/RHIZE/procedural-memory/registry/` or its Postgres tables directly — that bypasses
the digest/provenance guarantees the whole trust model depends on. If a user wants to inspect
what's there, read the registry's own `README.md`/`STATE.md` (informational only) rather than
patching artifacts by hand.

## Workflow selection before composition

For repeatable multi-step content, reporting, deployment or document work, do one bounded metadata
lookup before composing a replacement. Use `rhize-content-engine` for RHIZE article requests.
Record reuse, adaptation, unavailable, no match, or a candidate for later capture through Context
Manager workflow selection. New candidates require observed repeatable steps and validation;
selection does not promote or authorize an artifact.
