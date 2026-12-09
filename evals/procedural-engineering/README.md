# Procedural engineering evidence baseline

`baseline.sample.json` is an authored, synthetic example of the baseline schema used by the
procedural-engineering evidence-gates plan: identifiers, schedules, hashes, evidence locations
and cohort classifications only. Every value in it is made up. A real capture follows the same
contract, holds data from your own machine, and belongs outside this repository. The schema
intentionally excludes source bodies, prompts, credentials, DSNs and customer content.

Validate the sample (or your own capture) with:

```bash
python3 evals/procedural-engineering/validate_baseline.py \
  evals/procedural-engineering/baseline.sample.json
```

Historical rows are never upgraded in place. The `strictComparable` count is derived from
the receipt contract active at capture time; legacy activity remains visible under
`observedRows` and its exclusion reason.
