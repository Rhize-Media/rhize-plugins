import importlib.util
import json
import stat
import subprocess
from pathlib import Path

import pytest


REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "rhize-core" / "scripts" / "evaluation_setup.py"
SPEC = importlib.util.spec_from_file_location("evaluation_setup", SCRIPT)
evaluation_setup = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(evaluation_setup)


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["python3", str(SCRIPT), *args],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )


def setup_component(state_root: Path, plugin: str = "rhize-ops", *extra: str) -> dict:
    completed = run_cli(
        "setup", "--repo-root", str(REPO), "--state-root", str(state_root),
        "--capture-mode", "aggressive_local", "--plugin", plugin, *extra,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    return json.loads(completed.stdout)


def valid_metrics() -> dict:
    return {
        "correctness_pass": True,
        "verification_required": 1,
        "verification_completed": 1,
        "verification_passed": 1,
        "routing_true_positives": 1,
        "routing_false_positives": 0,
        "routing_false_negatives": 0,
        "tokens": {"input": None, "output": None, "cache_read": None, "cache_write": None},
        "tokens_unavailable_reason": "host_not_exposed",
        "latency_ms": 12.5,
        "tool_calls": None,
        "tool_calls_unavailable_reason": "host_not_exposed",
        "follow_up_reads": 0,
        "corrections": 0,
        "rework_events": 0,
        "failures": 0,
        "refusals": 0,
    }


def test_catalog_covers_every_skill_and_groups_obsidian_with_context() -> None:
    completed = run_cli("validate", "--repo-root", str(REPO))
    assert completed.returncode == 0, completed.stdout + completed.stderr
    result = json.loads(completed.stdout)
    assert result["plugin_skills"] == 78
    ops = next(c for c in evaluation_setup.validate_catalog(REPO)["components"] if c["id"] == "rhize-ops")
    assert "icm-workflow" in ops["skills"]
    assert result["components"] == 14
    procedural = next(c for c in evaluation_setup.validate_catalog(REPO)["components"] if c["id"] == "procedural-memory")
    assert "graph-workflow-builder" in procedural["skills"]
    benchmark = next(b for b in procedural["benchmarks"] if b["id"] == "graph-workflow-authoring-v1")
    assert benchmark["natural_capture_eligible"] is False
    assert result["domains"]["knowledge-context"] == [
        "obsidian-second-brain", "rhize-context-manager", "procedural-memory"
    ]
    assert "rhize-ops" not in result["domains"]["knowledge-context"]
    assert result["domains"]["platform"] == ["rhize-core"]
    assert result["domains"]["operations"] == ["rhize-ops", "rhize-tasks", "rhize-outreach"]


def test_catalog_rejects_runner_path_traversal(tmp_path: Path) -> None:
    catalog = json.loads((REPO / "rhize-core/setup/evaluation-catalog.json").read_text())
    catalog["components"][0]["suites"][0]["path"] = "../outside.py"
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(catalog))
    with pytest.raises(evaluation_setup.SetupError, match="without traversal"):
        evaluation_setup.validate_catalog(REPO, path)


def test_catalog_rejects_component_domain_disagreement(tmp_path: Path) -> None:
    catalog = json.loads((REPO / "rhize-core/setup/evaluation-catalog.json").read_text())
    catalog["components"][0]["domain"] = "operations"
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(catalog))
    with pytest.raises(evaluation_setup.SetupError, match="disagrees with the domain inventory"):
        evaluation_setup.validate_catalog(REPO, path)


def test_setup_preserves_confirmed_baseline_and_private_state(tmp_path: Path) -> None:
    state_root = tmp_path / "state"
    decisions = tmp_path / "decisions.json"
    decisions.write_text(json.dumps({
        "plugins": {
            "obsidian-second-brain": {
                "status": "confirmed",
                "label": "manual vault search and review",
                "version": "2026-08-31",
                "validation_method": "same-vault answer key"
            }
        }
    }))
    first = setup_component(state_root, "obsidian-second-brain", "--baseline-decisions", str(decisions))
    assert first["components"]["obsidian-second-brain"]["baseline_status"] == "confirmed"
    config_path = state_root / "config.json"
    config = json.loads(config_path.read_text())
    baseline_id = config["plugins"]["obsidian-second-brain"]["baseline"]["baseline_id"]
    second = setup_component(state_root, "obsidian-second-brain")
    assert second["capture_mode"] == "aggressive_local"
    rerun = json.loads(config_path.read_text())
    assert rerun["plugins"]["obsidian-second-brain"]["baseline"]["baseline_id"] == baseline_id
    assert stat.S_IMODE(state_root.stat().st_mode) == 0o700
    assert stat.S_IMODE(config_path.stat().st_mode) == 0o600
    assert stat.S_IMODE((state_root / "hmac.key").stat().st_mode) == 0o600


def test_scoped_setup_supports_mixed_capture_modes(tmp_path: Path) -> None:
    state_root = tmp_path / "state"
    setup_component(state_root, "rhize-ops")
    completed = run_cli(
        "setup", "--repo-root", str(REPO), "--state-root", str(state_root),
        "--capture-mode", "deterministic_only", "--plugin", "obsidian-second-brain",
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    config = json.loads((state_root / "config.json").read_text())
    assert config["capture_mode"] == "mixed"
    assert config["plugins"]["rhize-ops"]["capture_mode"] == "aggressive_local"
    assert config["plugins"]["obsidian-second-brain"]["capture_mode"] == "deterministic_only"


def test_free_smoke_runs_in_isolated_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RHIZE_SETUP_SENTINEL_SECRET", "must-not-be-forwarded")
    completed = run_cli(
        "setup", "--repo-root", str(REPO), "--state-root", str(tmp_path / "state"),
        "--capture-mode", "deterministic_only", "--plugin", "procedural-memory",
        "--run-free-smoke",
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    suites = json.loads(completed.stdout)["components"]["procedural-memory"]["suite_statuses"]
    assert suites == {"procedural-memory-local": "pass", "procedural-memory-portable-schema": "pass"}


def test_suite_timeout_is_recorded_as_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    catalog = evaluation_setup.validate_catalog(REPO)
    suite = catalog["components"][0]["suites"][0]

    def time_out(*args: object, **kwargs: object) -> None:
        raise subprocess.TimeoutExpired(cmd="offline-suite", timeout=1)

    monkeypatch.setattr(evaluation_setup.subprocess, "run", time_out)
    result = evaluation_setup.run_suite(REPO, tmp_path / "state", suite)
    assert result["status"] == "fail"
    assert result["reason"] == "timeout"


def test_receipt_lifecycle_is_append_only_and_source_free(tmp_path: Path) -> None:
    state_root = tmp_path / "state"
    setup_component(state_root)
    source = tmp_path / "sensitive-input.txt"
    sensitive = "client prompt and /private/customer/path must never be stored"
    source.write_text(sensitive)
    reserved = run_cli(
        "reserve", "--state-root", str(state_root), "--plugin", "rhize-ops",
        "--benchmark", "operations-existing-vs-rhize", "--variant", "A",
        "--input-file", str(source),
    )
    assert reserved.returncode == 0, reserved.stdout + reserved.stderr
    run_id = json.loads(reserved.stdout)["run_id"]
    receipt_path = next((state_root / "receipts").glob("*.jsonl"))
    pending_text = receipt_path.read_text()
    assert sensitive not in pending_text
    assert str(source) not in pending_text
    metrics = tmp_path / "metrics.json"
    metrics.write_text(json.dumps(valid_metrics()))
    finalized = run_cli(
        "finalize", "--state-root", str(state_root), "--run-id", run_id,
        "--status", "completed", "--metrics", str(metrics),
    )
    assert finalized.returncode == 0, finalized.stdout + finalized.stderr
    rows = [json.loads(line) for line in receipt_path.read_text().splitlines()]
    assert [row["status"] for row in rows] == ["pending", "completed"]
    assert rows[0]["input_fingerprint"] == rows[1]["input_fingerprint"]
    assert stat.S_IMODE(receipt_path.stat().st_mode) == 0o600
    duplicate = run_cli(
        "finalize", "--state-root", str(state_root), "--run-id", run_id,
        "--status", "completed", "--metrics", str(metrics),
    )
    assert duplicate.returncode == 2
    assert "already terminal" in duplicate.stderr
    audit = run_cli("audit", "--state-root", str(state_root), "--stale-after-hours", "0")
    assert audit.returncode == 0
    assert json.loads(audit.stdout)["pending"] == 0


def test_receipt_rejects_unexplained_missing_counters(tmp_path: Path) -> None:
    state_root = tmp_path / "state"
    setup_component(state_root)
    source = tmp_path / "input.txt"
    source.write_text("bounded fixture")
    reserved = run_cli(
        "reserve", "--state-root", str(state_root), "--plugin", "rhize-ops",
        "--benchmark", "operations-existing-vs-rhize", "--variant", "B",
        "--input-file", str(source),
    )
    run_id = json.loads(reserved.stdout)["run_id"]
    metrics = valid_metrics()
    metrics["tokens_unavailable_reason"] = None
    metrics_path = tmp_path / "metrics.json"
    metrics_path.write_text(json.dumps(metrics))
    completed = run_cli(
        "finalize", "--state-root", str(state_root), "--run-id", run_id,
        "--status", "incomplete", "--metrics", str(metrics_path),
    )
    assert completed.returncode == 2
    assert "must exactly explain" in completed.stderr


def test_completed_receipt_requires_complete_passing_verification(tmp_path: Path) -> None:
    state_root = tmp_path / "state"
    setup_component(state_root)
    source = tmp_path / "input.txt"
    source.write_text("bounded fixture")
    reserved = run_cli(
        "reserve", "--state-root", str(state_root), "--plugin", "rhize-ops",
        "--benchmark", "operations-existing-vs-rhize", "--variant", "B",
        "--input-file", str(source),
    )
    run_id = json.loads(reserved.stdout)["run_id"]
    metrics = valid_metrics()
    metrics["verification_completed"] = 0
    metrics["verification_passed"] = 0
    metrics_path = tmp_path / "metrics.json"
    metrics_path.write_text(json.dumps(metrics))
    completed = run_cli(
        "finalize", "--state-root", str(state_root), "--run-id", run_id,
        "--status", "completed", "--metrics", str(metrics_path),
    )
    assert completed.returncode == 2
    assert "complete, passing verification" in completed.stderr


def test_setup_rejects_corrupt_existing_config(tmp_path: Path) -> None:
    state_root = tmp_path / "state"
    setup_component(state_root)
    config_path = state_root / "config.json"
    config = json.loads(config_path.read_text())
    config["unexpected"] = "must not survive"
    config_path.write_text(json.dumps(config))
    completed = run_cli(
        "setup", "--repo-root", str(REPO), "--state-root", str(state_root),
        "--capture-mode", "aggressive_local", "--plugin", "rhize-ops",
    )
    assert completed.returncode == 2
    assert "must contain exactly" in completed.stderr


def test_central_orchestrator_delegates_to_scoped_evaluation_setup() -> None:
    """/rhize-core:setup (repo-shape R-B; moved verbatim from /rhize-ops:rhize-setup) is the
    canonical orchestrator every wizard's own evaluation-baseline suggestion points back at."""
    central = (REPO / "rhize-core/commands/setup.md").read_text()
    assert "--run-free-smoke" in central
    assert "aggressive_local" in central
    assert "observational" in central
    scoped = {
        "obsidian-second-brain/commands/vault-setup.md": "obsidian-second-brain",
        "rhize-context-manager/commands/context-setup.md": "rhize-context-manager",
        "rhize-devflow/commands/devflow-setup.md": "rhize-devflow",
        "rhize-ops/commands/delegate-setup.md": "rhize-ops",
        "rhize-tasks/skills/rhize-tasks-setup/SKILL.md": "rhize-tasks",
    }
    for relative_path, component in scoped.items():
        contents = (REPO / relative_path).read_text()
        assert f"--plugin {component}" in contents
        assert "/rhize-core:setup" in contents  # the hub wizard (repo-shape R-B); rhize-ops:rhize-setup only forwards


def test_rhize_ops_adapter_forwards_when_core_present_and_continues_when_absent() -> None:
    """The rhize-ops one-release compatibility adapter (repo-shape R-B, Codex F6) covers both
    branches: forward to rhize-core:setup when it's installed and stop, or run the same
    orchestrator prose from its own byte-identical fallback copies when it isn't."""
    adapter = (REPO / "rhize-ops/commands/rhize-setup.md").read_text()
    # Branch 1: forwards to rhize-core:setup when rhize-core is installed.
    assert "rhize-core" in adapter
    assert "rhize-core:setup" in adapter
    assert "stop" in adapter.lower()
    # Branch 2: otherwise runs the full orchestrator prose itself -- the same markers
    # test_central_orchestrator_delegates_to_scoped_evaluation_setup checks on the canonical copy.
    assert "--run-free-smoke" in adapter
    assert "aggressive_local" in adapter
    assert "observational" in adapter
    # And the fallback body is byte-identical to rhize-core's canonical copy (drift-tested more
    # thoroughly by tests/config-lint/test_platform_fallback_drift.py for the scripts/assets;
    # this pins the command-body half of that same contract).
    central_body = (REPO / "rhize-core/commands/setup.md").read_text().split("# /rhize-core:setup", 1)[1]
    adapter_body = adapter.split("# /rhize-core:setup", 1)[1]
    assert central_body == adapter_body


def test_wizard_handshake_stops_when_invoked_by_the_orchestrator() -> None:
    """devflow-setup and context-setup are invoked by the central orchestrator via the
    Skill tool with args=["--from-rhize-setup"] (hybrid-setup-wizard.md R2). They must
    parse $ARGUMENTS and stop rather than re-invoking /rhize-core:setup, which would
    loop back into the same run; a standalone run instead suggests it."""
    for relative_path in (
        "rhize-devflow/commands/devflow-setup.md",
        "rhize-context-manager/commands/context-setup.md",
    ):
        contents = (REPO / relative_path).read_text()
        assert "$ARGUMENTS" in contents
        assert "--from-rhize-setup" in contents
        assert "suggest" in contents.lower()


def test_every_wizard_target_tolerates_the_handshake_flag() -> None:
    """The orchestrator passes `--from-rhize-setup` to EVERY `wizard.skill` (the manifest
    default when `args` is unset), so every target command must say what it does with the
    token — the 2026-09-02 advisor pass found three targets that parsed $ARGUMENTS for their
    own keywords and would have misread it."""
    seen = 0
    for manifest_path in sorted(REPO.glob("*/setup/manifest.json")):
        wizard = json.loads(manifest_path.read_text()).get("wizard")
        if not wizard:
            continue
        plugin, command = wizard["skill"].split(":", 1)
        command_path = REPO / plugin / "commands" / f"{command}.md"
        assert command_path.is_file(), wizard["skill"]
        contents = command_path.read_text()
        assert contents.startswith("---") and "description:" in contents.split("---", 2)[1], wizard["skill"]
        assert "--from-rhize-setup" in contents, f"{wizard['skill']} never mentions the handshake token"
        assert "$ARGUMENTS" in contents, f"{wizard['skill']} never reads $ARGUMENTS"
        seen += 1
    assert seen >= 5
