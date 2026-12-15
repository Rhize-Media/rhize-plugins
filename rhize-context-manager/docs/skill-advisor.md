# Does naming the relationship help?

Suppose the router suggests Sanity development. A request about metadata on a Next.js site may also benefit from a specialist. A schema rename can use the current path. Both tasks can mention Sanity and have exactly the same options. The useful question is whether showing the connection helps Laya tell those tasks apart.

## Run a private dry comparison

Use Node 22 or newer from the repository root. Use matching copies of the graph and indexes. The repository files work for a demonstration. For a host study, take a frozen resolved pair from the same build and review each host's enabled inventory separately.

```sh
advisor=rhize-context-manager/scripts/skill_advisor.js
map=generated/skill-map.static.json
index=generated/skill-map.indexes.json
node "$advisor" "$map" "$index"
```

Save the returned version, graph and index digests in a private JSON file. Add these two fields at the top level. This example uses a deliberately small inventory and illustrative expectations to exercise the interface.

```json
{
  "available": {
    "claude": ["skill:rhize-devflow/sanity-development", "external:sanity-plugin", "skill:seo-aeo-geo/nextjs-sanity-seo"],
    "codex": ["skill:rhize-devflow/sanity-development", "external:sanity-plugin", "skill:seo-aeo-geo/nextjs-sanity-seo"]
  },
  "cases": [
    {"source":"direct","reviewed":true,"routed":false,"excluded":[],"task":"seo for our nextjs sanity cms development site","expected":"skill:seo-aeo-geo/nextjs-sanity-seo"},
    {"source":"direct","reviewed":true,"routed":false,"excluded":[],"task":"cms development work on our sanity studio schema","expected":"none"}
  ]
}
```

Run `node "$advisor" "$map" "$index" "$batch"` with the private file as `$batch`. The command reads only supplied inputs and local code. It writes a report to stdout. Keep digests, IDs, menu details and results private. A task digest can be guessed from short text.

- Supply 1–500 unique, independently reviewed development tasks. Exclude active study traffic, historical evaluation sets, private transcripts, credentials and customer data. A reviewer must confirm the complete current task, no explicit routing decision and all exclusions as canonical IDs. Reject wrappers, quotes of someone else's request and ambiguous constraints during review. The script's text checks are a second line of defense. It cannot verify the review or discover host permissions.
- Compare host eligibility first. A missing dependency, retired ID or exclusion can remove an option. Use the intersection for the paired comparison. Record total cases, holds by reason and usable menus. Each paired menu has a marked incumbent and up to four other existing finalists. No option is added by traversal.
- The two questions share all input except the relationship text. A specialization points back to its base. Overlap invites comparison in either direction. An incoming companion may target a specific skill or a declared topic. Shared tags, provenance, external capabilities and next steps never create advice. Choosing `none` keeps the original path.
- Freeze judgments before seeing answers. Use one independently acceptable alternative or `none` per unambiguous case. Omit `expected` on exploratory cases. Record missing suitable options as coverage misses separately. Include hard negatives and review harmful extra suggestions as well as missed improvements.

## Scoring is a separate operation

Only after checking the dry report, use `--score http://127.0.0.1:PORT` after the batch argument with a dedicated, isolated Laya test instance. Verify isolation and model build independently. Port 8000 is refused. Another port alone cannot establish isolation. Never point at a proxy to the live service or compete with a running study. With no separate instance, stay in dry mode.

Each arm gets a fresh identity check and a single decision within 800 ms. Task hashes determine which arm goes first. An error stops that pair, counts as incomplete and produces exit code 2. Invalid input exits 1. There is no retry, health cache, study write, assignment, hook injection or skill invocation. Both arms use the same choice transport and decoder as the existing instrument through one shared Node command. Python callers can invoke that command directly. Historical readers remain unchanged.

Count only completed pairs with prior labels for correctness. Compare annotated-only wins with plain-only wins, inspect abstentions, errors and latency, and keep the denominator visible. One shared pair counts once, regardless of host count. This experiment measures the effect of labels on choices. Proving operational benefit requires a later authorized, separately versioned trial with native participation and independent task outcomes on each host.
