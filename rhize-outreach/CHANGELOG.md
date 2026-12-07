## [Unreleased]

### Added

- _2026-12-07_ version bump — 0.4.3 → 0.4.4 (patch); marketplace 2.134.10 → 2.134.11.
- Document every user-data folder in a "Where your data lives" section (README + GUIDE: path, override variable, contents, creating command, safe to delete). No runtime behavior changes.
- _2026-12-04_ version bump — 0.4.2 → 0.4.3 (patch); marketplace 2.133.10 → 2.133.11.
- Removed private names and identifiers from docs.
- Separate package review from email review using accepted-audit, booking-link and sender/recipient evidence; retain all 24 authored outreach assertions, including package-only requests and email revisions. All 14 positives and 10 email-specific negatives pass; no live outcome benefit is inferred.
- _2026-11-03_ version bump — 0.4.1 → 0.4.2 (patch); marketplace 2.117.0 → 2.117.1.
- Route host-side visible package review through the conditional frontend workflow and browser evidence while preserving constrained background execution and human clearance.
- _2026-11-01_ version bump — 0.4.0 → 0.4.1 (patch); marketplace 2.115.1 → 2.115.2.
- _2026-10-10_ version bump — 0.3.0 → 0.4.0 (minor); marketplace 2.101.1 → 2.102.0.
- _2026-10-10_ Router: review-outreach-businesses regains the `prospecting` topic and the phrase "candidate businesses"; review-outreach-package drops `seo-audit`/`visualization`, which tied it with unrelated skills.
- _2026-10-10_ version bump — 0.2.0 → 0.3.0 (minor); marketplace 2.100.4 → 2.101.0.
- _2026-10-10_ /rhize-outreach:setup stops when launched by /rhize-core:setup (--from-rhize-setup), matching rhize-tasks; the outreach pipeline (doctor → run → businesses → package → email → reconcile) is declared for next-step suggestions; setup carries the postgresql stack.
- _2026-09-24_ version bump — 0.1.0 → 0.2.0 (minor); marketplace 2.80.0 → 2.81.0.

- Upgrade the local prospect workflow to a resumable selected-business agent graph with explicit package and email review holds.
- Add a loopback setup wizard, pinned runtime installer, read-only doctor, and one-command local launch.
- Clarify local-only storage and email-delivery limits; do not request unrelated provider credentials.

# Changelog — rhize-outreach

## 0.1.0 — 2026-09-24

- Initial internal Claude/Codex package for the local selected-business workflow.
- Adds pinned runtime setup, read-only doctor, and foreground local UI launch.
- Documents human review holds, no-send/no-publish boundaries, and unavailable browser/design-system execution.
