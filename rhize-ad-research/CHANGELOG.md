# Changelog

## [Unreleased]

### Added

- _2026-12-11_ version bump — 0.5.2 → 0.6.0 (minor); marketplace 2.140.0 → 2.141.0.
- Added `/rhize-ad-research:study` (`$rhize-ad-research-study`): one-pass client study (Meta ads, customer voice, competitor landing pages) ending with a completeness ledger; `/rhize-ad-research:research` now runs the full study and `/rhize-ad-research:ads` is the ads-only path. `plan --topic` accepts any lowercase-hyphen label (`--service` kept as an alias); skills, docs and evals are industry-neutral.
- _2026-12-07_ version bump — 0.5.1 → 0.5.2 (patch); marketplace 2.134.9 → 2.134.10.
- Document every user-data folder in a "Where your data lives" section (README + GUIDE: path, override variable, contents, creating command, safe to delete) and declare the missing folders in `setup/manifest.json` artifacts. No runtime behavior changes.
- _2026-12-04_ version bump — 0.5.0 → 0.5.1 (patch); marketplace 2.133.5 → 2.133.6.
- Removed private names and identifiers from docs.
- _2026-11-17_ version bump — 0.4.0 → 0.5.0 (minor); marketplace 2.126.1 → 2.127.0.
- _2026-11-17_ version bump — 0.3.0 → 0.4.0 (minor); marketplace 2.125.2 → 2.126.0.
- _2026-11-16_ version bump — 0.2.0 → 0.3.0 (minor); marketplace 2.124.1 → 2.125.0.
- Replace paid Apify execution with official native Meta MCP capture; preserve historical evidence read-only. Bound queries, seal responses/records, verify exports, distinguish empty and rejected rows, and document Claude/Codex search-only setup and operator acceptance. Agent Reach assessed as optional future dependency; nothing installed or copied.
- _2026-11-16_ version bump — 0.1.0 → 0.2.0 (minor); marketplace 2.123.2 → 2.124.0.

- Initial provider-check and collection core for a shared Mac workflow in Claude Code and Codex.
- Journal-before-submit, scoped budget checks, locked shared state, conservative recovery, and factual JSON/CSV exports.
- Distinguish charged provider error rows from ads; hold paid follow-up collection after the live no_items/BLOCKED result.
- Fable review corrections cover rejection recovery, response shape, cap classification, pricing drift, authority decisions and billing cross-checks.
- Keep incomplete dataset classification and unverified empty results held; bind every run and workspace to its client/account.
- Document explicit host invocation; shared hook-router positive prompts are silent, without changing global routing or thresholds.
