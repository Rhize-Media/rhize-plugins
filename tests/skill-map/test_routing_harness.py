"""End-to-end check of the skill-map routing harness (evals/skill-map-routing).

Runs the real pipeline (python3 + node subprocesses) on this checkout into a temp dir and
asserts the output shape, determinism of the committed corpus, and that the scorer's
--check mechanism passes against the committed baseline. The public suite (authored
long_negatives.sample.json) is hermetic; the private suite runs here only from a temp copy of
the sample, or from the user's own dir when RHIZE_ROUTING_PRIVATE_DIR is set.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
HARNESS = REPO / "evals" / "skill-map-routing"
SAMPLE = HARNESS / "long_negatives.sample.json"
PRIVATE_ENV = "RHIZE_ROUTING_PRIVATE_DIR"
PUBLIC_ENV = {k: v for k, v in os.environ.items() if k != PRIVATE_ENV}

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is required for the routing harness")


def run(*args, env=None, **kw):
    return subprocess.run([sys.executable, str(HARNESS / "run.py"), *map(str, args)], capture_output=True, text=True,
                          timeout=180, env=PUBLIC_ENV if env is None else env, **kw)


@pytest.fixture(scope="module")
def harness_run(tmp_path_factory):
    out = tmp_path_factory.mktemp("routing")
    proc = run("--out", out)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return out


def test_results_shape(harness_run):
    res = json.loads((harness_run / "results.json").read_text())
    s = res["summary"]
    assert set(s) == {"eval_positives", "eval_negatives", "probes", "long_negatives"}
    for k in ("hit", "wrong", "silent"):
        assert k in s["eval_positives"] and k in s["probes"]
    assert s["eval_positives"]["n"] == sum(s["eval_positives"][k] for k in ("hit", "wrong", "silent"))
    neg = s["eval_negatives"]
    assert neg["n"] == sum(neg[k] for k in ("false_trigger", "other_cross_plugin", "other_same_plugin", "silent"))
    assert s["probes"]["n"] == 17
    ln = s["long_negatives"]
    assert ln["n"] >= 10 and ln["fires"] + ln["acceptable"] + ln["silent"] == ln["n"]
    assert ln["expected_n"] == ln["n"] and res["contract"] == 2 and len(res["corpus_sha256"]) == 64
    assert 0 <= ln["fire_rate"] <= 1
    assert res["per_plugin"] and all("rhize" in p or "-" in p or p.startswith("3p:") for p in res["per_plugin"])
    assert len(res["rows"]) == sum(v["n"] for v in s.values())


def test_graph_workflow_builder_selection(harness_run):
    rows = {row["id"]: row for row in json.loads((harness_run / "results.json").read_text())["rows"]}
    assert rows["procedural-memory/graph-build-positive"]["top"] == "skill:procedural-memory/graph-workflow-builder"
    for name in ("graph-knowledge-negative", "graph-simple-negative"):
        assert rows[f"procedural-memory/{name}@graph-workflow-builder"]["outcome"] == "silent"


def test_outreach_email_and_package_selection(harness_run):
    rows = [row for row in json.loads((harness_run / "results.json").read_text())["rows"]
            if row["id"].startswith("rhize-outreach/")]
    assert sum(row["should_trigger"] for row in rows) == 14
    assert sum(not row["should_trigger"] for row in rows) == 10
    for row in rows:
        if row["should_trigger"]:
            assert row["outcome"] == "hit", row["id"]
        else:
            assert row["outcome"] != "false_trigger", row["id"]


def test_corpus_is_fresh_and_deterministic(harness_run):
    committed = (HARNESS / "corpus.json").read_text()
    assert (harness_run / "corpus.json").read_text() == committed, (
        "committed corpus.json is stale: run evals/skill-map-routing/run.py, refresh corpus.json and regenerate baseline.json with --update-baseline"
    )
    corpus = json.loads(committed)
    probes = [r for r in corpus["rows"] if r["group"] == "probe"]
    assert len(probes) == 17 and all(r["authored"] == "author-written" for r in probes)



def test_scroll_craft_named_request_and_near_miss_controls(harness_run):
    rows = {row["id"]: row for row in json.loads((harness_run / "results.json").read_text())["rows"]}
    prefix = "rhize-devflow/trigger-scroll-craft-"
    assert rows[prefix + "pos"]["top"] == "skill:rhize-devflow/scroll-craft"
    for case in ("neg-dashboard", "neg-reference", "neg-transition"):
        assert rows[prefix + case]["outcome"] == "silent", case

def _sample_rows():
    return json.loads(SAMPLE.read_text())["rows"]


def test_long_negative_sample_file():
    rows = _sample_rows()
    assert len(rows) >= 10 and len({r["id"] for r in rows}) == len(rows)
    assert all({"id", "prompt", "kind", "expected"} <= set(r) for r in rows)
    assert all(r["expected"] is None or r["expected"].startswith("skill:") for r in rows)
    assert sum(1 for r in rows if r["expected"] is None) >= len(rows) // 2
    for name in ("long_negatives.json", "third_party_snapshot.json", "inferred_baseline.json"):
        assert not (HARNESS / name).exists(), f"{name} is private data and must not be committed"


@pytest.mark.parametrize("case", _sample_rows(), ids=lambda r: r["id"])
def test_sample_case_routes_as_expected(harness_run, case):
    rows = {row["id"]: row for row in json.loads((harness_run / "results.json").read_text())["rows"]}
    assert rows[case["id"]]["top"] == case["expected"], case["id"]


def test_wrong_expected_route_fails_the_gate(tmp_path):
    """Negative control: one deliberately wrong expectation must make --check fail on that gate."""
    doc = json.loads(SAMPLE.read_text())
    victim = next(r for r in doc["rows"] if r["expected"] is None)
    victim["expected"] = "skill:rhize-devflow/frontend-development"
    bad = tmp_path / "bad_sample.json"
    bad.write_text(json.dumps(doc))
    proc = run("--out", tmp_path / "out", "--long-negatives", bad, "--check", "--allow-row-drift")
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "FAIL  long_negative_expectations" in proc.stdout
    assert victim["id"] in proc.stdout


def test_gates_pass_against_committed_baseline(harness_run, tmp_path):
    # The committed thresholds hold literal limits (e.g. probe wrong <= 2) that unmodified main
    # does not necessarily meet, so verify the --check mechanism with every gate relative to the
    # baseline: the run under test must reproduce its own committed baseline.
    t = json.loads((HARNESS / "thresholds.json").read_text())
    ids = {g["id"] for g in t["gates"]}
    assert {"eval_false_trigger", "eval_other_cross_plugin", "long_negative_expectations", "probe_wrong", "eval_wrong", "eval_hit"} <= ids
    assert "long_negative_fire_rate" not in ids  # tuned on a private corpus: lives in the private thresholds
    for g in t["gates"]:
        if g["id"] != "eval_false_trigger":
            g["value"] = "baseline"
    rel = tmp_path / "relative_thresholds.json"
    rel.write_text(json.dumps(t))
    proc = subprocess.run(
        [sys.executable, str(HARNESS / "score.py"), "--check", str(HARNESS / "baseline.json"),
         "--thresholds", str(rel), "--results", str(harness_run / "results.json"), "--strict-rows"],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_check_fails_when_a_gate_is_violated(harness_run, tmp_path):
    res = json.loads((harness_run / "results.json").read_text())
    res["summary"]["eval_negatives"]["false_trigger"] = 1
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(res))
    proc = subprocess.run(
        [sys.executable, str(HARNESS / "score.py"), "--check", str(HARNESS / "baseline.json"),
         "--thresholds", str(HARNESS / "thresholds.json"), "--results", str(bad)],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 1 and "FAIL  eval_false_trigger" in proc.stdout


# --- Codex review round 2 (2026-10-10) -------------------------------------
import importlib.util as _ilu


def _score_module():
    spec = _ilu.spec_from_file_location("routing_score", HARNESS / "score.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_committed_gates_pass_against_committed_baseline(harness_run):
    """The real thresholds (absolute values, strict corpus identity) gate this checkout."""
    proc = run("--out", harness_run, "--check", HARNESS / "baseline.json")
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_scorer_contract_mismatch_fails_even_with_row_drift_allowed(harness_run, tmp_path):
    res = json.loads((harness_run / "results.json").read_text())
    res["contract"] = 1
    old = tmp_path / "old_contract.json"
    old.write_text(json.dumps(res))
    proc = subprocess.run(
        [sys.executable, str(HARNESS / "score.py"), "--check", str(old), "--thresholds", str(HARNESS / "thresholds.json"),
         "--results", str(harness_run / "results.json"), "--allow-row-drift"],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 1 and "scorer contract differs" in proc.stderr


# --- private suite ----------------------------------------------------------

def test_private_flag_without_a_dir_is_an_error(tmp_path):
    proc = run("--out", tmp_path / "out", "--private")
    assert proc.returncode != 0 and PRIVATE_ENV in proc.stderr


def test_configured_private_dir_without_corpus_is_an_error_not_a_skip(tmp_path):
    empty = tmp_path / "private"
    empty.mkdir()
    proc = run("--out", tmp_path / "out", "--private", "--check", env={**PUBLIC_ENV, PRIVATE_ENV: str(empty)})
    assert proc.returncode != 0 and "has no long_negatives.json" in proc.stderr
    assert not (tmp_path / "out").exists()  # nothing ran


def test_private_suite_writes_only_into_the_private_dir(tmp_path):
    private = tmp_path / "private"
    private.mkdir()
    shutil.copyfile(SAMPLE, private / "long_negatives.json")
    before = {p: p.read_bytes() for p in (HARNESS / "baseline.json", HARNESS / "thresholds.json", SAMPLE)}
    proc = run("--out", tmp_path / "public", "--private-dir", private, "--update-baseline")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert (private / "baseline.json").is_file() and (private / "results" / "results.json").is_file()
    assert {p: p.read_bytes() for p in before} == before
    proc = run("--out", tmp_path / "public", "--private", "--check", env={**PUBLIC_ENV, PRIVATE_ENV: str(private)})
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "== public suite ==" in proc.stdout and "== private suite ==" in proc.stdout


@pytest.mark.skipif(not os.environ.get(PRIVATE_ENV), reason=f"{PRIVATE_ENV} is not set")
def test_users_private_suite_passes(tmp_path):
    private = Path(os.environ[PRIVATE_ENV]).expanduser()
    assert (private / "long_negatives.json").is_file(), f"{PRIVATE_ENV} is set but {private} has no long_negatives.json"
    proc = run("--out", tmp_path / "public", "--private", "--check", env=dict(os.environ))
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_multi_target_expected_counts_any_listed_skill_as_a_hit():
    score = _score_module()
    row = {"group": "eval", "should_trigger": True, "target": "skill:p/a", "targets": ["skill:p/a", "skill:p/b"]}
    assert score.classify(row, "skill:p/b") == "hit"
    assert score.classify(row, "skill:p/c") == "wrong"


def test_row_drift_fails_check_by_default(harness_run, tmp_path):
    res = json.loads((harness_run / "results.json").read_text())
    res["rows_sha"] = "0" * 64
    drift = tmp_path / "drift.json"
    drift.write_text(json.dumps(res))
    base = [sys.executable, str(HARNESS / "score.py"), "--check", str(HARNESS / "baseline.json"),
            "--thresholds", str(HARNESS / "thresholds.json"), "--results", str(drift)]
    assert subprocess.run(base, capture_output=True, text=True, timeout=60).returncode == 1
    assert subprocess.run(base + ["--allow-row-drift"], capture_output=True, text=True, timeout=60).returncode == 0


def test_empty_bucket_fails_check(harness_run, tmp_path):
    res = json.loads((harness_run / "results.json").read_text())
    res["summary"]["long_negatives"] = {"n": 0, "fires": 0, "fire_rate": 0, "acceptable": 0, "silent": 0}
    empty = tmp_path / "empty.json"
    empty.write_text(json.dumps(res))
    proc = subprocess.run(
        [sys.executable, str(HARNESS / "score.py"), "--check", str(HARNESS / "baseline.json"),
         "--thresholds", str(HARNESS / "thresholds.json"), "--results", str(empty), "--allow-row-drift"],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 1 and "empty bucket" in proc.stderr


def test_compare_inferred_counts_slugs_of_skills_present_on_one_side(tmp_path, capsys):
    score = _score_module()
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(json.dumps({"skill:m/p/x": ["security", "python"], "skill:m/p/y": ["review"]}))
    b.write_text(json.dumps({"skill:m/p/y": ["review"]}))
    score.compare_inferred(a, b)
    assert "lost 2" in capsys.readouterr().out
