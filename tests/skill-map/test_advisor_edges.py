"""Exercise the real monitor handoff, query walker and packaged Node hook in a private home."""
import json
import os
from pathlib import Path
import subprocess

from _util import load_module


ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "rhize-context-manager"
builder = load_module(PLUGIN / "scripts/build_local_skill_map.py", "advisor_builder")
query = load_module(ROOT / "scripts/query_skill_map.py", "advisor_query")


def test_follows_points_forward_through_hook(tmp_path):
    a, b = "demo:earlier", "demo:later"
    left, right = "skill:demo/earlier", "skill:demo/later"
    pairs = tmp_path / "ordered.json"
    pairs.write_text(json.dumps({"orderedPairs": [{"a": a, "b": b, "sessions": 2}]}))
    edges, _, _ = builder.build_follows_edges(pairs, {left, right})
    expected = query.run_query({"edges": edges}, "what-follows", query.load_queries()["what-follows"], left)
    assert expected["followedBy"] == [right]
    index = builder.build_resolved_indexes({}, edges * 2)
    assert index["schemaVersion"] == "1.2.1"
    assert index["succession"][left]["follows"] == expected["followedBy"]

    def invoke(skill):
        (tmp_path / "skill-map.indexes.resolved.json").write_text(json.dumps(index))
        return subprocess.run(
            ["node", str(PLUGIN / "hooks/next-step-suggester.js")],
            input=json.dumps({"tool_name": "Skill", "tool_input": {"skill": skill}}),
            text=True, capture_output=True, timeout=10, check=True,
            env={**os.environ, "HOME": str(tmp_path), "RHIZE_CONTEXT_MANAGER_DIR": str(tmp_path),
                 "RHIZE_SUGGESTION_LOG": str(tmp_path / "log")},
        ).stdout

    assert b in invoke(a)
    assert not invoke(b).strip()
    index["succession"][left]["precedes"] = ["skill:demo/declared"]
    assert "demo:declared" in invoke(a)


def test_augment_targets_have_distinct_roles():
    doc = query.load_map(False)
    spec = query.load_queries()["what-augments"]
    result = query.run_query(doc, "what-augments", spec, "skill:rhize-devflow/frontend-development")
    for edge in doc["edges"]:
        if edge["type"] == "augments":
            assert edge["to"].startswith(("tag:topic/", "skill:", "external:"))
    assert result == query.run_query(doc, "what-augments", spec, "rhize-devflow/frontend-development")
    assert not result["augmentsTags"]
    assert "skill:rhize-devflow/dev-flow-foundations" in result["augmentsSkills"]
    assert "external:frontend-gsap" in result["optionalCapabilities"]
    topic = query.run_query(doc, "what-augments", spec, "skill:seo-aeo-geo/content-seo")
    assert "tag:topic/content-authoring" in topic["augmentsTags"]
