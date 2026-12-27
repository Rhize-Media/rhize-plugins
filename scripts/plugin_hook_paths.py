"""Discover shared and supplemental Claude hook JSON declarations for static checks."""
from __future__ import annotations

import json
from pathlib import Path


def plugin_hook_paths(plugin_dir: Path) -> list[Path]:
    paths = []
    default = plugin_dir / "hooks" / "hooks.json"
    if default.is_file():
        paths.append(default)
    manifest = plugin_dir / ".claude-plugin" / "plugin.json"
    if not manifest.is_file():
        return paths
    extra = json.loads(manifest.read_text(encoding="utf-8")).get("hooks")
    # Claude's manifest can declare extra hook files or inline definitions.
    # These static file scanners only consume file declarations.
    for value in extra if isinstance(extra, list) else [extra]:
        if not isinstance(value, str):
            continue
        relative = Path(value)
        candidate = plugin_dir / relative
        if relative.is_absolute() or not candidate.resolve().is_relative_to(plugin_dir.resolve()):
            raise ValueError(f"Invalid supplemental hook path in {manifest}: {value}")
        if not candidate.is_file():
            raise ValueError(f"Missing supplemental hook file in {manifest}: {value}")
        if candidate.resolve() not in {p.resolve() for p in paths}:
            paths.append(candidate)
    return paths
