# Changelog — rhize-core

## [Unreleased]

### Added

- _2026-12-11_ version bump — 1.1.4 → 1.1.5 (patch); marketplace 2.141.0 → 2.141.1.
- Evaluation inventory now covers 78 published skills, adding `rhize-ad-research-study` under rhize-ad-research; the mirrored `evaluation_setup.py` and catalog stay byte-identical.
- _2026-12-07_ version bump — 1.1.3 → 1.1.4 (patch); marketplace 2.136.0 → 2.136.1.
- Evaluation inventory now covers 77 published skills, adding `wave-loan-reconciliation` under Operations; the mirrored `evaluation_setup.py` and catalog match `rhize-ops`.
- _2026-12-07_ version bump — 1.1.2 → 1.1.3 (patch); marketplace 2.134.1 → 2.134.2.
- Document every user-data folder in a "Where your data lives" section (README + GUIDE: path, override variable, contents, creating command, safe to delete) and re-render `docs/setup-artifacts.md` with the newly declared plugin folders. No runtime behavior changes.
- _2026-12-04_ version bump — 1.1.1 → 1.1.2 (patch); marketplace 2.133.7 → 2.133.8.
- Removed private names and identifiers from docs.
- _2026-12-01_ version bump — 1.1.0 → 1.1.1 (patch); marketplace 2.133.0 → 2.133.1.
- Include rhize-ops `decision-memo` in the shared evaluation catalog (76 marketplace skills); setup authority unchanged.

- _2026-11-24_ version bump — 1.0.15 → 1.1.0 (minor); marketplace 2.128.1 → 2.129.0.
- _2026-11-23_ version bump — 1.0.14 → 1.0.15 (patch); marketplace 2.128.0 → 2.128.1.
- Include rhize-ops `ghl-csv-import` in the shared evaluation catalog (74 marketplace skills); setup authority unchanged.

- _2026-11-16_ version bump — 1.0.13 → 1.0.14 (patch); marketplace 2.125.0 → 2.125.1.

- Include the public research brief in the mirrored evaluation catalog; retain exact skill coverage and setup authority.

### Added

- Update Ad Research setup guidance and generated artifact inventory for official native Meta MCP; local doctor is distinct from live host acceptance.
- _2026-11-16_ version bump — 1.0.12 → 1.0.13 (patch); marketplace 2.124.0 → 2.124.1.
- _2026-11-16_ version bump — 1.0.11 → 1.0.12 (patch); marketplace 2.123.0 → 2.123.1.

- Register the experimental Ad Research setup wizard and offline evaluation suite.

- Include frontend-development in the 70-skill evaluation catalog and exact inventory guard; retain capture and benchmark authority.
- _2026-11-01_ version bump — 1.0.10 → 1.0.11 (patch); marketplace 2.115.2 → 2.115.3.
- Graph workflow builder evaluation coverage: synchronize the 69-skill catalog/validator mirrors, add the manual subscription-native authoring benchmark, and preserve setup/capture consent and authority.
- _2026-10-23_ version bump — 1.0.9 → 1.0.10 (patch); marketplace 2.113.0 → 2.113.1.
- _2026-10-17_ version bump — 1.0.8 → 1.0.9 (patch); marketplace 2.110.1 → 2.111.0.
- Register Perplexity Research setup, private artifacts and free offline evaluation coverage.

- 2026-10-17: Include business-premortem in the mirrored evaluation inventory and update exact coverage to 67 skills; preserve domains, baseline policy and validation logic.
- _2026-10-17_ version bump — 1.0.7 → 1.0.8 (patch); marketplace 2.110.0 → 2.110.1.
- 2026-10-15: Synchronize the credential-access skill in the mirrored evaluation inventory; retain domains, capture modes, baseline policy and existing runtime behavior.
- _2026-10-15_ version bump — 1.0.6 → 1.0.7 (patch); marketplace 2.104.4 → 2.104.5.
- _2026-09-24_ version bump — 1.0.5 → 1.0.6 (patch); marketplace 2.81.0 → 2.81.1.
- _2026-09-19_ Include the canonical RHIZE Content Engine in the evaluation catalog and 58-skill coverage contract; preserve byte-identical core/ops fallback catalogs and setup scripts.
- _2026-09-19_ version bump — 1.0.4 → 1.0.5 (patch); marketplace 2.76.0 → 2.76.1.
- _2026-09-15_ version bump — 1.0.3 → 1.0.4 (patch); marketplace 2.72.0 → 2.72.1.
- _2026-09-06_ version bump — 1.0.2 → 1.0.3 (patch); marketplace 2.69.0 → 2.69.1.
- _2026-09-04_ version bump — 1.0.1 → 1.0.2 (patch); marketplace 2.61.1 → 2.61.2.

### Changed

- Include the shared Claude/Codex bridge skill in the operations evaluation catalog and document its private setup artifacts. Offline coverage does not run provider canaries.

- _2026-09-06_ Regenerate the setup artifact inventory for private paired-memory measurements; runtime behavior is unchanged.

- _2026-09-03_ `docs/setup-artifacts.md` re-rendered for the rhize-tasks runtime re-pin (v0.5.2). Artifact
  paths allow only the `<home>` placeholder, so a re-pin re-renders this doc by design.

### Added

- _2026-09-03_ version bump — 1.0.0 → 1.0.1 (patch); marketplace 2.61.0 → 2.61.1.
- _2026-09-03_ **rhize-core: new plugin — the marketplace control plane (repo-shape R-B).**
  Split out of `rhize-ops`: `/rhize-core:setup` (the fleet setup wizard, moved verbatim from
  `/rhize-ops:rhize-setup`), the four platform scripts (`evaluation_setup.py`,
  `setup_orchestrator.py`, `setup_artifacts.py`, `git_preflight.py`), `setup/manifest.json`,
  `setup/evaluation-catalog.json` (now with a `platform` domain and a `rhize-core` component of
  its own — zero skills, one offline pytest-backed suite, one `greenfield` benchmark), the four
  JSON Schema files under `schemas/`, `templates/claude-home.gitignore`, `docs/setup-artifacts.md`,
  and a new `docs/contract.md` naming the 1.0.0 stability contract (manifest schema 3, the
  orchestrator's JSON schemas, run-state/receipt layouts, the `--from-rhize-setup` handshake, and
  the deprecation policy). `rhize-ops` keeps a byte-identical, drift-tested fallback copy of this
  wizard and its assets for one release — see `rhize-ops/CHANGELOG.md` for the removal date.
  `evaluation_setup.py`'s catalog path and `setup_artifacts.py`'s rendered-doc path both prefer
  `rhize-core/` when present under the repo root, falling back to whichever plugin directory the
  running copy itself lives in otherwise, so a `rhize-ops`-only install stays self-contained.
