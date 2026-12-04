# Changelog — rhize-tasks

Entries before 2026-09-03 live in [docs/release/CHANGELOG-history.md](../docs/release/CHANGELOG-history.md).

## [Unreleased]

### Added

- _2026-12-04_ version bump — 0.5.1 → 0.5.2 (patch); marketplace 2.134.10 → 2.134.11.
- Document every user-data folder in a "Where your data lives" section (README + GUIDE: path, override variable, contents, creating command, safe to delete). No runtime behavior changes.
- _2026-09-04_ version bump — 0.5.0 → 0.5.1 (patch); marketplace 2.61.1 → 2.61.2.
- _2026-09-03_ version bump — 0.4.4 → 0.5.0 (minor); marketplace 2.60.0 → 2.61.0.
- Setup and doctor bootstrap a pinned-tag checkout of the runtime from the new
  [`Rhize-Media/rhize-tasks`](https://github.com/Rhize-Media/rhize-tasks) repository (currently
  pinned to `v0.5.1`) into `~/Library/Application Support/Rhize Tasks/source/<tag>/`, running the
  installer's non-mutating `--check` before any install. Doctor reports `sourceRef`,
  `sourceCommit`, and `sourceDrift` against that pin.
- `setup/manifest.json` (schema 3) gained `git` and `node` CLI dependencies for the bootstrap
  step, a `rhize-tasks runtime` data dependency recording the runtime repo and its pinned tag,
  and a `source/<tag>/` artifact entry.

### Changed

- _2026-09-03_ Runtime pin moved to `v0.5.2` (neutral test fixtures, version stamps aligned with the
  tag); the `runtime-source-checkout` artifact path and viewer follow the pin.
- The plugin no longer ships the local-first planning service, installer, Swift EventKit helper,
  dashboard, schemas, or their tests — `service/`, `installer/`, `native/`, `dashboard/`,
  `schemas/`, `tests/`, and `package.json` moved to `Rhize-Media/rhize-tasks`. README and GUIDE
  updated for the thin layout and the bootstrap flow.
