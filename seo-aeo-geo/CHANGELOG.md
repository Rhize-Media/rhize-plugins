# Changelog — seo-aeo-geo

Entries before 2026-09-03 live in [docs/release/CHANGELOG-history.md](../docs/release/CHANGELOG-history.md).

## [Unreleased]

### Added

- _2026-12-19_ version bump — 1.7.1 → 1.7.2 (patch); marketplace 2.148.2 → 2.148.3.
- Correct the Keychain store instruction in README, GUIDE and the launcher's exit-78 message: run the interactive prompt form yourself in a terminal, never put the value on the command line or run it from a script or agent shell, and use a stdin-based writer such as `kc-put` where installed for a value over 128 bytes. The launcher script stays byte-identical across plugins.
- _2026-11-10_ version bump — 1.7.0 → 1.7.1 (patch); marketplace 2.121.0 → 2.121.1.
- _2026-10-10_ version bump — 1.6.1 → 1.7.0 (minor); marketplace 2.101.1 → 2.102.0.
- _2026-10-10_ Router: `seo-audit` now marks only seo-site-audit, so "SEO audit" prompts stop tying across six skills and resolving to aeo-geo-optimization.
- _2026-10-10_ version bump — 1.6.0 → 1.6.1 (patch); marketplace 2.100.4 → 2.101.0.
- _2026-10-10_ Skill-map metadata: nextjs-sanity-seo flagged as overlapping rhize-devflow sanity-development; cms-development topic retired in favor of the existing content tags.
- _2026-09-29_ version bump — 1.5.4 → 1.6.0 (minor); marketplace 2.94.1 → 2.95.0.
- _2026-09-29_ Add `.codex-plugin/plugin.json` with an inline `dataforseo` MCP entry (`./scripts/mcp-secret-launcher.sh`, `cwd: "."`, same pinned args and env as `.mcp.json`). Codex was already installing this plugin from the shared catalog and loading `.mcp.json`, but it doesn't expand `${CLAUDE_PLUGIN_ROOT}`, so the server failed with ENOENT. The Codex manifest's description matches the Claude manifest, and `test_codex_mcp_parity.py` now covers this plugin. Verified by installing into an isolated `CODEX_HOME`: `codex mcp list` resolves the launcher from the plugin root.
- _2026-09-29_ version bump — 1.5.3 → 1.5.4 (patch); marketplace 2.91.1 → 2.91.2.
- _2026-09-29_ Pin the bundled server to `dataforseo-mcp-server@3.1.1` (verified: it answers `initialize` at 2025-11-25 and lists its tools). An unpinned `npx` picked up upstream releases silently, including any that drop the pre-2026-07-28 handshake.
- _2026-09-03_ version bump — 1.5.2 → 1.5.3 (patch); marketplace 2.59.1 → 2.60.0.
