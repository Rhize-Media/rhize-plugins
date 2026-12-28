# Changelog

## Unreleased

- Complete sealed workflow-research fingerprinting past 10,000 inputs with reviewed source binding, bounded sibling reads, and preserved historical evidence. Operational activation remains separate.


## 2.67.0 — 2026-09-05

- rhize-ops 0.24.0: static Codex inventory export and host-specific retention rationale in prune.
- rhize-context-manager 0.28.0: targeted Skill Forge capture/activation workflow with host verification and rollback.
- Requires Skill Forge 0.19+ for the new governance commands; existing audit/prune behavior remains compatible.

Marketplace-level changes only: coordinated version bumps across plugins, cross-plugin programs,
and changes to repository-wide tooling (`scripts/bump_version.py`, CI, config lint, docs
generation). A change scoped to one plugin — its own feature, fix, or internal change — belongs in
that plugin's own changelog instead.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Per-plugin changelogs

- [seo-aeo-geo/CHANGELOG.md](./seo-aeo-geo/CHANGELOG.md)
- [obsidian-second-brain/CHANGELOG.md](./obsidian-second-brain/CHANGELOG.md)
- [project-launcher/CHANGELOG.md](./project-launcher/CHANGELOG.md)
- [rhize-devflow/CHANGELOG.md](./rhize-devflow/CHANGELOG.md)
- [rhize-context-manager/CHANGELOG.md](./rhize-context-manager/CHANGELOG.md)
- [rhize-ops/CHANGELOG.md](./rhize-ops/CHANGELOG.md)
- [rhize-tasks/CHANGELOG.md](./rhize-tasks/CHANGELOG.md)
- [rhize-cowork/CHANGELOG.md](./rhize-cowork/CHANGELOG.md)
- [procedural-memory/CHANGELOG.md](./procedural-memory/CHANGELOG.md)
- [rhize-outreach/CHANGELOG.md](./rhize-outreach/CHANGELOG.md)
- [perplexity-research/CHANGELOG.md](./perplexity-research/CHANGELOG.md)

Entries before 2026-09-03 live in
[docs/release/CHANGELOG-history.md](./docs/release/CHANGELOG-history.md), preserved verbatim as a
point-in-time record.

## [Unreleased]

### Added

- _2026-12-28_ version bump — **rhize-context-manager** 0.58.1 → 0.58.2 (patch); marketplace 2.149.2 → 2.149.3.
- _2026-12-27_ version bump — **rhize-context-manager** 0.58.0 → 0.58.1 (patch); marketplace 2.149.1 → 2.149.2.
- Require scheduled completion checks against the consuming reader during workflow design and procedure reuse.
- _2026-12-27_ version bump — **procedural-memory** 0.10.2 → 0.10.3 (patch); **rhize-ops** 0.47.1 → 0.47.2 (patch); marketplace 2.149.0 → 2.149.1.
- _2026-12-22_ version bump — **rhize-context-manager** 0.57.1 → 0.58.0 (minor); marketplace 2.148.4 → 2.149.0.
- _2026-12-22_ version bump — **rhize-ops** 0.47.0 → 0.47.1 (patch); marketplace 2.148.3 → 2.148.4.
- _2026-12-22_ version bump — **seo-aeo-geo** 1.7.1 → 1.7.2 (patch); marketplace 2.148.2 → 2.148.3.
- _2026-12-22_ version bump — **obsidian-second-brain** 1.10.1 → 1.10.2 (patch); marketplace 2.148.1 → 2.148.2.
- _2026-12-22_ version bump — **perplexity-research** 0.2.2 → 0.2.3 (patch); marketplace 2.148.0 → 2.148.1.
- _2026-12-22_ version bump — **rhize-devflow** 2.37.1 → 2.38.0 (minor); marketplace 2.147.1 → 2.148.0.
- _2026-12-22_ version bump — **rhize-context-manager** 0.57.0 → 0.57.1 (patch); marketplace 2.147.0 → 2.147.1.
- _2026-12-19_ version bump — **rhize-context-manager** 0.56.0 → 0.57.0 (minor); marketplace 2.146.0 → 2.147.0.
- _2026-12-18_ version bump — **rhize-ops** 0.46.0 → 0.47.0 (minor); marketplace 2.145.1 → 2.146.0.
- _2026-12-18_ version bump — **rhize-core** 1.1.4 → 1.1.5 (patch); marketplace 2.145.0 → 2.145.1.
- _2026-12-17_ version bump — **rhize-context-manager** 0.55.0 → 0.56.0 (minor); marketplace 2.144.0 → 2.145.0.
- _2026-12-15_ version bump — **rhize-ops** 0.45.2 → 0.46.0 (minor); marketplace 2.143.0 → 2.144.0.
- Context Manager 0.55.0. Compare the same optional skill choices with and without relationship hints on reviewed Claude and Codex tasks. Correct learned next-step order and distinguish optional capabilities from companion skills.
- _2026-12-15_ version bump — **rhize-context-manager** 0.54.0 → 0.55.0 (minor); marketplace 2.142.1 → 2.143.0.
- _2026-12-15_ version bump — **rhize-ops** 0.45.1 → 0.45.2 (patch); marketplace 2.142.0 → 2.142.1.
- _2026-12-15_ version bump — **rhize-context-manager** 0.53.2 → 0.54.0 (minor); marketplace 2.141.2 → 2.142.0.
- _2026-12-15_ version bump — **rhize-devflow** 2.37.0 → 2.37.1 (patch); marketplace 2.141.1 → 2.141.2.
- _2026-12-11_ version bump — **rhize-ops** 0.45.0 → 0.45.1 (patch); marketplace 2.141.0 → 2.141.1.
- _2026-12-11_ version bump — **rhize-devflow** 2.36.0 → 2.37.0 (minor); marketplace 2.140.0 → 2.141.0.
- _2026-12-10_ version bump — **rhize-ops** 0.44.0 → 0.45.0 (minor); marketplace 2.139.0 → 2.140.0.
- _2026-12-10_ version bump — **rhize-ops** 0.43.2 → 0.44.0 (minor); marketplace 2.138.2 → 2.139.0.
- _2026-12-09_ version bump — **rhize-ops** 0.43.1 → 0.43.2 (patch); marketplace 2.138.1 → 2.138.2.
- _2026-12-09_ version bump — **rhize-ops** 0.43.0 → 0.43.1 (patch); marketplace 2.138.0 → 2.138.1.
- _2026-12-09_ version bump — **rhize-ops** 0.42.2 → 0.43.0 (minor); marketplace 2.137.2 → 2.138.0.
- _2026-12-09_ version bump — **rhize-ops** 0.42.1 → 0.42.2 (patch); marketplace 2.137.1 → 2.137.2.
- _2026-12-09_ version bump — **rhize-ops** 0.42.0 → 0.42.1 (patch); marketplace 2.137.0 → 2.137.1.
- _2026-12-09_ version bump — **rhize-ops** 0.41.0 → 0.42.0 (minor); marketplace 2.136.1 → 2.137.0.
- _2026-12-07_ version bump — **rhize-core** 1.1.3 → 1.1.4 (patch); marketplace 2.136.0 → 2.136.1.
- _2026-12-07_ version bump — **rhize-ops** 0.40.1 → 0.41.0 (minor); marketplace 2.135.0 → 2.136.0.
- _2026-12-07_ version bump — **rhize-devflow** 2.35.4 → 2.36.0 (minor); marketplace 2.134.12 → 2.135.0.
- _2026-12-07_ version bump — **rhize-tasks** 0.5.1 → 0.5.2 (patch); marketplace 2.134.11 → 2.134.12.
- _2026-12-07_ version bump — **rhize-outreach** 0.4.3 → 0.4.4 (patch); marketplace 2.134.10 → 2.134.11.
- _2026-12-07_ version bump — **rhize-ad-research** 0.5.1 → 0.5.2 (patch); marketplace 2.134.9 → 2.134.10.
- _2026-12-07_ version bump — **perplexity-research** 0.2.1 → 0.2.2 (patch); marketplace 2.134.8 → 2.134.9.
- _2026-12-07_ version bump — **obsidian-second-brain** 1.10.0 → 1.10.1 (patch); marketplace 2.134.7 → 2.134.8.
- _2026-12-07_ version bump — **project-launcher** 1.15.4 → 1.15.5 (patch); marketplace 2.134.6 → 2.134.7.
- _2026-12-07_ version bump — **procedural-memory** 0.10.1 → 0.10.2 (patch); marketplace 2.134.5 → 2.134.6.
- _2026-12-07_ version bump — **rhize-context-manager** 0.53.1 → 0.53.2 (patch); marketplace 2.134.4 → 2.134.5.
- _2026-12-07_ version bump — **rhize-ops** 0.40.0 → 0.40.1 (patch); marketplace 2.134.3 → 2.134.4.
- _2026-12-07_ version bump — **rhize-devflow** 2.35.3 → 2.35.4 (patch); marketplace 2.134.2 → 2.134.3.
- _2026-12-07_ version bump — **rhize-core** 1.1.2 → 1.1.3 (patch); marketplace 2.134.1 → 2.134.2.
- _2026-12-07_ version bump — **rhize-devflow** 2.35.2 → 2.35.3 (patch); marketplace 2.134.0 → 2.134.1.
- _2026-12-04_ version bump — **rhize-ops** 0.39.2 → 0.40.0 (minor); marketplace 2.133.11 → 2.134.0.
- _2026-12-04_ version bump — **rhize-outreach** 0.4.2 → 0.4.3 (patch); marketplace 2.133.10 → 2.133.11.
- _2026-12-04_ version bump — **rhize-ops** 0.39.1 → 0.39.2 (patch); marketplace 2.133.9 → 2.133.10.
- _2026-12-04_ version bump — **rhize-devflow** 2.35.1 → 2.35.2 (patch); marketplace 2.133.8 → 2.133.9.
- _2026-12-04_ version bump — **rhize-core** 1.1.1 → 1.1.2 (patch); marketplace 2.133.7 → 2.133.8.
- _2026-12-04_ version bump — **rhize-context-manager** 0.53.0 → 0.53.1 (patch); marketplace 2.133.6 → 2.133.7.
- _2026-12-04_ version bump — **rhize-ad-research** 0.5.0 → 0.5.1 (patch); marketplace 2.133.5 → 2.133.6.
- _2026-12-04_ version bump — **project-launcher** 1.15.3 → 1.15.4 (patch); marketplace 2.133.4 → 2.133.5.
- _2026-12-04_ version bump — **procedural-memory** 0.10.0 → 0.10.1 (patch); marketplace 2.133.3 → 2.133.4.
- _2026-12-04_ version bump — **rhize-ops** 0.39.0 → 0.39.1 (patch); marketplace 2.133.2 → 2.133.3.
- _2026-12-04_ version bump — **rhize-devflow** 2.35.0 → 2.35.1 (patch); marketplace 2.133.1 → 2.133.2.
- _2026-12-01_ version bump — **rhize-core** 1.1.0 → 1.1.1 (patch); marketplace 2.133.0 → 2.133.1.
- _2026-12-01_ version bump — **rhize-ops** 0.38.1 → 0.39.0 (minor); marketplace 2.132.0 → 2.133.0.
- _2026-12-02_ version bump — **rhize-ops** 0.38.1 → 0.38.2 (patch); marketplace 2.132.0 → 2.132.1.
- _2026-11-30_ version bump — **rhize-context-manager** 0.52.0 → 0.53.0 (minor); marketplace 2.131.0 → 2.132.0.
- _2026-11-27_ version bump — **rhize-context-manager** 0.51.1 → 0.52.0 (minor); marketplace 2.130.1 → 2.131.0.
- _2026-11-27_ version bump — **rhize-ops** 0.38.0 → 0.38.1 (patch); marketplace 2.130.0 → 2.130.1.
- _2026-11-27_ version bump — **rhize-ops** 0.37.0 → 0.38.0 (minor); marketplace 2.129.0 → 2.130.0.
- _2026-11-24_ version bump — **rhize-core** 1.0.15 → 1.1.0 (minor); **rhize-devflow** 2.34.1 → 2.35.0 (minor); **rhize-ops** 0.36.0 → 0.37.0 (minor); marketplace 2.128.1 → 2.129.0.
- _2026-11-23_ version bump — **rhize-core** 1.0.14 → 1.0.15 (patch); marketplace 2.128.0 → 2.128.1.
- _2026-11-23_ version bump — **rhize-ops** 0.35.5 → 0.36.0 (minor); marketplace 2.127.0 → 2.128.0.
- CI: run a generated-input preflight (routing harness, docs render, catalog coverage) before the full suite, report validate on every PR to main, and bump actions/setup-python 7.1.0 and pytest 9.2.0.
- _2026-11-17_ version bump — **rhize-ad-research** 0.4.0 → 0.5.0 (minor); marketplace 2.126.1 → 2.127.0.
- _2026-11-17_ version bump — **rhize-devflow** 2.34.0 → 2.34.1 (patch); marketplace 2.126.0 → 2.126.1.

### Fixed

- Bound scheduled label preparation by its run deadline, retain interrupted selection evidence, and report subscription probe failures accurately.

### Added

- _2026-11-17_ version bump — **rhize-ad-research** 0.3.0 → 0.4.0 (minor); marketplace 2.125.2 → 2.126.0.
- _2026-11-17_ version bump — **rhize-context-manager** 0.51.0 → 0.51.1 (patch); marketplace 2.125.2 → 2.125.3.
- _2026-11-16_ version bump — **rhize-ops** 0.35.4 → 0.35.5 (patch); marketplace 2.125.1 → 2.125.2.
- _2026-11-16_ version bump — **rhize-core** 1.0.13 → 1.0.14 (patch); marketplace 2.125.0 → 2.125.1.
- _2026-11-16_ version bump — **rhize-ad-research** 0.2.0 → 0.3.0 (minor); marketplace 2.124.1 → 2.125.0.
- _2026-11-16_ version bump — **rhize-core** 1.0.12 → 1.0.13 (patch); marketplace 2.124.0 → 2.124.1.
- _2026-11-16_ version bump — **rhize-ad-research** 0.1.0 → 0.2.0 (minor); marketplace 2.123.2 → 2.124.0.
- _2026-11-16_ version bump — **rhize-ops** 0.35.3 → 0.35.4 (patch); marketplace 2.123.1 → 2.123.2.
- _2026-11-16_ version bump — **rhize-core** 1.0.11 → 1.0.12 (patch); marketplace 2.123.0 → 2.123.1.
- _2026-11-16_ version bump — **rhize-ad-research** 0.0.0 → 0.1.0 (minor); marketplace 2.122.0 → 2.123.0.
- _2026-11-15_ version bump — **rhize-context-manager** 0.50.5 → 0.51.0 (minor); marketplace 2.121.5 → 2.122.0.
- _2026-11-12_ version bump — **rhize-context-manager** 0.50.4 → 0.50.5 (patch); marketplace 2.121.4 → 2.121.5.
- _2026-11-11_ version bump — **rhize-ops** 0.35.2 → 0.35.3 (patch); marketplace 2.121.3 → 2.121.4.
- _2026-11-11_ version bump — **rhize-ops** 0.35.1 → 0.35.2 (patch); marketplace 2.121.2 → 2.121.3.
- _2026-11-10_ version bump — **project-launcher** 1.15.2 → 1.15.3 (patch); marketplace 2.121.1 → 2.121.2.
- _2026-11-10_ version bump — **seo-aeo-geo** 1.7.0 → 1.7.1 (patch); marketplace 2.121.0 → 2.121.1.
- _2026-11-10_ version bump — **rhize-devflow** 2.33.3 → 2.34.0 (minor); marketplace 2.120.1 → 2.121.0.
- _2026-11-10_ version bump — **rhize-ops** 0.35.0 → 0.35.1 (patch); marketplace 2.120.0 → 2.120.1.
- _2026-11-10_ version bump — **rhize-ops** 0.34.0 → 0.35.0 (minor); marketplace 2.119.3 → 2.120.0.
- _2026-11-09_ version bump — **rhize-devflow** 2.33.2 → 2.33.3 (patch); marketplace 2.119.2 → 2.119.3.
- _2026-11-09_ version bump — **rhize-devflow** 2.33.1 → 2.33.2 (patch); marketplace 2.119.1 → 2.119.2.
- _2026-11-09_ version bump — **rhize-devflow** 2.33.0 → 2.33.1 (patch); marketplace 2.119.0 → 2.119.1.
- _2026-11-09_ version bump — **rhize-devflow** 2.32.1 → 2.33.0 (minor); marketplace 2.118.0 → 2.119.0.
- _2026-11-09_ version bump — **obsidian-second-brain** 1.9.0 → 1.10.0 (minor); marketplace 2.117.3 → 2.118.0.
- _2026-11-08_ version bump — **rhize-context-manager** 0.50.3 → 0.50.4 (patch); marketplace 2.117.2 → 2.117.3.
- _2026-11-06_ version bump — **rhize-devflow** 2.32.0 → 2.32.1 (patch); marketplace 2.117.1 → 2.117.2.
- _2026-11-03_ version bump — **rhize-outreach** 0.4.1 → 0.4.2 (patch); marketplace 2.117.0 → 2.117.1.
- _2026-11-03_ version bump — **rhize-devflow** 2.31.1 → 2.32.0 (minor); marketplace 2.116.1 → 2.117.0.
- _2026-11-03_ version bump — **rhize-context-manager** 0.50.2 → 0.50.3 (patch); **rhize-devflow** 2.31.0 → 2.31.1 (patch); marketplace 2.116.0 → 2.116.1.
- _2026-11-03_ version bump — **rhize-ops** 0.33.4 → 0.34.0 (minor); marketplace 2.115.5 → 2.116.0.
- _2026-11-02_ version bump — **rhize-ops** 0.33.3 → 0.33.4 (patch); marketplace 2.115.4 → 2.115.5.
- Conditional frontend integration across Dev Flow, Launcher and host-side Outreach review; optional upstream families, UI/browser evidence, mirrored 70-skill evaluation coverage and unchanged router confidence gates.
- _2026-11-01_ version bump — **rhize-ops** 0.33.2 → 0.33.3 (patch); marketplace 2.115.3 → 2.115.4.
- _2026-11-01_ version bump — **rhize-core** 1.0.10 → 1.0.11 (patch); marketplace 2.115.2 → 2.115.3.
- _2026-11-01_ version bump — **rhize-outreach** 0.4.0 → 0.4.1 (patch); marketplace 2.115.1 → 2.115.2.
- _2026-11-01_ version bump — **project-launcher** 1.15.1 → 1.15.2 (patch); marketplace 2.115.0 → 2.115.1.
- _2026-11-01_ version bump — **rhize-devflow** 2.30.4 → 2.31.0 (minor); marketplace 2.114.5 → 2.115.0.
- _2026-10-30_ version bump — **rhize-devflow** 2.30.3 → 2.30.4 (patch); marketplace 2.114.4 → 2.114.5.
- _2026-10-30_ version bump — **rhize-ops** 0.33.1 → 0.33.2 (patch); marketplace 2.114.3 → 2.114.4.
- _2026-10-30_ version bump — **project-launcher** 1.15.0 → 1.15.1 (patch); marketplace 2.114.2 → 2.114.3.
- _2026-10-30_ version bump — **rhize-context-manager** 0.50.1 → 0.50.2 (patch); marketplace 2.114.1 → 2.114.2.
- _2026-10-27_ version bump — **rhize-context-manager** 0.50.0 → 0.50.1 (patch); marketplace 2.114.0 → 2.114.1.
- Opt-in source completeness diagnostics and separated private task/criteria evaluation, with hash-bound blind review import and a distinct offline full-source control. Existing context ranking and injection authority are unchanged; quality and human acceptance remain separately measured.

- _2026-10-27_ version bump — **rhize-context-manager** 0.49.1 → 0.50.0 (minor); marketplace 2.113.3 → 2.114.0.
- _2026-10-25_ version bump — **rhize-devflow** 2.30.2 → 2.30.3 (patch); marketplace 2.113.2 → 2.113.3.
- Core/Ops evaluation setup now discovers graph-workflow-builder and its manual benchmark; all 69 published skills are covered without starting model trials or capture.
- _2026-10-23_ version bump — **rhize-ops** 0.33.0 → 0.33.1 (patch); marketplace 2.113.1 → 2.113.2.
- _2026-10-23_ version bump — **rhize-core** 1.0.9 → 1.0.10 (patch); marketplace 2.113.0 → 2.113.1.
- _2026-10-23_ version bump — **procedural-memory** 0.9.2 → 0.10.0 (minor); marketplace 2.112.4 → 2.113.0.
- _2026-10-23_ version bump — **rhize-devflow** 2.30.1 → 2.30.2 (patch); marketplace 2.112.3 → 2.112.4.
- Local qualification repairs the real-crypto interpreter fixture and RSA readiness wait, nonblocking subprocess pipe backpressure, and macOS exited-process cleanup; no installed plugin cache or live decision-mode change.
- _2026-10-23_ version bump — **rhize-context-manager** 0.49.0 → 0.49.1 (patch); marketplace 2.112.2 → 2.112.3.
- _2026-10-23_ version bump — **rhize-devflow** 2.30.0 → 2.30.1 (patch); marketplace 2.112.1 → 2.112.2.
- _2026-10-23_ version bump — **perplexity-research** 0.2.0 → 0.2.1 (patch); marketplace 2.112.0 → 2.112.1.
- _2026-10-22_ version bump — **rhize-context-manager** 0.48.1 → 0.49.0 (minor); **rhize-devflow** 2.29.0 → 2.30.0 (minor); marketplace 2.111.3 → 2.112.0.
- _2026-10-22_ Add honest compression/constraint evidence, validated workflow failure-stage reporting and an opt-in isolated Python test-evidence lane with source-bound receipts, strict assertion classification and cleanup verification. Preserve existing authority and unsupported fallbacks.
- _2026-10-22_ Improve decision benchmark measurement: consistent critical-decision accounting, deadline-aware failure denominators, grouped menu-order identity, descriptive class/calibration diagnostics, tuning-frozen majority comparison, and task-cluster/cost reporting. No live model, registry or credential policy change.
- _2026-10-19_ Fix Stop parsing for session-bound native Codex command completions: surface confirmed successes, reject terminal failures and hold ambiguous evidence. Preserve opaque/unrelated queue bytes and concurrent cooperative captures through a shared append/update lock; no registry promotion or health change.
- _2026-10-19_ version bump — **procedural-memory** 0.9.1 → 0.9.2 (patch); marketplace 2.111.2 → 2.111.3.
- _2026-10-18_ version bump — **procedural-memory** 0.9.0 → 0.9.1 (patch); marketplace 2.111.1 → 2.111.2.
- _2026-10-18_ version bump — **rhize-context-manager** 0.48.0 → 0.48.1 (patch); marketplace 2.111.0 → 2.111.1.
- Publish Perplexity Research as the twelfth Rhize plugin: portable MCP startup, native encrypted
  session setup, durable Search/Research, follow-ups, explicit citations and GET-only report recovery.
- Coordinate the Ops `decision-premortem` rename with Core onboarding/evaluation updates.

- _2026-10-17_ version bump — **perplexity-research** 0.1.0 → 0.2.0 (minor); **rhize-core** 1.0.8 → 1.0.9 (patch); **rhize-ops** 0.32.0 → 0.33.0 (minor); marketplace 2.110.1 → 2.111.0.
- _2026-10-17_ version bump — **rhize-core** 1.0.7 → 1.0.8 (patch); marketplace 2.110.0 → 2.110.1.
- _2026-10-17_ version bump — **rhize-ops** 0.31.0 → 0.32.0 (minor); marketplace 2.109.0 → 2.110.0.
- _2026-10-16_ version bump — **rhize-devflow** 2.28.0 → 2.29.0 (minor); marketplace 2.108.0 → 2.109.0.
- _2026-10-16_ version bump — **rhize-devflow** 2.27.0 → 2.28.0 (minor); marketplace 2.104.3 → 2.105.0.
- _2026-10-16_ Laya advise everywhere ([plan](./docs/superpowers/specs/2026-10-16-laya-advise-everywhere-plan.md)): the `advise` mode and majority-baseline gate land across rhize-context-manager 0.48.0, rhize-devflow 2.28.0, rhize-ops 0.31.0 and project-launcher 1.15.0, together with the credential-procedure decision from PR 55. Per-plugin detail is in each plugin changelog; all decisions ship in `shadow`.
- _2026-10-16_ version bump — **project-launcher** 1.14.0 → 1.15.0 (minor); marketplace 2.107.0 → 2.108.0.
- _2026-10-16_ version bump — **rhize-ops** 0.30.1 → 0.31.0 (minor); marketplace 2.106.0 → 2.107.0.
- _2026-10-16_ version bump — **rhize-devflow** 2.27.2 → 2.28.0 (minor); marketplace 2.105.1 → 2.106.0.
- _2026-10-16_ version bump — **rhize-devflow** 2.27.1 → 2.27.2 (patch); marketplace 2.105.0 → 2.105.1.
- _2026-10-16_ version bump — **rhize-context-manager** 0.47.3 → 0.48.0 (minor); marketplace 2.104.6 → 2.105.0.
- _2026-10-15_ version bump — **rhize-ops** 0.30.0 → 0.30.1 (patch); marketplace 2.104.5 → 2.104.6.
- _2026-10-15_ version bump — **rhize-core** 1.0.6 → 1.0.7 (patch); marketplace 2.104.4 → 2.104.5.
- _2026-10-15_ version bump — **rhize-devflow** 2.27.0 → 2.27.1 (patch); marketplace 2.104.3 → 2.104.4.
- _2026-10-15_ version bump — **rhize-context-manager** 0.47.2 → 0.47.3 (patch); marketplace 2.104.2 → 2.104.3.
- _2026-10-14_ version bump — **rhize-context-manager** 0.47.1 → 0.47.2 (patch); marketplace 2.104.1 → 2.104.2.
- _2026-10-14_ version bump — **rhize-context-manager** 0.47.0 → 0.47.1 (patch); marketplace 2.104.0 → 2.104.1.
- _2026-10-11_ version bump — **rhize-context-manager** 0.46.0 → 0.47.0 (minor); marketplace 2.103.0 → 2.104.0.
- _2026-10-11_ version bump — **rhize-context-manager** 0.45.2 → 0.46.0 (minor); marketplace 2.102.2 → 2.103.0.
- _2026-10-10_ version bump — **rhize-context-manager** 0.45.1 → 0.45.2 (patch); marketplace 2.102.1 → 2.102.2.
- _2026-10-10_ version bump — **rhize-context-manager** 0.45.0 → 0.45.1 (patch); marketplace 2.102.0 → 2.102.1.
- _2026-10-10_ version bump — **obsidian-second-brain** 1.8.0 → 1.9.0 (minor); **project-launcher** 1.13.0 → 1.14.0 (minor); **rhize-context-manager** 0.44.1 → 0.45.0 (minor); **rhize-devflow** 2.26.0 → 2.27.0 (minor); **rhize-outreach** 0.3.0 → 0.4.0 (minor); **seo-aeo-geo** 1.6.1 → 1.7.0 (minor); marketplace 2.101.1 → 2.102.0.
- _2026-10-10_ version bump — **rhize-context-manager** 0.44.0 → 0.44.1 (patch); marketplace 2.101.0 → 2.101.1.
- _2026-10-10_ version bump — **obsidian-second-brain** 1.7.7 → 1.8.0 (minor); **project-launcher** 1.12.0 → 1.13.0 (minor); **rhize-context-manager** 0.43.3 → 0.44.0 (minor); **rhize-devflow** 2.25.8 → 2.26.0 (minor); **rhize-ops** 0.29.0 → 0.30.0 (minor); **rhize-outreach** 0.2.0 → 0.3.0 (minor); **seo-aeo-geo** 1.6.0 → 1.6.1 (patch); marketplace 2.100.4 → 2.101.0.
- _2026-10-10_ version bump — **rhize-context-manager** 0.43.2 → 0.43.3 (patch); marketplace 2.100.3 → 2.100.4.
- _2026-10-06_ version bump — **rhize-context-manager** 0.43.1 → 0.43.2 (patch); marketplace 2.100.2 → 2.100.3.
- _2026-10-04_ version bump — **rhize-devflow** 2.25.7 → 2.25.8 (patch); marketplace 2.100.1 → 2.100.2.
- _2026-10-02_ version bump — **rhize-context-manager** 0.43.0 → 0.43.1 (patch); marketplace 2.100.0 → 2.100.1.
- _2026-10-02_ version bump — **rhize-context-manager** 0.42.1 → 0.43.0 (minor); marketplace 2.99.0 → 2.100.0.
- Test-only: close the fake Codex PID file before emitting a tool event so immediate fail-closed termination cannot race the process-cleanup assertion (CI run 37049439805). Runtime and timing checks are unchanged.
- _2026-10-02_ version bump — **procedural-memory** 0.8.0 → 0.9.0 (minor); marketplace 2.98.3 → 2.99.0.
- Fix Context Manager credential suffix diagnostic search performance without changing runtime redaction coverage or timing thresholds; ships with Ponytail integration.
- _2026-10-02_ version bump — **rhize-context-manager** 0.42.0 → 0.42.1 (patch); marketplace 2.98.2 → 2.98.3.
- _2026-10-02_ version bump — **rhize-devflow** 2.25.6 → 2.25.7 (patch); marketplace 2.98.1 → 2.98.2.
- Ponytail integration in rhize-devflow: retain upstream standalone plugin and full-mode ladder; use scoped complexity findings under existing behavior-preservation and release gates.
- _2026-10-02_ version bump — **rhize-devflow** 2.25.5 → 2.25.6 (patch); marketplace 2.98.0 → 2.98.1.
- _2026-09-30_ version bump — **rhize-context-manager** 0.41.0 → 0.42.0 (minor); marketplace 2.97.0 → 2.98.0.
- _2026-09-29_ version bump — **rhize-ops** 0.28.1 → 0.29.0 (minor); marketplace 2.96.0 → 2.97.0.
- _2026-09-29_ version bump — **rhize-context-manager** 0.40.1 → 0.41.0 (minor); marketplace 2.95.0 → 2.96.0.
- _2026-09-29_ version bump — **seo-aeo-geo** 1.5.4 → 1.6.0 (minor); marketplace 2.94.1 → 2.95.0.
- _2026-09-29_ version bump — **obsidian-second-brain** 1.7.6 → 1.7.7 (patch); marketplace 2.94.0 → 2.94.1.
- _2026-09-29_ version bump — **project-launcher** 1.11.1 → 1.12.0 (minor); marketplace 2.93.2 → 2.94.0.
- _2026-09-29_ version bump — **rhize-context-manager** 0.40.0 → 0.40.1 (patch); marketplace 2.93.1 → 2.93.2.
- _2026-09-29_ version bump — **rhize-devflow** 2.25.4 → 2.25.5 (patch); marketplace 2.93.0 → 2.93.1.
- _2026-09-29_ version bump — **procedural-memory** 0.7.0 → 0.8.0 (minor); marketplace 2.92.1 → 2.93.0.
- _2026-09-29_ version bump — **project-launcher** 1.11.0 → 1.11.1 (patch); marketplace 2.92.0 → 2.92.1.
- _2026-09-29_ version bump — **rhize-context-manager** 0.39.0 → 0.40.0 (minor); marketplace 2.91.4 → 2.92.0.
- _2026-09-29_ version bump — **rhize-ops** 0.28.0 → 0.28.1 (patch); marketplace 2.91.3 → 2.91.4.
- _2026-09-29_ version bump — **obsidian-second-brain** 1.7.5 → 1.7.6 (patch); marketplace 2.91.2 → 2.91.3.
- _2026-09-29_ version bump — **seo-aeo-geo** 1.5.3 → 1.5.4 (patch); marketplace 2.91.1 → 2.91.2.
- _2026-09-29_ Skill map: static rhize skill nodes gain `treeHash`, `fileCount` and `totalBytes` over every git-tracked file in the skill directory. `--check-stale` now also catches drift in `references/`, `scripts/` and `templates/`, so rebuild the map with any tracked skill-file edit. `validate_skill_map.py` fails a skill above the MCP Skills extension (SEP-2640) limits of 512 files or 16 MiB. `schemaVersion` is unchanged; the new properties are optional in the schema.
- _2026-09-29_ version bump — **rhize-devflow** 2.25.3 → 2.25.4 (patch); marketplace 2.91.0 → 2.91.1.
- _2026-09-28_ version bump — **procedural-memory** 0.6.0 → 0.7.0 (minor); marketplace 2.90.1 → 2.91.0.
- _2026-09-28_ version bump — **rhize-devflow** 2.25.2 → 2.25.3 (patch); marketplace 2.90.0 → 2.90.1.
- _2026-09-28_ version bump — **rhize-context-manager** 0.38.0 → 0.39.0 (minor); marketplace 2.89.0 → 2.90.0.
- _2026-09-28_ version bump — **rhize-context-manager** 0.37.0 → 0.38.0 (minor); marketplace 2.88.0 → 2.89.0.
- _2026-09-27_ version bump — **rhize-ops** 0.27.0 → 0.28.0 (minor); marketplace 2.87.0 → 2.88.0.
- _2026-09-27_ version bump — **rhize-ops** 0.26.0 → 0.27.0 (minor); marketplace 2.86.1 → 2.87.0.
- _2026-09-27_ version bump — **rhize-devflow** 2.25.1 → 2.25.2 (patch); marketplace 2.86.0 → 2.86.1.
- Add the workflow decision pilot research coordinator and its collection/review contract; live behavior remains shadow-only.
- _2026-09-27_ version bump — **rhize-context-manager** 0.36.0 → 0.37.0 (minor); marketplace 2.85.0 → 2.86.0.
- _2026-09-26_ version bump — **rhize-devflow** 2.25.0 → 2.25.1 (patch); marketplace 2.85.0 → 2.85.1.
- _2026-09-25_ Restore Codex marketplace refresh by aligning its catalog name and complete plugin roster with the Claude marketplace. Add a parity regression check; plugin versions and runtime behavior are unchanged.

- _2026-09-25_ Complete the local Laya shadow candidate surfaces across skill/workflow routing,
  graph relevance, context retention, Dev Flow tool/browser checkpoints, authorized worker/model
  fit and GSD supervision. Add private task-trial accounting with a 1,000,000-token ceiling for
  duplicate controls. Promotion still requires real adjudicated labels and accepted-task outcomes.

- _2026-09-25_ version bump — **project-launcher** 1.10.0 → 1.11.0 (minor); marketplace 2.84.0 → 2.85.0.
- _2026-09-25_ version bump — **rhize-ops** 0.25.2 → 0.26.0 (minor); marketplace 2.83.0 → 2.84.0.
- _2026-09-25_ version bump — **rhize-devflow** 2.24.0 → 2.25.0 (minor); marketplace 2.82.0 → 2.83.0.
- _2026-09-25_ version bump — **rhize-context-manager** 0.35.0 → 0.36.0 (minor); marketplace 2.81.2 → 2.82.0.
- _2026-09-24_ **rhize-outreach** 0.1.0 → 0.2.0 adds the pinned local-runtime wizard and reviewed selected-business workflow; included in marketplace 2.81.2.
- _2026-09-24_ version bump — **rhize-ops** 0.25.1 → 0.25.2 (patch); marketplace 2.81.1 → 2.81.2.
- _2026-09-24_ version bump — **rhize-core** 1.0.5 → 1.0.6 (patch); marketplace 2.81.0 → 2.81.1.

- _2026-09-24_ version bump — **rhize-context-manager** 0.33.1 → 0.35.0 (minor; 0.34.0 reserved for an unreleased held-out study); **rhize-devflow** 2.23.1 → 2.24.0 (minor); marketplace 2.80.0 → 2.81.0.
- _2026-09-24_ version bump — **project-launcher** 1.9.1 → 1.10.0 (minor); marketplace 2.79.1 → 2.80.0.
- _2026-09-24_ version bump — **project-launcher** 1.9.0 → 1.9.1 (patch); marketplace 2.79.0 → 2.79.1.
- _2026-09-24_ version bump — **project-launcher** 1.8.3 → 1.9.0 (minor); marketplace 2.78.1 → 2.79.0.
- _2026-09-24_ version bump — **rhize-devflow** 2.23.0 → 2.23.1 (patch); marketplace 2.78.0 → 2.78.1.
- _2026-09-24_ version bump — **rhize-devflow** 2.22.0 → 2.23.0 (minor); marketplace 2.77.0 → 2.78.0.
- _2026-09-21_ added **rhize-outreach** 0.1.0 with dual Claude/Codex setup, reviewed workflow skills and a pinned no-send runtime; marketplace 2.76.3 → 2.77.0.
- _2026-09-19_ version bump — **rhize-context-manager** 0.33.0 → 0.33.1 (patch); marketplace 2.76.2 → 2.76.3.
- _2026-09-19_ version bump — **rhize-ops** 0.25.0 → 0.25.1 (patch); marketplace 2.76.1 → 2.76.2.
- _2026-09-19_ version bump — **rhize-core** 1.0.4 → 1.0.5 (patch); marketplace 2.76.0 → 2.76.1.
- _2026-09-19_ version bump — **procedural-memory** 0.5.8 → 0.6.0 (minor); marketplace 2.75.0 → 2.76.0.
- _2026-09-19_ version bump — **rhize-context-manager** 0.32.3 → 0.33.0 (minor); marketplace 2.74.0 → 2.75.0.
- _2026-09-19_ version bump — **rhize-devflow** 2.21.1 → 2.22.0 (minor); marketplace 2.73.3 → 2.74.0.
- _2026-09-19_ version bump — **rhize-context-manager** 0.32.2 → 0.32.3 (patch); marketplace 2.73.2 → 2.73.3.
- Context Manager caches observed model identity at Stop for later memory measurements, preserving
  original prompt-time identity and rejecting stale-turn cache updates.
- _2026-09-19_ version bump — **rhize-context-manager** 0.32.1 → 0.32.2 (patch); marketplace 2.73.1 → 2.73.2.
- _2026-09-19_ version bump — **rhize-context-manager** 0.32.0 → 0.32.1 (patch); marketplace 2.73.0 → 2.73.1.
- Memory benchmark evidence: session-scoped Claude model provenance, conservative answer eligibility, auth deferral without budget consumption, versioned curated grading and private blind review packets. The controlled pilot runner records pinned repeated A/B trials and empty-evidence controls; shared reporting includes both hosts and actual native arm arrays. These collection changes do not establish a general benefit claim.
- _2026-09-19_ version bump — **rhize-context-manager** 0.31.0 → 0.32.0 (minor); marketplace 2.72.2 → 2.73.0.
- _2026-09-15_ version bump — **procedural-memory** 0.5.7 → 0.5.8 (patch); marketplace 2.72.1 → 2.72.2.
- _2026-09-15_ version bump — **rhize-core** 1.0.3 → 1.0.4 (patch); marketplace 2.72.0 → 2.72.1.
- _2026-09-15_ version bump — **rhize-ops** 0.24.0 → 0.25.0 (minor); marketplace 2.71.0 → 2.72.0.
- _2026-09-15_ version bump — **procedural-memory** 0.5.6 → 0.5.7 (patch); marketplace 2.71.0 → 2.71.1.
- _2026-09-11_ version bump — **rhize-context-manager** 0.30.0 → 0.31.0 (minor); marketplace 2.70.1 → 2.71.0.
- _2026-09-09_ version bump — **rhize-devflow** 2.21.0 → 2.21.1 (patch); marketplace 2.70.0 → 2.70.1.
- _2026-09-09_ version bump — **rhize-devflow** 2.20.3 → 2.21.0 (minor); marketplace 2.69.1 → 2.70.0.
- _2026-09-06_ version bump — **rhize-core** 1.0.2 → 1.0.3 (patch); marketplace 2.69.0 → 2.69.1.
- _2026-09-06_ version bump — **rhize-context-manager** 0.29.0 → 0.30.0 (minor); marketplace 2.68.0 → 2.69.0.
- _2026-09-06_ version bump — **rhize-context-manager** 0.28.0 → 0.29.0 (minor); marketplace 2.67.0 → 2.68.0.
- _2026-09-05_ version bump — **rhize-context-manager** 0.27.1 → 0.28.0 (minor); marketplace 2.66.0 → 2.67.0.
- _2026-09-05_ version bump — **rhize-ops** 0.23.1 → 0.24.0 (minor); marketplace 2.65.2 → 2.66.0.
- _2026-09-05_ version bump — **rhize-ops** 0.23.0 → 0.23.1 (patch); marketplace 2.65.1 → 2.65.2.
- _2026-09-05_ version bump — **rhize-context-manager** 0.27.0 → 0.27.1 (patch); marketplace 2.65.0 → 2.65.1.
- _2026-09-05_ version bump — **rhize-ops** 0.22.0 → 0.23.0 (minor); marketplace 2.64.0 → 2.65.0.
- _2026-09-04_ version bump — **rhize-context-manager** 0.26.0 → 0.27.0 (minor); **rhize-ops** 0.21.0 → 0.22.0 (minor); marketplace 2.63.0 → 2.64.0.
- _2026-09-04_ version bump — **rhize-context-manager** 0.25.3 → 0.26.0 (minor); marketplace 2.62.0 → 2.63.0.
- _2026-09-04_ version bump — **rhize-ops** 0.20.0 → 0.21.0 (minor); marketplace 2.61.4 → 2.62.0.
- _2026-09-04_ **CI gate fixed and promoted.** The per-plugin validation loop failed on the last
  non-plugin directory; the corrected `validate.yml` is live in `.github/workflows/`.
- _2026-09-04_ version bump — **procedural-memory** 0.5.5 → 0.5.6 (patch); marketplace 2.61.3 → 2.61.4.
- _2026-09-04_ version bump — **procedural-memory** 0.5.4 → 0.5.5 (patch); marketplace 2.61.2 → 2.61.3.
- _2026-09-03_ **First CI run fixes.** The promoted `validate` workflow failed on its first run and
  found portability defects: two bashisms in procedural-memory's POSIX hook (a herestring and a
  substring expansion), and a git-preflight test that depended on the runner's git identity. All fixed;
  the hook's tests now also run under dash where present.
- _2026-09-03_ **CI gate promoted.** `.github/ci-proposed/validate.yml` moved to
  `.github/workflows/validate.yml`; it runs the release contracts on every push and pull request.
- _2026-09-04_ version bump — **rhize-tasks** 0.5.0 → 0.5.1 (patch); **rhize-core** 1.0.1 → 1.0.2 (patch); marketplace 2.61.1 → 2.61.2.
- _2026-09-03_ **rhize-tasks re-pinned to runtime v0.5.2.** The runtime repository's test fixtures
  were neutralized after v0.5.1 was cut; v0.5.2 carries the clean fixtures and aligned version stamps.
- _2026-09-03_ version bump — **procedural-memory** 0.5.3 → 0.5.4 (patch); **rhize-core** 1.0.0 → 1.0.1 (patch); marketplace 2.61.0 → 2.61.1.
- _2026-09-03_ version bump — **rhize-tasks** 0.4.4 → 0.5.0 (minor); **rhize-ops** 0.19.0 → 0.20.0 (minor); **rhize-context-manager** 0.25.2 → 0.25.3 (patch); marketplace 2.60.0 → 2.61.0.
- _2026-09-03_ **Repo-shape R-C: two extractions.** The Rhize Tasks runtime moved, with its
  history, to `Rhize-Media/rhize-tasks` (public; tag `v0.5.1`); the plugin keeps only commands,
  skills, manifest, and docs, and `rhize-tasks-setup` bootstraps the runtime into
  `~/Library/Application Support/Rhize Tasks/source/<tag>/` (never the installer's `runtime/`),
  runs the installer's new non-mutating `--check`, and `doctor` reports `sourceRef` drift; the
  delegation parser contract is pinned by a committed fixture. The skill-usage monitor moved, with
  its history, to `Rhize-Media/rhize-skill-monitor` (tag `v1.0.0`); rhize-ops resolves it through
  `scripts/skill_monitor_root.sh` (`RHIZE_SKILL_MONITOR_ROOT`), declares it as an optional data
  dependency, and rhize-context-manager's usage/co-occurrence inputs follow the tool's own data-dir
  precedence. `bump_version.py` no longer stamps runtime files for rhize-tasks.
- _2026-09-03_ version bump — **rhize-ops** 0.18.0 → 0.19.0 (minor); **obsidian-second-brain** 1.7.4 → 1.7.5 (patch); **project-launcher** 1.8.2 → 1.8.3 (patch); **rhize-context-manager** 0.25.1 → 0.25.2 (patch); **rhize-devflow** 2.20.2 → 2.20.3 (patch); **seo-aeo-geo** 1.5.2 → 1.5.3 (patch); **rhize-cowork** 0.2.2 → 0.2.3 (patch); marketplace 2.59.1 → 2.60.0.
- _2026-09-03_ **Repo-shape R-B: the setup hub moved into its own plugin.** New `rhize-core`
  plugin (1.0.0) owns `/rhize-core:setup`, the setup orchestrator, the evaluation setup engine,
  the setup-artifacts registry, the Git preflight, the manifest schemas, and a written stability
  contract (`rhize-core/docs/contract.md`). `rhize-ops` keeps a drift-tested, self-contained
  fallback copy plus a forwarding `/rhize-ops:rhize-setup` for one release, and its manifest keeps
  the tool dependencies it actually probes. Platform scripts resolve their assets from `rhize-core/`
  when present, else from their own plugin directory. Cross-plugin docs, `START-HERE.md`, the root
  README, `evals/rhize-core/`, and `tests/rhize-core/` follow the move.
- _2026-09-03_ version bump — **rhize-ops** 0.17.1 → 0.18.0 (minor); marketplace 2.58.1 → 2.59.0.
- _2026-09-03_ version bump — **obsidian-second-brain** 1.7.3 → 1.7.4 (patch); **procedural-memory** 0.5.2 → 0.5.3 (patch); **rhize-context-manager** 0.25.0 → 0.25.1 (patch); **rhize-devflow** 2.20.1 → 2.20.2 (patch); marketplace 2.58.1 → 2.58.2.
- _2026-09-03_ **Repo-shape R-A hygiene pass.** Tests consolidated under `tests/`; every plugin
  gained its own `CHANGELOG.md`, with `scripts/bump_version.py` now inserting the bump bullet into
  both the root file and each bumped plugin's file; `evals/README.md` gained a per-suite index;
  a shared-shim drift test guards duplicated plugin scripts (e.g. `mcp-secret-launcher.sh`) from
  drifting apart; root `scripts/` is tracked normally instead of `.gitignore`-allowlisted; a
  proposed CI workflow was added under `.github/ci-proposed/`; `CLAUDE.md` was reshaped into a
  router, with session-loop guardrails moved to `docs/session-guardrails.md`; and
  `docs/skill-map/README.md` indexes the skill-map subsystem's files in place rather than moving
  them.
