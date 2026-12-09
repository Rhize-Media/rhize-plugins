# Skill-map routing harness

A reproducible, offline way to measure what a change does to the skill router
(`rhize-context-manager/hooks/lib/route-core.js`, `routeFromIndex`). It is an
instrument, not a tuning target: it runs the repo's real `routeFromIndex` and
`tokenize` over a fixed set of prompts and counts where each prompt routes. No
model calls, no network.

## What it measures

Every prompt is routed against a resolved router index: this checkout's
`generated/skill-map.indexes.json`, plus (private suite only, when your private directory holds
one) the third-party skills from your own `third_party_snapshot.json`, with up to 3 inferred tag
signals per third-party skill computed by the checkout's own `build_local_skill_map.py` against
its own `catalog/tags.json`. The public suite adds no third-party skills. Outcomes:

| Set | Rows | Outcomes |
| --- | --- | --- |
| eval positives | `evals/*/trigger_evals.json`, `rhize-context-manager/routing_cases.json`, `rhize-devflow/trigger_cases.json` and `skill-evals.json` cases with `expected` targets | `hit` (routed to the target), `wrong` (routed elsewhere), `silent` |
| eval negatives | the same files, "should NOT trigger skill X" | `false_trigger` (routed to X), `other_cross_plugin` (routed to a skill in a different plugin than X), `other_same_plugin` (a sibling in X's plugin, usually the intended route, so it is reported but never gated), `silent` |
| probes | `probes.json`: 17 author-written prompts using the vocabulary retired by the tag cleanup | `hit` / `wrong` / `silent` |
| long negatives | public: `long_negatives.sample.json`, about a dozen authored, obviously synthetic long prompts; private: your own `long_negatives.json` | `fire` (routed and not in the row's `acceptable` list or `expected` skill) / `acceptable` / `silent`. A row with `expected` (null = nothing may fire, or a skill id) is asserted exactly; misses are counted as `expectation_misses` |

Target names are resolved to `skill:<plugin>/<name>` ids from
`generated/skill-map.static.json`; a name that does not resolve to exactly one skill is
skipped and listed under `skipped` in `corpus.json` (all current skips are `command:`
targets in `trigger_cases.json`). SKILL.md trigger phrases are deliberately not mined.

`results.json` holds the summary, a per-plugin breakdown, the long negatives that fire
and one compact record per row (`id`, `target`, `top`, `outcome`), so two runs can be
diffed route by route.

## Two suites, one scorer

| Suite | Long negatives | Third-party skills | Baseline / thresholds | Results |
| --- | --- | --- | --- | --- |
| public (always runs, mandatory, what CI runs) | `long_negatives.sample.json` (authored) | none | committed `baseline.json` / `thresholds.json` | `--out` (default `out/`, git-ignored) |
| private (additional gate, `--private`) | your `long_negatives.json` | your `third_party_snapshot.json`, if present | your `baseline.json` / your `thresholds.json` (else the public one) | `<private dir>/results/` |

The private corpus is each user's own data, built from prompts in their own sessions. It lives
in an untracked directory outside any git repo, by convention
`~/.local/share/rhize/evals/skill-map-routing/`, and only its path is stored, in private config:
the environment variable `RHIZE_ROUTING_PRIVATE_DIR` (or `--private-dir DIR`). Nothing from it is
ever committed, and the private suite writes only into that directory.

| Path | Override | Contents | Created by | Safe to delete? |
| --- | --- | --- | --- | --- |
| `~/.local/share/rhize/evals/skill-map-routing/` (default) | `RHIZE_ROUTING_PRIVATE_DIR`, or `--private-dir DIR` / `init --dir DIR` | `long_negatives.json`, `thresholds.json`, optional `third_party_snapshot.json`, `baseline.json`, `results/` | `python3 evals/skill-map-routing/private_corpus.py init` | Yes; the private suite then cannot run until you rebuild it |

`init` uses that default when neither `--dir` nor the variable is set, but `run.py` only runs
the private suite when the variable (or `--private-dir`) names the directory, so export it after
`init`. The path is under your home directory and independent of the checkout, so every
worktree and both hosts use the same corpus.

Build it:

```bash
python3 evals/skill-map-routing/private_corpus.py init      # creates the dir (0700) + thresholds.json
export RHIZE_ROUTING_PRIVATE_DIR=~/.local/share/rhize/evals/skill-map-routing   # e.g. in ~/.zshenv
# add prompts from your own sessions; each is redacted before it is stored
pbpaste | python3 evals/skill-map-routing/private_corpus.py add --id own-001 --expected none
python3 evals/skill-map-routing/private_corpus.py add --id own-002 --prompt-file prompt.txt
python3 evals/skill-map-routing/run.py --private --update-baseline    # record your baseline once
```

Prompts are redacted before storage by `rhize-context-manager/scripts/pilot_redaction.py`
(credentials, emails, phone numbers and similar identifiers); still read each prompt before
adding it. `real_traffic.py dev-report` lists your routing misses from your own sessions as
counts only, which helps choose prompts worth adding. Tune private cutoffs (for example a
long-negative fire-rate ceiling) in the private `thresholds.json`, never in the repo.

Run the private gate on a candidate commit before releasing a routing change:

```bash
python3 evals/skill-map-routing/run.py --checkout ../wt-candidate --private --check
```

It runs the public suite first (mandatory), then the private suite; either failing fails the
run. A configured private directory without `long_negatives.json` is an error, not a skip.
`real_traffic.py --run-harness` adds `--private` automatically when `RHIZE_ROUTING_PRIVATE_DIR`
is set, and `tests/skill-map/test_routing_harness.py` then also runs your private suite.

## Run it

```bash
# whole public pipeline against this checkout; writes evals/skill-map-routing/out/ (git-ignored)
python3 evals/skill-map-routing/run.py

# the public gate (baseline.json + thresholds.json)
python3 evals/skill-map-routing/run.py --check

# another checkout (a lane worktree, a candidate branch): same prompts, that checkout's
# index, tag catalog, inference code and route-core
python3 evals/skill-map-routing/run.py --checkout ../wt-x --out /tmp/x

# route changes against the committed baseline, and the gates
python3 evals/skill-map-routing/run.py --checkout ../wt-x --out /tmp/x \
    --compare-to evals/skill-map-routing/baseline.json \
    --check evals/skill-map-routing/baseline.json
```

The corpus always comes from the repo that holds the harness, so every checkout is
measured on identical prompts. Individual steps, all usable on their own:

| Step | Command |
| --- | --- |
| corpus | `python3 build_corpus.py [--out corpus.json]` (deterministic; sorted keys, no timestamps) |
| resolved index | `python3 make_resolved.py --checkout PATH --out resolved_index.json --inferred-out inferred_signals.json` (third-party: `--third-party PATH\|none`, else the private dir's snapshot when configured, else none) |
| route | `node run_router.js <route-core.js> <index.json> <rows.json> <out.json>` (works against any checkout's route-core) |
| score | `python3 score.py --rows rows.json --routes out.json --results results.json` |
| route changes | `python3 score.py --compare A/results.json B/results.json` |
| inferred-signal diff | `python3 score.py --compare-inferred A/inferred_signals.json B/inferred_signals.json` |
| gates | `python3 score.py --check baseline.json --thresholds thresholds.json --results results.json` (exit 1 on any failed gate) |

`thresholds.json` lists the public gates: only independently specified requirements on public
inputs (no eval negative fires its target or another plugin's skill, every authored long-negative
case routes as `expected`, floors and ceilings on the authored eval and probe rows). A gate's
`value` is either a literal or `"baseline"`. Every `results.json` records the corpus hash
(`corpus_sha256`, short form `rows_sha`) and the scorer contract (`contract`). `--check` fails
when the corpus differs from the baseline's (`--allow-row-drift` downgrades that to a warning)
and always fails when the baseline was written under another scorer contract. Either way,
regenerate explicitly: `run.py --update-baseline` (public) or `run.py --private --update-baseline`.

## Committed artifacts

- `baseline.json`: on 2026-12-04 regenerated on public inputs only (the authored
  `long_negatives.sample.json`, no third-party snapshot, scorer contract 2). The earlier notes
  below describe the eval and probe rows; their long-negative and third-party parts referred to
  private inputs that were removed from the repo.
  Earlier: the 319-row corpus measured against unmodified routing source
  `846ba7ade6bf732834d4fd972e43d699643fe3a8` (2026-11-03). It retains all 301 prior
  assertions and adds 12 assertions for eight fresh requests: four package requests
  each require package selection and forbid email selection, plus four email revision
  and paraphrase requests. Package pairs are not independent samples.
  The earlier package-phrase candidate failed fresh validation. The repaired email-task
  evidence preserves all original 289 non-outreach outcomes and passes all 14 outreach
  positives plus 10 skill-specific negatives with unchanged strict gates. The original
  control retains its measured failures; it is not rewritten to match the candidate.
  The third-party snapshot and all case labels remain unchanged. The inferred baseline
  was refreshed from actual control A: its 21 changed skill entries predate this treatment;
  control A and repaired candidate D have identical inferred signals.
  On 2026-11-16, six Ad Research assertions were added and the same original control
  was remeasured. All313 historical control outcomes are unchanged; candidate versus
  current main also preserves every prior outcome. Inferred signals and thresholds
  are unchanged. The two new positive prompts are silent in this hook router; use
  explicit skill/command invocation. Native model selection is a separate mechanism.
  These are authored development checks, not real-world outcome evidence.
  On 2026-11-17, three public research brief assertions expanded the corpus to 322.
  Remeasuring original control `846ba7ade6bf732834d4fd972e43d699643fe3a8` preserves
  all 319 prior outcomes. Inferred signals and thresholds are unchanged. All three
  new rows are silent in both control and candidate: invoke the brief skill explicitly.
  On 2026-11-25, four Scrollcraft assertions expanded the corpus to 326.
  Remeasuring the same control preserves all 322 prior row results and the inferred
  signals. The new named request is silent in the control; the candidate routes it,
  while the three dashboard, reference-motion and ordinary-transition controls
  remain silent. Native host selection remains a separate check.
- `corpus.json`: the corpus as built from the repo, for review; `run.py` rebuilds it.
- `long_negatives.sample.json`: authored, obviously synthetic long prompts (no people,
  companies, places or real figures), each with its expected routing decision.
- `thresholds.json`: the public gates.
- `private_corpus.py`: builds your private directory and redacts prompts before storing them.

## Known limits

1. **Description-mining changes are measured against their own training set.** Eval
   prompts in `evals/*/trigger_evals.json` were authored to contain SKILL.md vocabulary,
   because `run_evals.py`'s keyword-drift check requires it. Any change that mines
   description text into router signals (trigger phrases, description keywords) will look
   good here because the prompts were written from that same text. Only tag, name and
   stem changes (aliases, tie-breaks, stemming, tag removal) are measured fairly. Use the
   long negatives and probes, which were written independently of the descriptions, to
   catch over-firing, and do not read an eval-positive gain from a description-mining
   change as evidence.
2. **The sample is small and skewed toward Obsidian and SEO.** About 70 positives and 110
   negatives, with several plugins at one to three rows. Treat differences of +/-3 rows as
   noise, and read the per-plugin table before generalising.
3. **Third-party recall cannot be measured from phrases.** There is no independent set of
   prompts for third-party skills (their descriptions are truncated, and quoting them is
   circular). Third-party skills enter only through your private snapshot. The harness can
   only diff the inferred signals (`inferred_signals.json`) between two runs and report which third-party skills gained or lost inferred tags; whether those
   tags would route a real prompt is not measured, apart from whatever the long negatives
   and eval rows happen to hit.
4. **Probes are author-written** and cover only the retired vocabulary. Passing them does
   not show general recall; failing them shows a specific regression.
5. **Long negatives measure over-firing only.** The public sample is a dozen authored
   prompts: it checks the mechanism and a few fixed decisions, not real-world precision.
   Real precision comes from your private corpus, which reflects only your own work mix. A
   zero fire rate is not a recall claim. Rows with `acceptable` ids or an `expected` skill
   are the few where a Rhize skill obviously applies; routing there is not counted as a fire.
6. **Not modelled:** the hook's workflow-selection bridge, the typed shadow decision, the
   map-scanning fallback (`route()`), and per-session suppression. Only `routeFromIndex`
   (including its explicit "use X" handling and extends tie-break) is exercised.
7. **Skill-negative and globally silent are different claims.** The native builder suite keeps
   an Obsidian knowledge-graph question to check semantic selection. The shared static negative
   asks for a conceptual knowledge-graph/execution-DAG explanation without an Obsidian action
   context: this harness gates suggestions to *any other plugin*, including existing Graphify.
   Neither static keyword routing nor authored positive gains prove native task quality.

## Results history (2026-10-10)

Each row is measured on the same rows (`rows_sha` unchanged), with route-core and indexes taken
from the named checkout. These numbers used the maintainer's private long-negative corpus and
third-party snapshot; those inputs and the per-checkout result files were removed from the repo
on 2026-12-04, so this table is a record, not reproducible from this repository.

| Checkout | eval hit / wrong / silent (72) | eval negatives false / cross-plugin (110) | probes hit / wrong (17) | long-negative fires (80) |
|---|---|---|---|---|
| `0fd4619`, before the Oct 10 tag work | 9 / 6 / 57 | 0 / 1 | 11 / 2 | 4 |
| `1ace47d`, after the tag cleanup | 9 / 7 / 56 | 0 / 1 | 4 / 3 | 4 |
| routing-optimization branch after the Codex review fixes | 13 / 5 / 54 | 0 / 0 | 9 / 3 | 3 |

**Changes in the branch:**
- Removed `seo-audit` from the five non-audit SEO skills.
- Dropped `review` from rhize-visual-plan.
- Restored `security`, `prospecting`, `python` and `supabase`.
- Added per-skill router phrases.
- Plural folding.
- Guarded partial-name signal.
- Stack-only matches no longer qualify.

**Third-party inference:**
- Against `0fd4619`: 0 inferred slugs lost and 10 gained, all from plural folding (`score.py --compare-inferred`).
- The tag cleanup alone had removed 32 inferred signals from 31 skills.

**Rejected after measurement:** joining dotted names ("Next.js" → `nextjs`). Precision fell: long-negative fires went from 3 to 9 and cross-plugin eval routes from 0 to 3. Recall did not rise.

**Remaining probe misses:**
- "clip this web page…": the word is "clip", not "web clipping".
- "seo for our nextjs sanity cms development site": the label is arguable.
- "stale data in nextjs after supabase write": stack-only, by design.

**Codex review fixes (via rhize-bridge, 2026-10-10):**
- Partial names and inferred tags no longer count as task evidence. That closed a stack-floor bypass; probe "supabase data not updating after mutation" went silent as a result.
- `route()` now sees router phrases.
- Shadow task hints exclude partial labels.
- Phrase validation compares plural-folded word sets.
- A sibling-scoped partial guard was measured and rejected: long-negative fires went 3 → 4.

**Codex review round 2 (harness):**
- A multi-skill `expected` list is one row whose `targets` are acceptable alternatives: a route to any of them is a hit.
- Probes must be positive; a negative probe stops corpus building.
- `--check` now fails on any row-set change unless `--allow-row-drift` is passed, and it fails on an empty bucket.
- A `probe_hit >= 9` gate protects probe recall.
- `--compare-inferred` counts the slugs of skills that appear on one side only.

Differences of ±3 are within noise on this sample.
