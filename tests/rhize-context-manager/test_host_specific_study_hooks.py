"""Host-specific study declarations must not leak into Codex or duplicate Claude hooks."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / 'rhize-context-manager'


def load(path):
    return json.loads(path.read_text())


def test_study_hooks_are_claude_only():
    common = load(ROOT / 'hooks/hooks.json')['hooks']
    claude = load(ROOT / '.claude-plugin/plugin.json')
    codex = load(ROOT / '.codex-plugin/plugin.json')
    assert 'hooks' not in codex
    extra = load(ROOT / claude['hooks'])['hooks']
    assert set(extra) == {'SessionStart', 'PostToolUse', 'Stop'}
    for event, groups in extra.items():
        assert len(groups) == 1 and len(groups[0]['hooks']) == 1
        assert groups[0]['hooks'][0]['command'].endswith(f'skill_study_hook.js" {event}')
    for groups in common.values():
        for group in groups:
            assert all('skill_study_hook.js' not in hook['command'] for hook in group['hooks'])
    assert extra['PostToolUse'][0]['matcher'] == 'Skill'


def test_static_inventory_and_lint_retain_claude_declarations():
    import sys
    repo = ROOT.parent
    sys.path.insert(0, str(repo / 'scripts'))
    from validate_plugin_configs import discover_config_files
    supplemental = ROOT / 'hooks/claude-skill-study.json'
    assert (supplemental, 'rhize-context-manager', 'hooks') in discover_config_files(repo)
    graph = load(repo / 'generated/skill-map.static.json')
    found = [n for n in graph['nodes'] if n['kind'] == 'hook' and n.get('owner') == 'rhize-context-manager'
             and 'skill_study_hook.js' in n.get('command', '')]
    assert {n['event'] for n in found} == {'SessionStart', 'PostToolUse', 'Stop'}
    assert len(found) == 3
    assert all(n['path'] == 'rhize-context-manager/hooks/claude-skill-study.json' for n in found)
