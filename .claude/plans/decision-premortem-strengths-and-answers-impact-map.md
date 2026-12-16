Preparation ID: 61a0d8408083f01fa41f01fb
Discovery query: decision-premortem SKILL.md strengths section, loss tolerance and baseline inputs, stake-holding sources, bottom line, reruns and answers; consumers in rhize-ops README GUIDE openai.yaml, evals/business-premortem, ops-skill-evals quality contracts, skill map

# Impact map: decision-premortem weighs strengths and handles reruns and answers

Discovery used `grep -rln premortem` plus targeted reads with the query above (CodeGraph is not
installed in this cloud container; `command -v codegraph` returns nothing). The motivation is
generic: lessons from running the skill twice on a real decision. No detail of that decision
belongs in this repository.

## Current behavior and evidence
- `rhize-ops/skills/decision-premortem/SKILL.md` frames the decision, then runs five numbered
  sections (autopsy, verdict, rebuild, adversary, tripwires) and a deliver/audit step. It lists
  only failure modes; nothing records what the plan gets right. It asks up to three questions but
  does not name loss tolerance or an existing baseline as required inputs, does not flag sources
  with a stake in a claim, has no bottom line for skimmers, and says nothing about reruns or how
  to fold the owner's answers back into the note.
- `evals/parallel-agent-skills/ops-skill-evals.json` quality contracts for this skill match the
  phrases "hypothetical, not a forecast", "provisional", "revisit the rebuild", "residual risk",
  "Action on breach" and "does not authorize spending" (all preserved).
- `tests/rhize-ops/test_eval_coverage.py` asserts 8 skills, 4 positive routing cases for this
  skill and 28 quality contracts in total; routing depends on front matter `description` only.

## Intended semantic delta
Seven text changes to SKILL.md (body only):
1. Opening paragraph: record strengths before the autopsy.
2. "Flag contradictions" also flags sources with a stake in the claim.
3. New intake paragraph: loss tolerance and existing baseline when money or time is committed; a
   zero baseline is evidence; a missing one takes one of the three questions.
4. New `## Strengths` section before `## 1. Autopsy` (S-IDs, evidence, dependency mapped to a
   risk ID, no seller projections, double-edged facts go under risks, no padding; verdict weighs
   them).
5. New `## Reruns and answers` section before `## Deliver and audit` (stable IDs, what changed,
   verdict movement; answers recorded as dated supplied facts, carried through every section,
   revised in place, fired warnings called out).
6. Deliver: open with a bottom line; strengths before the autopsy and five sections in order.
7. Audit: each strength names its evidence and dependency.

Companion: rhize-ops README.md and GUIDE.md premortem sections; CHANGELOG.md bullet;
evals/business-premortem/README.md gains output-shape checks for the new sections (unrun,
labelled as such); version bump rhize-ops minor via `scripts/bump_version.py`; regenerated
managed files (skill map, catalog, rendered docs) as the scripts produce them. A copy of this
map is committed at `rhize-plugins/.claude/plans/` following the repository's precedent.

## Invariants and must-not-change boundaries
- Sequence autopsy → verdict → rebuild → adversary → tripwires and the five numbered headings
  unchanged; strengths sit before the autopsy, never between numbered sections.
- Front matter `name`, `description`, `metadata` unchanged (routing, description parity).
- Closing paragraph on what the skill does not authorize stays unchanged and last.
- Candour: strengths need evidence and a dependency; no drift into reassurance.
- All six quality-contract phrases still present.
- No other plugin touched; recorded eval pass files (`fable-*.md`) and the README's observed
  validation text not rewritten.

## Current structural touchpoints
- rhize-plugins/rhize-ops/skills/decision-premortem/SKILL.md (source)
- rhize-plugins/rhize-ops/skills/decision-premortem/agents/openai.yaml (read; generic prompt, no change expected)
- rhize-plugins/rhize-ops/README.md, GUIDE.md, CHANGELOG.md
- rhize-plugins/evals/business-premortem/README.md
- rhize-plugins/evals/parallel-agent-skills/ops-skill-evals.json (read only)
- rhize-plugins/generated/skill-map*.json, generated/SKILL-CATALOG.md, docs/README.md SKILL-MAP
  block (source hash and version flow through regeneration)
- Version files written by bump_version.py: rhize-ops/.claude-plugin/plugin.json,
  rhize-ops/.codex-plugin/plugin.json, .claude-plugin/marketplace.json,
  .agents/plugins/marketplace.json, CHANGELOG.md, rhize-ops/CHANGELOG.md

## Planned additions and deletions
- Additions: two SKILL.md sections, one intake paragraph, sentence edits; docs sentences; one
  changelog bullet; eval README checks for the new output shape; this impact map.
- Deletions: none.

## External and operational effects
- None at runtime: the skill is instructions only. Installed plugin caches pick up the change on
  the new version.

## Acceptance tests
- `## Strengths` precedes `## 1. Autopsy`; `## Reruns and answers` precedes `## Deliver and audit`;
  `git diff` on SKILL.md shows only the seven changes (plus re-wrap of touched paragraphs).
- `python3 -m pytest tests/rhize-ops tests/config-lint tests/skill-map tests/test_bump_version.py -q`
- Release checks from `.github/workflows/validate.yml`: `python3 scripts/validate_plugin_configs.py`,
  `python3 scripts/validate_skill_map.py --check-stale`, `python3 rhize-core/scripts/setup_artifacts.py --check`,
  render idempotence (`render_skill_map_docs.py` twice), `python3 scripts/bump_version.py --check --since main`,
  `python3 evals/parallel-agent-skills/scripts/evaluate_ops_skills.py`.

## Explicitly unaffected paths
- Every other plugin directory; other rhize-ops skills, scripts and tests; recorded eval pass files.

## Unknowns and confidence
- A live model forward pass on the revised skill (`claude plugin eval` or a bridge consultation)
  cannot run in this container; behavioral compliance with the new sections is unverified.
- Exact set of generated files changed by regeneration: known only after running the scripts.

## Implementation order
1. SKILL.md edits. 2. README/GUIDE/eval README. 3. `bump_version.py --plugin rhize-ops --level minor`,
then CHANGELOG bullet. 4. Regenerate skill map and rendered docs. 5. Tests and release checks.
6. Reconcile, commit (no push).

## Reconciliation (after implementation)
Repeated the `grep -rln premortem` discovery and targeted reads (no CodeGraph). Actual changed
paths: SKILL.md; rhize-ops README.md, GUIDE.md, CHANGELOG.md; evals/business-premortem/README.md;
rhize-ops .claude-plugin/plugin.json and .codex-plugin/plugin.json, .claude-plugin/marketplace.json,
root CHANGELOG.md (bump_version.py); root README.md catalog row, docs/README.md SKILL-MAP block
(render_skill_map_docs.py); generated/skill-map.static.json (build_skill_map.py; hashes and size
only); this map. Planned but unchanged: openai.yaml (generic prompt still correct),
.agents/plugins/marketplace.json, generated/skill-map.indexes.json, generated/SKILL-CATALOG.md.
All six quality-contract phrases present; front matter and closing paragraph unchanged.
Verdict: IN_SYNC_WITH_EXCEPTIONS — model behavior on the new sections is unverified (no live pass).

## Review follow-up (before merge)
An independent second-model review led to five wording changes: loss tolerance and baseline
feed the feasibility check and get question priority only when they could change the decision;
a strength states what must hold and gets a risk ID only where a selected failure threatens it;
the verdict section names the strengths it rests on, and the opening-paragraph sentence was cut;
reruns and answers revise the memo in place, with what changed inside the bottom line; answers
get evidence labels and every affected section is revised. README, GUIDE, the CHANGELOG bullet
and the eval checklist were aligned; version unchanged at 0.46.0. The invariants above still
hold. A second gate preparation covered this follow-up. No model pass has been run.
