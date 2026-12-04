import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time
import uuid

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "rhize-ops/scripts/agent_bridge.py"
spec = importlib.util.spec_from_file_location("agent_bridge", SCRIPT)
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


def request(**extra):
    return dict(request_id=str(uuid.uuid4()), target="codex", model="gpt-5.6-terra",
                prompt="Fix the addition function", authority="User authorized this fixture", **extra)


@pytest.fixture
def repo(tmp_path):
    path = tmp_path.resolve() / "repo"
    path.mkdir()
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    (path / "math.py").write_text("def add(a, b): return a - b\n")
    subprocess.run(["git", "-C", str(path), "add", "math.py"], check=True)
    subprocess.run(["git", "-C", str(path), "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                    "commit", "-qm", "fixture"], check=True)
    return path


def task_request(repo):
    return request(repository=str(repo), expected_head=subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip(),
        context_files=["math.py"], editable_paths=["math.py", "new.py"])


def answer(changes=None):
    return dict(status="completed", summary="Changed addition", findings=[], changes=changes or [])


def wait(bridge, job):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        value = bridge.status(job["job_id"])
        if value["status"] in b.TERMINAL:
            return value
        time.sleep(.01)
    pytest.fail("job did not finish")


@pytest.mark.parametrize("origin,target,pinned,stale", [
    ("codex", "claude", "claude-fable-5-2", "claude-fable-5-1"),
    ("claude", "codex", "gpt-6-astra", "gpt-6.1-sol"),
])
def test_deployment_model_pin_defaults_and_rejects_substitution(origin, target, pinned, stale):
    supplied = {**request(), "target": target, "model": pinned}
    policy = {target: pinned}
    assert b.validate_request("review", supplied, origin, policy)["model"] == pinned
    omitted = {k: v for k, v in supplied.items() if k != "model"}
    assert b.validate_request("review", omitted, origin, policy)["model"] == pinned
    assert "model" not in omitted
    with pytest.raises(b.BridgeError, match="model policy requires"):
        b.validate_request("review", {**supplied, "model": stale}, origin, policy)
    with pytest.raises(b.BridgeError, match="explicit native model"):
        b.validate_request("review", omitted, origin)
    for tool in b.tools_schema(origin, policy)[:2]:
        schema = tool["inputSchema"]
        assert schema["properties"]["model"]["enum"] == [pinned]
        assert schema["properties"]["model"]["default"] == pinned
        assert "model" not in schema["required"]
    assert "model" in b.tools_schema(origin)[0]["inputSchema"]["required"]


@pytest.mark.parametrize("policy", [{"muse": "muse-wonder-1.0"}, {"claude": "fable"}, {"codex": "gpt-6-astra;bad"}])
def test_invalid_model_policy_rejected_before_creating_state(tmp_path, policy):
    root = tmp_path.resolve() / "state"
    with pytest.raises(b.BridgeError):
        b.Bridge(root, "claude", model_policy=policy)
    assert not root.exists()


def test_pinned_job_is_idempotent_and_failure_retains_requested_model(monkeypatch, tmp_path):
    monkeypatch.setattr(b, "authenticated", lambda *args: False)
    bridge = b.Bridge(tmp_path.resolve() / "state", "claude", {"codex": "codex"}, {"codex": "gpt-6-astra"})
    try:
        supplied = {k: v for k, v in request().items() if k != "model"}
        result = wait(bridge, bridge.submit("review", supplied))
        assert result["status"] == "failed"
        assert result["requested_model"] == "gpt-6-astra"
        assert result["observed_model"] is None
        assert result["model_identity_status"] == "unattested"
        assert not result["actually_ran"]
        assert bridge.submit("review", {**supplied, "model": "gpt-6-astra"}) == result
        with pytest.raises(b.BridgeError, match="model policy requires"):
            bridge.submit("review", request())
        assert bridge.db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 1
    finally:
        bridge.close()


@pytest.mark.parametrize("name", [".", "../a", "/a", "a//b", "a/./b", ".env", ".github/workflows/x.yml",
                                  "foo/.config", "payment.py", "secrets/key", "a\\b"])
def test_protected_paths(name):
    with pytest.raises(b.BridgeError):
        b.relative_path(name)


def test_snapshot_head_symlinks_and_limits(repo):
    args = b.validate_request("task", task_request(repo), "claude")
    assert b.snapshot("task", args)["files"]["new.py"] is None
    with pytest.raises(b.BridgeError, match="HEAD"):
        b.snapshot("task", {**args, "expected_head": "wrong"})
    (repo / "math.py").unlink()
    (repo / "math.py").symlink_to("new.py")
    with pytest.raises(b.BridgeError, match="symlink"):
        b.snapshot("task", args)


@pytest.mark.parametrize("restriction", ["review only", "no provider calls", "no credential access", "keep Arm A authoritative", "shadow only"])
def test_projected_worker_packet_preserves_explicit_constraints_and_failure(repo, restriction):
    args = b.validate_request("task", {
        **task_request(repo),
        "prompt": f"Objective: correct addition. Done: mathematical sum. Scope: math.py. Constraint: {restriction}.",
        "evidence": "Latest failure: add(2,3) returned -1; acceptance is pending.",
    }, "claude")
    before = b.snapshot("task", args)
    (repo / "unrelated.log").write_text("irrelevant-upstream-sentinel")
    assert b.snapshot("task", args) == before
    assert restriction in before["prompt"]
    assert "acceptance is pending" in before["evidence"]
    assert before["expected_head"] == args["expected_head"]
    assert set(before["files"]) == {"math.py", "new.py"}
    (repo / "math.py").write_text("def add(a, b): return a + b\n")
    after = b.snapshot("task", args)
    assert after["files"] != before["files"]
    assert after["prompt"] == before["prompt"] and after["evidence"] == before["evidence"]
    assert "irrelevant-upstream-sentinel" not in b.canonical(after)


@pytest.mark.parametrize("before,after", [("old", "new"), ("old\n", "new"), (None, "new"), (None, ""), ("old", "")])
def test_patch_applies_and_source_unchanged(tmp_path, before, after):
    root = tmp_path.resolve()
    source = root / "source"
    source.mkdir()
    if before is not None:
        (source / "file.txt").write_text(before)
    result = b.materialize(root, {"files": {"file.txt": before}}, answer([{"path": "file.txt", "content": after}]))
    assert (source / "file.txt").read_text() == before if before is not None else not (source / "file.txt").exists()
    subprocess.run(["git", "apply", result["patch"]], cwd=source, check=True, capture_output=True)
    assert (source / "file.txt").read_text() == after


def test_scope_and_review_reject_changes():
    change = answer([{"path": "other.py", "content": "x"}])
    with pytest.raises(b.BridgeError, match="out-of-scope"):
        b.validate_answer(change, "task", {"editable_paths": ["math.py"]})
    with pytest.raises(b.BridgeError, match="forbidden"):
        b.validate_answer(change, "review", {})


def test_environment_and_commands(monkeypatch, tmp_path):
    for key in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_BASE_URL", "OPENAI_BASE_URL", "N8N_EXECUTOR_TOKEN"):
        monkeypatch.setenv(key, "must-not-inherit")
        assert key not in b.worker_env()
    assert b.worker_env()["RHIZE_BRIDGE_CHILD"] == "1"
    for host, model in [("claude", "claude-sonnet-5"), ("codex", "gpt-5.6-terra")]:
        command = b.worker_command(host, host, model, "medium", tmp_path)
        assert "--dangerously-skip-permissions" not in command
        assert "--dangerously-bypass-approvals-and-sandbox" not in command
        assert model in command
    assert "features.shell_tool=false" in command


def test_codex_worker_home_has_only_the_auth_symlink(monkeypatch, tmp_path):
    source = tmp_path / "user-codex"
    source.mkdir()
    (source / "auth.json").write_text("{}")
    (source / "AGENTS.md").write_text("global instructions")
    (source / "skills").mkdir()
    monkeypatch.setenv("CODEX_HOME", str(source))
    root = tmp_path.resolve() / "state"
    home = b.codex_worker_home(root)
    assert home == root / "codex-home" and b.codex_worker_home(root) == home
    assert sorted(p.name for p in home.iterdir()) == ["auth.json"]
    assert (home / "auth.json").is_symlink() and (home / "auth.json").resolve() == (source / "auth.json").resolve()
    assert b.worker_env(home)["CODEX_HOME"] == str(home)
    command = b.worker_command("codex", "codex", "gpt-6-astra", "low", tmp_path)
    assert "skills.include_instructions=false" in command and 'cli_auth_credentials_store="file"' in command
    (home / "AGENTS.md").write_text("planted")
    with pytest.raises(b.BridgeError, match="global instructions"):
        b.codex_worker_home(root)
    (home / "AGENTS.md").unlink()
    (home / "auth.json").unlink()
    (home / "auth.json").write_text("{}")  # a copied credential is refused, never reused
    with pytest.raises(b.BridgeError, match="expected symlink"):
        b.codex_worker_home(root)


def test_codex_job_runs_auth_check_and_worker_in_worker_home(monkeypatch, tmp_path):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "user-codex"))
    envs = []
    monkeypatch.setattr(b, "authenticated", lambda *a: envs.append(a[4]) or True)
    output = "\n".join(map(json.dumps, [
        {"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(answer())}},
        {"type": "turn.completed"}]))
    monkeypatch.setattr(b, "run_process", lambda *a: envs.append(a[5]) or (0, output, ""))
    bridge = b.Bridge(tmp_path.resolve() / "state", "claude", {"codex": "codex"})
    try:
        assert wait(bridge, bridge.submit("review", request()))["status"] == "completed"
    finally:
        bridge.close()
    assert [e["CODEX_HOME"] for e in envs] == [str(tmp_path.resolve() / "state" / "codex-home")] * 2

def test_native_failure_identity_and_tools():
    with pytest.raises(b.BridgeError, match="mismatched"):
        b.parse_native("claude", json.dumps(dict(subtype="success", modelUsage={"different": {}}, structured_output=answer())), "claude-sonnet-5")
    for event in [{"type": "turn.failed"}, {"type": "item.started", "item": {"type": "command_execution"}}]:
        with pytest.raises(b.BridgeError):
            b.parse_native("codex", json.dumps(event), "gpt-5.6-terra")


def test_attested_model_match():
    model = "claude-sonnet-5"
    output = json.dumps(dict(subtype="success", modelUsage={model: {}}, structured_output=answer()))
    parsed, metadata = b.parse_native("claude", output, model)
    assert parsed == answer()
    assert metadata["requested_model"] == metadata["observed_model"] == model
    assert metadata["model_identity_source"] == "native_model_usage"
    assert metadata["model_identity_status"] == "attested"
    assert metadata["model_identity_reason"] is None


@pytest.mark.parametrize("reported_model", [None, "gpt-6.1-sol", "gpt-6.1-luna"],
                         ids=["missing-field", "unverified-match", "unverified-mismatch"])
def test_codex_served_model_is_unattested(reported_model):
    result = answer()
    result["summary"] = "I am gpt-6.1-sol"
    completed = {"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 20}}
    if reported_model is not None:
        completed["model"] = reported_model
    output = '\n'.join(map(json.dumps, [
        {"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(result)}}, completed]))
    parsed, metadata = b.parse_native("codex", output, "gpt-6.1-sol")
    assert parsed == result
    assert metadata["requested_model"] == "gpt-6.1-sol"
    assert metadata["observed_model"] is None
    assert metadata["usage"] == completed["usage"]
    assert metadata["model_identity_source"] == "unavailable"
    assert metadata["model_identity_status"] == "unattested"
    assert "served model" in metadata["model_identity_reason"]
    assert "codex exec --json" in metadata["model_identity_reason"]


def test_review_persists_unattested_model(monkeypatch, tmp_path):
    monkeypatch.setattr(b, "authenticated", lambda *a: True)
    output = '\n'.join(map(json.dumps, [
        {"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(answer())}},
        {"type": "turn.completed"}]))
    monkeypatch.setattr(b, "run_process", lambda *a: (0, output, ""))
    bridge = b.Bridge(tmp_path.resolve() / "state", "claude", {"codex": "codex"})
    try:
        result = wait(bridge, bridge.submit("review", request()))
        assert result["status"] == "completed"
        assert result["model_identity_status"] == "unattested"
        assert result["model_identity_reason"]
        assert result["observed_model"] is None
        assert bridge.status(result["job_id"]) == result
    finally:
        bridge.close()


def test_failed_live_probe_never_becomes_success(monkeypatch, tmp_path):
    probe = json.loads((Path(__file__).parent / "fixtures/codex-exec-0.163.0-probe.json").read_text())
    monkeypatch.setattr(b, "authenticated", lambda *a: True)
    monkeypatch.setattr(b, "run_process", lambda *a: (probe["exit_code"], probe["stdout"], probe["stderr"]))
    bridge = b.Bridge(tmp_path.resolve() / "state", "claude", {"codex": "codex"})
    try:
        result = wait(bridge, bridge.submit("review", request()))
        assert result["status"] == "failed"
        assert result["reason"] == "native CLI exited unsuccessfully"
        assert result.get("observed_model") is None
    finally:
        bridge.close()


def test_jobs_idempotence_and_isolated_results(monkeypatch, tmp_path, repo):
    calls = []
    monkeypatch.setattr(b, "authenticated", lambda *a: True)
    def run(*args):
        calls.append(args)
        return 0, "\n".join(map(json.dumps, [
            {"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(answer([{"path": "math.py", "content": "def add(a, b): return a + b\n"}]))}},
            {"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 20}}])), ""
    monkeypatch.setattr(b, "run_process", run)
    bridge = b.Bridge(tmp_path.resolve() / "state", "claude", {"codex": "codex"})
    other = b.Bridge(tmp_path.resolve() / "state", "claude")
    try:
        args = task_request(repo)
        first = bridge.submit("task", args)
        result = wait(bridge, first)
        assert result["status"] == "completed"
        assert other.submit("task", args) == result
        assert len(calls) == 1
        assert result["observed_model"] is None
        assert result["model_identity_source"] == "unavailable"
        assert result["model_identity_status"] == "unattested"
        assert result["model_identity_reason"]
        assert result["source"]["file_hashes"]["math.py"] == b.digest((repo / "math.py").read_bytes())
        assert "a - b" in (repo / "math.py").read_text()
        scope = {}
        exec((Path(result["workspace"]) / "math.py").read_text(), scope)
        assert scope["add"](2, 4) == 6
        with pytest.raises(b.BridgeError, match="different input"):
            bridge.submit("task", {**args, "prompt": "different"})
    finally:
        other.close()
        bridge.close()


def test_restart_detects_interruption(tmp_path):
    bridge = b.Bridge(tmp_path.resolve() / "state", "claude")
    job = str(uuid.uuid4())
    bridge.db.execute("INSERT INTO jobs VALUES (?,?,?,?,?)", (job, "claude", str(uuid.uuid4()), "x", json.dumps({"status": "running"})))
    assert bridge.status(job)["status"] == "interrupted"
    bridge.close()


@pytest.mark.parametrize("mode", ["timeout", "cancel", "output"])
def test_process_deadline_cancel_output_and_cleanup(tmp_path, mode):
    event = threading.Event()
    code = "import os,time; print(os.getpid(),flush=True); time.sleep(20)"
    if mode == "cancel":
        timer = threading.Timer(.15, event.set)
        timer.start()
    if mode == "output":
        code = "print('x' * 3000000)"
    start = time.monotonic()
    with pytest.raises(b.BridgeError, match={"timeout": "timed_out", "cancel": "cancelled", "output": "limit"}[mode]):
        b.run_process([sys.executable, "-c", code], b"", tmp_path, .3 if mode == "timeout" else 5, event)
    assert time.monotonic() - start < 3


def test_stdio_protocol(tmp_path):
    messages = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "request_review", "arguments": {}}}]
    run = subprocess.run([sys.executable, str(SCRIPT), "--origin", "codex", "--state-dir", str(tmp_path.resolve() / "state")],
                         input="\n".join(map(json.dumps, messages)) + "\n", text=True, capture_output=True, timeout=10)
    assert run.returncode == 0, run.stderr
    rows = [json.loads(line) for line in run.stdout.splitlines()]
    assert len(rows) == 3
    assert len(rows[1]["result"]["tools"]) == 4
    assert rows[1]["result"]["tools"][0]["inputSchema"]["properties"]["target"]["enum"] == ["claude"]
    assert rows[2]["result"]["isError"] is True


@pytest.mark.parametrize("origin,target,pinned,stale", [
    ("codex", "claude", "claude-fable-5-2", "claude-fable-5-1"),
    ("claude", "codex", "gpt-6-astra", "gpt-6.1-sol"),
])
def test_stdio_advertises_pin_and_rejects_stale_model(tmp_path, origin, target, pinned, stale):
    messages = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
            "name": "request_review", "arguments": {**request(), "target": target, "model": stale}}},
        {"jsonrpc": "2.0", "id": 4, "method": "ping"},
    ]
    run = subprocess.run([sys.executable, str(SCRIPT), "--origin", origin, "--state-dir", str(tmp_path.resolve() / "state"),
                          "--claude-model", "claude-fable-5-2", "--codex-model", "gpt-6-astra"],
                         input="\n".join(map(json.dumps, messages)) + "\n", text=True, capture_output=True, timeout=10)
    assert run.returncode == 0, run.stderr
    rows = [json.loads(line) for line in run.stdout.splitlines()]
    schema = rows[1]["result"]["tools"][0]["inputSchema"]
    assert schema["properties"]["model"]["enum"] == [pinned]
    assert "model" not in schema["required"]
    assert rows[2]["result"]["isError"] is True
    assert "model policy requires" in rows[2]["result"]["content"][0]["text"]
    assert rows[3]["result"] == {}


def test_kills_descendant_process_group(tmp_path):
    pidfile = tmp_path / 'pids'
    code = "import os,time; child=os.fork(); open(%r,'a').write(str(os.getpid())+'\\n'); time.sleep(30)" % str(pidfile)
    with pytest.raises(b.BridgeError, match="timed_out"):
        b.run_process([sys.executable, "-c", code], b"", tmp_path, .5, threading.Event())
    pids = pidfile.read_text().splitlines()
    assert len(pids) == 2
    for pid in pids:
        state = subprocess.run(["ps", "-o", "stat=", "-p", pid], capture_output=True, text=True).stdout.strip()
        assert not state or state.startswith("Z")


def test_backpressure_duplicate_pending_and_close(monkeypatch, tmp_path):
    calls = []
    def auth(host, binary, directory, cancel, env=None):
        calls.append(host)
        cancel.wait(5)
        raise b.BridgeError("cancelled")
    monkeypatch.setattr(b, "authenticated", auth)
    bridge = b.Bridge(tmp_path.resolve() / "state", "claude", {"codex": "codex"})
    try:
        args = request()
        first = bridge.submit("review", args)
        assert bridge.submit("review", args)["job_id"] == first["job_id"]
        second = bridge.submit("review", request())
        with pytest.raises(b.BridgeError, match="busy"):
            bridge.submit("review", request())
        assert bridge.cancel(first["job_id"])["cancellation_requested"]
        assert wait(bridge, first)["status"] == "cancelled"
    finally:
        bridge.close()
    reopened = b.Bridge(tmp_path.resolve() / "state", "claude")
    try:
        assert reopened.status(second["job_id"])["status"] == "cancelled"
        assert len(calls) == 2
    finally:
        reopened.close()


@pytest.mark.parametrize("failure", ["auth", "exit", "json", "scope"])
@pytest.mark.parametrize("origin,target,model", [("claude", "codex", "gpt-5.6-terra"), ("codex", "claude", "claude-sonnet-5")])
def test_job_failures_never_become_success(monkeypatch, tmp_path, failure, origin, target, model):
    monkeypatch.setattr(b, "authenticated", lambda *args: failure != "auth")
    result = answer([{"path": "math.py", "content": "bad"}])
    out = json.dumps(dict(subtype="success", modelUsage={model: {}}, structured_output=result)) if target == "claude" else '\n'.join(map(json.dumps, [
        {"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(result)}}, {"type": "turn.completed"}]))
    monkeypatch.setattr(b, "run_process", lambda *a: (1 if failure == "exit" else 0, "broken" if failure == "json" else out, ""))
    bridge = b.Bridge(tmp_path.resolve() / "state", origin, {target: target})
    try:
        args = request()
        args.update(target=target, model=model)
        value = wait(bridge, bridge.submit("review", args))
        assert value["status"] == "failed"
        assert "workspace" not in value
        assert value["actually_ran"] is (failure != "auth")
    finally:
        bridge.close()


def _stdio(tmp_path, messages):
    run = subprocess.run([sys.executable, str(SCRIPT), "--origin", "codex", "--state-dir", str(tmp_path.resolve() / "state")],
                         input="\n".join(map(json.dumps, messages)) + "\n", text=True, capture_output=True, timeout=10)
    assert run.returncode == 0, run.stderr
    return [json.loads(line) for line in run.stdout.splitlines()]


@pytest.mark.parametrize(("requested", "answered"), [("2025-03-26", "2025-03-26"), ("2025-11-25", "2025-11-25"),
                                                     ("2026-07-28", "2025-11-25"), (None, "2025-11-25")])
def test_initialize_answers_requested_or_latest_supported(tmp_path, requested, answered):
    params = {} if requested is None else {"protocolVersion": requested}
    rows = _stdio(tmp_path, [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": params}])
    assert rows[0]["result"]["protocolVersion"] == answered
    assert "extensions" not in rows[0]["result"]["capabilities"]


def test_server_discover_is_a_non_modern_error_before_and_after_initialize(tmp_path):
    rows = _stdio(tmp_path, [{"jsonrpc": "2.0", "id": 1, "method": "server/discover", "params": {}},
                             {"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
                             {"jsonrpc": "2.0", "id": 3, "method": "server/discover", "params": {}}])
    for row in (rows[0], rows[2]):
        assert "result" not in row
        # -32601 is not a modern MCP error (those are -32020..-32099), so a
        # dual-era client falls back to initialize instead of staying modern.
        assert row["error"]["code"] == -32601
        assert row["error"]["data"]["supported"] == list(b.PROTOCOL_VERSIONS)
    assert rows[1]["result"]["protocolVersion"] == "2025-11-25"


@pytest.mark.parametrize("error", [subprocess.TimeoutExpired("git", 10), b.sqlite3.OperationalError("database is locked")])
def test_submission_operational_failure_keeps_connection_alive(monkeypatch, tmp_path, capsys, error):
    import io
    bridge = b.Bridge(tmp_path.resolve() / "state", "claude")
    def fail(*args):
        raise error
    monkeypatch.setattr(bridge, "submit", fail)
    messages = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "request_review", "arguments": {}}},
                {"jsonrpc": "2.0", "id": 3, "method": "ping"}]
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(("\n".join(map(json.dumps, messages)) + "\n").encode())))
    b.serve(bridge)
    rows = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert rows[1]["result"]["isError"] is True
    assert rows[2]["result"] == {}


def test_muse_origin_targets_either_worker_but_is_never_a_target(tmp_path):
    policy = {"claude": "claude-fable-5-2", "codex": "gpt-6-astra"}
    for target, pinned in policy.items():
        omitted = {**{k: v for k, v in request().items() if k != "model"}, "target": target}
        assert b.validate_request("review", omitted, "muse", policy)["model"] == pinned
    for bad in ("muse", "gemini"):
        with pytest.raises(b.BridgeError, match="different worker host"):
            b.validate_request("review", {**request(), "target": bad}, "muse", policy)
    with pytest.raises(b.BridgeError, match="invalid model policy host"):
        b.Bridge(tmp_path.resolve() / "state", "claude", model_policy={"muse": "claude-fable-5-2"})
    schema = b.tools_schema("muse", policy)[0]["inputSchema"]
    assert schema["properties"]["target"]["enum"] == ["claude", "codex"]
    assert "enum" not in schema["properties"]["model"] and "codex=gpt-6-astra" in schema["properties"]["model"]["description"]
    assert "model" not in schema["required"]
    assert "model" in b.tools_schema("muse", {"codex": "gpt-6-astra"})[0]["inputSchema"]["required"]


def test_stdio_muse_origin_lists_both_targets(tmp_path):
    messages = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
                    "name": "request_review", "arguments": {**request(), "target": "muse"}}}]
    run = subprocess.run([sys.executable, str(SCRIPT), "--origin", "muse", "--state-dir", str(tmp_path.resolve() / "state")],
                         input="\n".join(map(json.dumps, messages)) + "\n", text=True, capture_output=True, timeout=10)
    assert run.returncode == 0, run.stderr
    rows = [json.loads(line) for line in run.stdout.splitlines()]
    assert rows[1]["result"]["tools"][0]["inputSchema"]["properties"]["target"]["enum"] == ["claude", "codex"]
    assert rows[2]["result"]["isError"] is True


# ---- 1.2.0: access "inspect", job_status wait/list, submit lock, prune ----------------------------

GOLDEN_ARGV = {("claude", "claude-sonnet-5"): "e1d509da757e86cc48d8ef92826cab8a1187379490a14e5b823853a00b27ed6a",
               ("codex", "gpt-5.6-terra"): "f88345ee2f59aeae75d6676df9e45e093592d7353acb56663abaccf99de61028"}


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=Test", "-c", "user.email=test@example.invalid", *args],
                          check=True, capture_output=True, text=True).stdout.strip()


def head(repo):
    return git(repo, "rev-parse", "HEAD")


def inspect_request(repo, **extra):
    return request(access="inspect", repository=str(repo), expected_head=head(repo), inspect_paths=["math.py"], **extra)


def open_bridge(tmp_path, origin="claude", binaries=None, roots=None, **kw):
    return b.Bridge(tmp_path.resolve() / "state", origin, binaries or {"codex": "codex", "claude": "claude"},
                    inspect_roots=(tmp_path.resolve(),) if roots is None else roots, **kw)


def codex_events(*items, text=None):
    rows = [{"type": "item.completed", "item": item} for item in items]
    rows += [{"type": "item.completed", "item": {"type": "agent_message", "text": text or json.dumps(answer())}},
             {"type": "turn.completed", "usage": {"input_tokens": 1}}]
    return "\n".join(map(json.dumps, rows))


def claude_stream(uses=(), denied=(), tools=("Read", "Grep", "Glob", "StructuredOutput"), mcp=(), results=1,
                  model="claude-sonnet-5", init=True):
    rows = [{"type": "system", "subtype": "init", "tools": list(tools), "mcp_servers": list(mcp)}] if init else []
    for i, (name, params) in enumerate(uses):
        rows.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"t{i}", "name": name, "input": params}]}})
        rows.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{i}", "content": "x"}]}})
    for _ in range(results):
        rows.append({"type": "result", "subtype": "success", "is_error": False, "modelUsage": {model: {}},
                     "structured_output": answer(), "permission_denials": [{"tool_use_id": f"t{i}"} for i in denied]})
    rows.append({"type": "system", "subtype": "after_result"})  # the result event is not the last line
    return "\n".join(map(json.dumps, rows))


def test_default_argv_prompt_and_fingerprint_unchanged(tmp_path):
    import hashlib
    for (host, model), expected in GOLDEN_ARGV.items():
        command = b.worker_command(host, host, model, "high", Path("/job"))
        assert hashlib.sha256(b.canonical(command).encode()).hexdigest() == expected
        assert command == b.worker_command(host, host, model, "high", Path("/job"), "none", None)
    assert hashlib.sha256(b.SYSTEM.encode()).hexdigest() == "7ce707f61c071f3a877be835fc105968ef08693109298617fc6aca7eea6f9f8d"
    supplied = dict(request_id="00000000-0000-4000-8000-000000000000", target="codex", model="gpt-5.6-terra", prompt="p", authority="a")
    for extra, enabled in [({}, False), ({}, True), ({"access": "none"}, False), ({"access": "none"}, True)]:
        args = b.validate_request("review", {**supplied, **extra}, "claude", None, enabled)
        assert "access" not in args and "include_untracked" not in args
        assert b.digest(b.canonical({"kind": "review", "args": args, "origin": "claude"}).encode()) == \
            "819fb394a4b63de0ce4fdfdd9cfb75b99d6eac6828ba6ac776c47ece387b9893"
        assert b.snapshot("review", args) == {"kind": "review", "prompt": "p", "evidence": ""}


def test_inspect_argv_variants():
    job, ws = Path("/job"), Path("/job/workspace")
    claude = b.worker_command("claude", "claude", "claude-sonnet-5", "low", job, "inspect", ws)
    assert claude[claude.index("--tools") + 1] == "Read,Grep,Glob" and "--restricted" in claude and "--verbose" in claude
    assert claude[claude.index("--output-format") + 1] == "stream-json"
    assert claude[claude.index("--system-prompt") + 1] == b.SYSTEM_INSPECT != b.SYSTEM
    codex = b.worker_command("codex", "codex", "gpt-6-astra", "low", job, "inspect", ws)
    assert "--sandbox" not in codex and codex[codex.index("--cd") + 1] == str(ws)
    assert codex[codex.index("--output-schema") + 1] == "/job/schema.json"
    assert "features.shell_tool=false" not in codex and "features.apply_patch_freeform=false" in codex
    for setting in ('approval_policy="never"', "mcp_servers={}", 'web_search="disabled"', *b.CODEX_INSPECT_PROFILE):
        assert setting in codex
    assert "You have no tools" not in b.SYSTEM_INSPECT and "current working directory" in b.SYSTEM_INSPECT
    with pytest.raises(b.BridgeError):
        b.worker_command("codex", "codex", "gpt-6-astra", "low", job, "inspect")
    assert b.policy_hash("claude") != b.policy_hash("codex") and b.policy_hash("codex") == b.policy_hash("codex")


def test_tools_schema_advertises_inspect_only_with_roots():
    plain = b.tools_schema("claude")
    assert [t["name"] for t in plain] == ["request_review", "request_task", "job_status", "cancel_job"]
    review = plain[0]["inputSchema"]["properties"]
    assert review["access"]["enum"] == ["none"]
    assert not {"repository", "expected_head", "inspect_paths", "include_untracked"} & set(review)
    assert "access" not in plain[1]["inputSchema"]["properties"]
    assert plain[2]["inputSchema"]["required"] == [] and set(plain[2]["inputSchema"]["properties"]) == {"job_id", "wait_seconds"}
    assert plain[3]["inputSchema"]["required"] == ["job_id"]
    enabled = b.tools_schema("claude", None, True)[0]["inputSchema"]
    assert enabled["properties"]["access"]["enum"] == ["none", "inspect"]
    assert enabled["properties"]["inspect_paths"]["type"] == "array" and enabled["properties"]["include_untracked"]["type"] == "boolean"
    assert enabled["properties"]["timeout_seconds"]["maximum"] == 1800
    assert enabled["required"] == plain[0]["inputSchema"]["required"]
    assert "access" not in b.tools_schema("claude", None, True)[1]["inputSchema"]["properties"]


def test_inspect_validation(repo):
    good = inspect_request(repo)
    with pytest.raises(b.BridgeError, match="not enabled"):
        b.validate_request("review", good, "claude")
    with pytest.raises(b.BridgeError, match="not enabled"):
        b.validate_request("review", {**good, "access": "build"}, "claude")
    with pytest.raises(b.BridgeError, match="unsupported access"):
        b.validate_request("review", {**good, "access": "build"}, "claude", None, True)
    with pytest.raises(b.BridgeError, match="invalid request fields"):
        b.validate_request("task", {**task_request(repo), "access": "inspect"}, "claude", None, True)
    with pytest.raises(b.BridgeError, match="invalid request fields"):
        b.validate_request("task", {**task_request(repo), "access": "none"}, "claude", None, True)
    with pytest.raises(b.BridgeError, match="invalid request fields"):
        b.validate_request("review", {**request(), "access": "none", "inspect_paths": ["a"]}, "claude", None, True)
    for missing in ("repository", "expected_head", "inspect_paths"):
        with pytest.raises(b.BridgeError, match="invalid request fields"):
            b.validate_request("review", {k: v for k, v in good.items() if k != missing}, "claude", None, True)
    args = b.validate_request("review", {**good, "timeout_seconds": 1800}, "claude", None, True)
    assert args["access"] == "inspect" and "include_untracked" not in args
    assert b.validate_request("review", {**good, "include_untracked": True}, "claude", None, True)["include_untracked"] is True
    with pytest.raises(b.BridgeError, match="15..1800"):
        b.validate_request("review", {**good, "timeout_seconds": 1801}, "claude", None, True)
    with pytest.raises(b.BridgeError, match="15..600"):
        b.validate_request("review", {**request(), "timeout_seconds": 601}, "claude", None, True)
    with pytest.raises(b.BridgeError, match="boolean"):
        b.validate_request("review", {**good, "include_untracked": "yes"}, "claude", None, True)
    for paths in ([], ["a"] * 2, [f"f{i}" for i in range(41)], "math.py"):
        with pytest.raises(b.BridgeError, match="1..40"):
            b.validate_request("review", {**good, "inspect_paths": paths}, "claude", None, True)


@pytest.mark.parametrize("name", [".", "..", "../a", "/a", "a//b", "a/./b", ".git", "x/.git/config", ".env", ".env.local",
                                  "a/.ENV", "secrets/key", "config/credentials.json", "payment.py", "a b", "a\\b", "a*"])
def test_inspect_path_rejects(name):
    with pytest.raises(b.BridgeError):
        b.inspect_path(name)


@pytest.mark.parametrize("name", [".github/workflows/ci.yml", "src", "a/.config/x", "docs/env.md", "environment.py"])
def test_inspect_path_allows_hidden_components(name):
    assert b.inspect_path(name) == name


@pytest.fixture
def rich_repo(repo, tmp_path):
    (repo / "src").mkdir()
    (repo / "src/a.py").write_text("A = 1\n")
    (repo / "src/data.bin").write_bytes(b"\0\x01\xffbinary\n")
    (repo / ".github/workflows").mkdir(parents=True)
    (repo / ".github/workflows/ci.yml").write_text("on: push\n")
    (repo / ".env").write_text("TOKEN=x\n")
    (repo / "src/.env.local").write_text("TOKEN=y\n")
    (repo / "secrets").mkdir()
    (repo / "secrets/key.txt").write_text("k\n")
    (repo / "src/credentials.json").write_text("{}\n")
    (repo / "src/link.py").symlink_to("a.py")
    (repo / "sub").mkdir()
    (repo / "sub/file.txt").write_text("sub\n")
    (repo / "big.bin").write_bytes(b"x" * (b.INSPECT_FILE_MAX + 1))
    (repo / ".gitignore").write_text("*.log\n")
    git(repo, "add", "-f", ".")
    git(repo, "commit", "-qm", "rich")
    # Parent-directory symlink: the index still lists sub/file.txt, the working tree points elsewhere.
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "file.txt").write_text("outside\n")
    (repo / "sub/file.txt").unlink()
    (repo / "sub").rmdir()
    (repo / "sub").symlink_to(elsewhere)
    (repo / "untracked.txt").write_text("u\n")
    (repo / "ignored.log").write_text("i\n")
    (repo / "src/a.py").write_text("A = 2  # uncommitted\n")
    return repo


def test_build_copy_exclusions_and_binary_safety(rich_repo, tmp_path):
    dest = tmp_path / "copy"
    copy = b.build_copy(rich_repo, ["math.py", "src", ".github", ".env", "secrets", "sub", "big.bin", "untracked.txt", "ignored.log"], False, dest)
    manifest = copy["manifest"]
    assert set(manifest) == {"math.py", "src/a.py", "src/data.bin", ".github/workflows/ci.yml"}
    assert (dest / "src/data.bin").read_bytes() == b"\0\x01\xffbinary\n"
    assert (dest / "src/a.py").read_text() == "A = 2  # uncommitted\n"
    assert manifest["src/data.bin"] == b.digest(b"\0\x01\xffbinary\n")
    reasons = {o["path"]: o["reason"] for o in copy["omitted"]}
    assert reasons == {".env": "protected_or_unsupported_name", "src/.env.local": "protected_or_unsupported_name",
                       "secrets/key.txt": "protected_or_unsupported_name", "src/credentials.json": "protected_or_unsupported_name",
                       "src/link.py": "not_regular_file", "sub/file.txt": "not_regular_file", "big.bin": "too_large"}
    assert copy["omitted_count"] == 7 and copy["bytes"] == sum(len((dest / n).read_bytes()) for n in manifest)
    assert not (dest / ".git").exists() and not any(p.is_symlink() for p in dest.rglob("*"))
    assert all(oct(p.stat().st_mode & 0o777) in {"0o600", "0o700"} for p in dest.rglob("*"))
    untracked = b.build_copy(rich_repo, ["untracked.txt", "ignored.log", "math.py"], True, tmp_path / "copy2")
    assert set(untracked["manifest"]) == {"untracked.txt", "math.py"}


def test_build_copy_caps_and_empty(rich_repo, tmp_path, monkeypatch):
    with pytest.raises(b.BridgeError, match="no copyable files"):
        b.build_copy(rich_repo, ["missing-path"], False, tmp_path / "c0")
    with pytest.raises(b.BridgeError, match="no copyable files"):
        b.build_copy(rich_repo, ["secrets"], False, tmp_path / "c1")
    monkeypatch.setattr(b, "INSPECT_MAX_FILES", 2)
    with pytest.raises(b.BridgeError, match="exceeded"):
        b.build_copy(rich_repo, ["src", "math.py", ".github"], False, tmp_path / "c2")
    monkeypatch.setattr(b, "INSPECT_MAX_FILES", 20000)
    monkeypatch.setattr(b, "INSPECT_MAX_BYTES", 30)
    with pytest.raises(b.BridgeError, match="exceeded"):
        b.build_copy(rich_repo, ["src", "math.py"], False, tmp_path / "c3")


def test_tree_hash_is_stable_and_content_bound(rich_repo, tmp_path):
    first = b.build_copy(rich_repo, ["src", "math.py"], False, tmp_path / "c1")["manifest"]
    second = b.build_copy(rich_repo, ["math.py", "src"], False, tmp_path / "c2")["manifest"]
    assert b.tree_hash(first) == b.tree_hash(second) == b.tree_hash(dict(reversed(list(first.items()))))
    (rich_repo / "math.py").write_text("changed\n")
    assert b.tree_hash(b.build_copy(rich_repo, ["src", "math.py"], False, tmp_path / "c3")["manifest"]) != b.tree_hash(first)


@pytest.mark.parametrize("mutation", ["none", "add", "remove", "change", "symlink", "empty_dir", "fifo"])
def test_verify_workspace_detects_modification(rich_repo, tmp_path, mutation):
    ws = tmp_path / "ws"
    manifest = b.build_copy(rich_repo, ["src", "math.py"], False, ws)["manifest"]
    if mutation == "add":
        (ws / "new.txt").write_text("x")
    elif mutation == "remove":
        (ws / "math.py").unlink()
    elif mutation == "change":
        (ws / "src/a.py").write_text("tampered")
    elif mutation == "symlink":
        (ws / "math.py").unlink()
        (ws / "math.py").symlink_to(rich_repo / "math.py")
    elif mutation == "empty_dir":
        (ws / "extra").mkdir()
    elif mutation == "fifo":
        os.mkfifo(ws / "pipe")
    if mutation == "none":
        b.verify_workspace(ws, manifest)
    else:
        with pytest.raises(b.BridgeError, match="workspace_modified"):
            b.verify_workspace(ws, manifest)


def test_claude_stream_happy_path_and_denials(tmp_path):
    ws = tmp_path / "ws"
    ws.mkdir()
    out = claude_stream([("Read", {"file_path": "math.py"}), ("Grep", {"pattern": "def"}), ("Glob", {"pattern": "*.py", "path": str(ws)}),
                         ("StructuredOutput", {"x": 1}), ("Read", {"file_path": "/etc/passwd"}), ("Glob", {"pattern": "/etc/*"})], denied=[4, 5])
    parsed, metadata = b.parse_native("claude", out, "claude-sonnet-5", "inspect", ws)
    assert parsed == answer() and metadata["model_identity_status"] == "attested"
    activity = metadata["activity"]
    assert activity["tool_call_count"] == 3 and [c["tool"] for c in activity["tool_calls"]] == ["Read", "Grep", "Glob"]
    assert activity["denials"] == [{"tool": "Read", "target": "/etc/passwd"}, {"tool": "Glob", "target": str(ws.resolve())}]


@pytest.mark.parametrize("case", ["unknown_tool", "outside_read", "dotdot_read", "outside_grep", "absolute_glob", "zero_results",
                                  "two_results", "extra_tool", "mcp_server", "no_init", "not_success"])
def test_claude_stream_failures(tmp_path, case):
    ws = tmp_path / "ws"
    ws.mkdir()
    kwargs = {"unknown_tool": dict(uses=[("Bash", {"command": "ls"})]),
              "outside_read": dict(uses=[("Read", {"file_path": str(tmp_path / "secret.txt")})]),
              "dotdot_read": dict(uses=[("Read", {"file_path": "../secret.txt"})]),
              "outside_grep": dict(uses=[("Grep", {"pattern": "x", "path": "/"})]),
              "absolute_glob": dict(uses=[("Glob", {"pattern": "/etc/*"})]),
              "zero_results": dict(results=0), "two_results": dict(results=2),
              "extra_tool": dict(tools=("Read", "Grep", "Glob", "Bash")), "mcp_server": dict(mcp=[{"name": "x"}]),
              "no_init": dict(init=False), "not_success": dict()}[case]
    out = claude_stream(**kwargs)
    if case == "not_success":
        out = out.replace('"subtype": "success"', '"subtype": "error_max_turns"')
    with pytest.raises(b.BridgeError, match="confinement_violation" if case in {"unknown_tool", "outside_read", "dotdot_read",
                                                                                 "outside_grep", "absolute_glob"} else None):
        b.parse_native("claude", out, "claude-sonnet-5", "inspect", ws)


def test_codex_command_execution_only_for_inspect(tmp_path):
    item = {"type": "command_execution", "command": "bash -lc 'cat math.py'" + " " * 400, "aggregated_output": "x",
            "exit_code": 0, "status": "completed"}
    out = codex_events(item)
    with pytest.raises(b.BridgeError, match="command_execution"):
        b.parse_native("codex", out, "gpt-6-astra")
    parsed, metadata = b.parse_native("codex", out, "gpt-6-astra", "inspect", tmp_path)
    assert parsed == answer() and metadata["activity"]["command_count"] == 1
    assert len(metadata["activity"]["commands"][0]["command"]) == 300 and metadata["activity"]["commands"][0]["exit_code"] == 0
    assert "activity" not in b.parse_native("codex", codex_events(), "gpt-6-astra")[1]
    for kind in ("mcp_tool_call", "web_search", "file_change", "collab_tool_call"):
        with pytest.raises(b.BridgeError, match=kind):
            b.parse_native("codex", codex_events({"type": kind}), "gpt-6-astra", "inspect", tmp_path)


def test_inspect_rejected_without_roots_or_outside_roots(repo, tmp_path):
    bridge = open_bridge(tmp_path, roots=())
    try:
        with pytest.raises(b.BridgeError, match="not enabled"):
            bridge.submit("review", inspect_request(repo))
    finally:
        bridge.close()
    other = tmp_path.resolve() / "other-root"
    other.mkdir()
    bridge = b.Bridge(tmp_path.resolve() / "state2", "claude", {"codex": "codex"}, inspect_roots=(other,))
    try:
        with pytest.raises(b.BridgeError, match="outside every authorized inspect root"):
            bridge.submit("review", inspect_request(repo))
        with pytest.raises(b.BridgeError, match="HEAD"):
            b.Bridge.submit(bridge, "review", {**inspect_request(repo), "repository": str(other)})
        assert bridge.db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 0
        assert not list((tmp_path.resolve() / "state2").glob("staging-*"))
    finally:
        bridge.close()


@pytest.mark.parametrize("root", ["relative/dir", "/nonexistent-dir-for-test", "link"])
def test_inspect_root_must_be_canonical_directory(tmp_path, root):
    (tmp_path / "real").mkdir()
    (tmp_path / "link").symlink_to(tmp_path / "real")
    path = tmp_path.resolve() / "link" if root == "link" else Path(root)
    with pytest.raises(b.BridgeError, match="inspect root"):
        b.Bridge(tmp_path.resolve() / "state", "claude", inspect_roots=(path,))
    assert not (tmp_path / "state").exists()


def test_inspect_job_runs_confined_copy(monkeypatch, tmp_path, rich_repo):
    calls = []
    monkeypatch.setattr(b, "check_attestation", lambda *a: calls.append(("attest", a[1])))
    monkeypatch.setattr(b, "authenticated", lambda *a: True)
    def run(command, prompt, cwd, timeout, cancel, env=None, limit=None):
        calls.append((command, prompt, cwd, timeout))
        assert (Path(cwd) / "math.py").exists() and not (Path(cwd) / ".env").exists()
        return 0, codex_events({"type": "command_execution", "command": "cat math.py", "aggregated_output": "", "exit_code": 0,
                                "status": "completed"}), ""
    monkeypatch.setattr(b, "run_process", run)
    bridge = open_bridge(tmp_path)
    try:
        supplied = {**inspect_request(rich_repo), "inspect_paths": ["math.py", "src"], "timeout_seconds": 1200}
        first = bridge.submit("review", supplied)
        assert first["access"] == "inspect" and first["status"] == "running"
        result = wait(bridge, first)
        assert result["status"] == "completed", result
        source = result["source"]
        assert source["file_count"] == 3 and source["omitted_count"] == 3 and source["expected_head"] == head(rich_repo)
        manifest = json.loads((tmp_path.resolve() / "state" / result["job_id"] / "manifest.json").read_text())
        assert source["tree_hash"] == b.tree_hash(manifest) and set(manifest) == {"math.py", "src/a.py", "src/data.bin"}
        assert result["activity"]["commands"][0]["command"] == "cat math.py"
        attest, (command, prompt, cwd, timeout) = calls
        assert attest == ("attest", "codex") and timeout == 1200
        workspace = tmp_path.resolve() / "state" / result["job_id"] / "workspace"
        assert Path(cwd) == workspace and command[command.index("--cd") + 1] == str(workspace)
        assert prompt.startswith(b.SYSTEM_INSPECT.encode())
        packet = json.loads(prompt.decode()[len(b.SYSTEM_INSPECT) + 1:])
        assert packet == {"kind": "review", "prompt": supplied["prompt"], "evidence": "", "access": "inspect",
                          "inspect_paths": ["math.py", "src"], "file_count": 3, "omitted_count": 3}
        assert result["input_hash"] == b.digest(b.canonical(packet).encode())
        assert not list((tmp_path.resolve() / "state").glob("staging-*"))
        assert bridge.job_status(result["job_id"]) == result
    finally:
        bridge.close()


def test_inspect_job_fails_when_worker_modifies_workspace(monkeypatch, tmp_path, repo):
    monkeypatch.setattr(b, "check_attestation", lambda *a: None)
    monkeypatch.setattr(b, "authenticated", lambda *a: True)
    def run(command, prompt, cwd, timeout, cancel, env=None, limit=None):
        (Path(cwd) / "math.py").write_text("tampered")
        return 0, codex_events(), ""
    monkeypatch.setattr(b, "run_process", run)
    bridge = open_bridge(tmp_path)
    try:
        result = wait(bridge, bridge.submit("review", inspect_request(repo)))
        assert result["status"] == "failed" and result["reason"] == "workspace_modified"
    finally:
        bridge.close()


def write_fake_cli(path, version="1.0.0 (fake)"):
    path.write_text(f"#!{sys.executable}\nimport sys\nif sys.argv[1:] == ['--version']:\n    print({version!r})\n")
    path.chmod(0o755)
    return path


def test_attestation_gate(monkeypatch, tmp_path, repo):
    fake = write_fake_cli(tmp_path / "fake-codex")
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "user-codex"))
    state = tmp_path.resolve() / "state"
    auth = []
    monkeypatch.setattr(b, "authenticated", lambda *a: auth.append(a) or False)
    bridge = open_bridge(tmp_path, binaries={"codex": str(fake)})
    try:
        result = wait(bridge, bridge.submit("review", inspect_request(repo)))
        assert result["status"] == "failed" and result["reason"] == "confinement_unverified"
        assert result["actually_ran"] is False and not auth
        env = b.worker_env(b.codex_worker_home(state))
        identity = b.confinement_identity("codex", str(fake), tmp_path, threading.Event(), env)
        assert identity["cli_version"] == "1.0.0 (fake)" and identity["executable"] == str(fake)
        assert identity["policy_hash"] == b.policy_hash("codex") and identity["probe_revision"] == b.PROBE_REVISION
        path = b.write_attestation(state, identity, {"live": {"no_leak": "pass"}})
        assert oct(path.stat().st_mode & 0o777) == "0o600" and oct(path.parent.stat().st_mode & 0o777) == "0o700"
        b.check_attestation(state, "codex", str(fake), tmp_path, threading.Event(), env)
        result = wait(bridge, bridge.submit("review", inspect_request(repo)))
        assert result["reason"] == "subscription_auth_unavailable" and len(auth) == 1  # gate passed, auth reached
        for key in identity:
            path.unlink()
            b.write_private(path, json.dumps({**identity, key: "stale", "passed": True}))
            with pytest.raises(b.BridgeError, match="confinement_unverified"):
                b.check_attestation(state, "codex", str(fake), tmp_path, threading.Event(), env)
        record = json.loads(path.read_text())
        path.unlink()
        b.write_private(path, json.dumps({**record, **identity, "passed": False}))
        with pytest.raises(b.BridgeError, match="confinement_unverified"):
            b.check_attestation(state, "codex", str(fake), tmp_path, threading.Event(), env)
        path.unlink()
        real = tmp_path / "elsewhere.json"
        real.write_text(json.dumps({**identity, "passed": True}))
        path.symlink_to(real)
        with pytest.raises(b.BridgeError, match="confinement_unverified"):
            b.check_attestation(state, "codex", str(fake), tmp_path, threading.Event(), env)
        path.unlink()
        b.write_attestation(state, identity, {})
        write_fake_cli(fake, "1.0.1 (fake)")
        with pytest.raises(b.BridgeError, match="confinement_unverified"):
            b.check_attestation(state, "codex", str(fake), tmp_path, threading.Event(), env)
    finally:
        bridge.close()


def test_job_status_wait_returns_early_or_at_deadline(monkeypatch, tmp_path):
    def auth(host, binary, directory, cancel, env=None):
        if cancel.wait(0.4):
            raise b.BridgeError("cancelled")
        return False
    monkeypatch.setattr(b, "authenticated", auth)
    bridge = open_bridge(tmp_path)
    try:
        job = bridge.submit("review", request())
        start = time.monotonic()
        assert bridge.job_status(job["job_id"], 0)["status"] == "running"
        assert bridge.job_status(job["job_id"], 10)["status"] == "failed"
        assert time.monotonic() - start < 3
        for bad in (31, -1, True, 1.5, "5"):
            with pytest.raises(b.BridgeError, match="wait_seconds"):
                bridge.job_status(job["job_id"], bad)
    finally:
        bridge.close()
    monkeypatch.setattr(b, "authenticated", lambda host, binary, directory, cancel, env=None: cancel.wait(10) and False)
    bridge = open_bridge(tmp_path)
    try:
        job = bridge.submit("review", request())
        start = time.monotonic()
        assert bridge.job_status(job["job_id"], 1)["status"] == "running"
        assert 0.9 < time.monotonic() - start < 2.5
    finally:
        bridge.close()


def test_job_status_list_is_origin_scoped(monkeypatch, tmp_path):
    monkeypatch.setattr(b, "authenticated", lambda *a: False)
    mine, theirs = open_bridge(tmp_path), open_bridge(tmp_path, origin="codex")
    try:
        assert mine.job_status() == {"jobs": []}
        ids = [wait(mine, mine.submit("review", request()))["job_id"] for _ in range(3)]
        other = wait(theirs, theirs.submit("review", {**request(), "target": "claude", "model": "claude-sonnet-5"}))
        listed = mine.job_status()["jobs"]
        assert [j["job_id"] for j in listed] == ids[::-1]
        assert listed[0] == {"job_id": ids[2], "kind": "review", "target": "codex", "status": "failed", "requested_model": "gpt-5.6-terra"}
        assert [j["job_id"] for j in theirs.job_status()["jobs"]] == [other["job_id"]]
        with pytest.raises(b.BridgeError, match="not found"):
            theirs.job_status(ids[0])
        with pytest.raises(b.BridgeError, match="requires job_id"):
            mine.job_status(None, 3)
        for _ in range(22):
            mine.db.execute("INSERT INTO jobs VALUES (?,?,?,?,?)", (str(uuid.uuid4()), "claude", "x", "x", json.dumps({"status": "failed"})))
        assert len(mine.job_status()["jobs"]) == 20
    finally:
        theirs.close()
        mine.close()


def test_identical_retry_after_head_moved_returns_original_job(monkeypatch, tmp_path, repo):
    monkeypatch.setattr(b, "authenticated", lambda *a: False)
    bridge = open_bridge(tmp_path)
    try:
        for kind, make in (("review", inspect_request), ("task", task_request)):
            supplied = make(repo)
            first = wait(bridge, bridge.submit(kind, supplied))
            (repo / "math.py").write_text(f"# moved for {kind}\n")
            git(repo, "commit", "-qam", f"move {kind}")
            assert bridge.submit(kind, supplied) == first
            with pytest.raises(b.BridgeError, match="different input"):
                bridge.submit(kind, {**supplied, "prompt": "different"})
        assert bridge.db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 2
    finally:
        bridge.close()


def test_concurrent_duplicate_submit_leaves_no_staging(monkeypatch, tmp_path, repo):
    monkeypatch.setattr(b, "authenticated", lambda *a: False)
    barrier, real = threading.Barrier(2, timeout=5), b.build_copy
    def slow_copy(*args):
        value = real(*args)
        barrier.wait()
        return value
    monkeypatch.setattr(b, "build_copy", slow_copy)
    bridge = open_bridge(tmp_path)
    try:
        supplied, results = inspect_request(repo), []
        threads = [threading.Thread(target=lambda: results.append(bridge.submit("review", supplied))) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert len(results) == 2 and results[0]["job_id"] == results[1]["job_id"]
        wait(bridge, results[0])
        assert bridge.db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 1
        state = tmp_path.resolve() / "state"
        assert not list(state.glob("staging-*"))
        assert (state / supplied["request_id"] / "workspace" / "math.py").exists()
    finally:
        bridge.close()


def test_failed_snapshot_removes_staging(monkeypatch, tmp_path, repo):
    bridge = open_bridge(tmp_path)
    try:
        with pytest.raises(b.BridgeError, match="no copyable"):
            bridge.submit("review", {**inspect_request(repo), "inspect_paths": ["nothing-here"]})
        assert not list((tmp_path.resolve() / "state").glob("staging-*"))
        assert bridge.db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 0
    finally:
        bridge.close()


def test_prune_keeps_rows_running_jobs_and_special_dirs(tmp_path):
    bridge = open_bridge(tmp_path)
    state, old = tmp_path.resolve() / "state", time.time() - 3 * 86400
    jobs = {name: str(uuid.uuid4()) for name in ("old_done", "new_done", "old_running", "old_cancelled")}
    status = {"old_done": "completed", "new_done": "failed", "old_running": "running", "old_cancelled": "cancelled"}
    try:
        for name, job_id in jobs.items():
            bridge.db.execute("INSERT INTO jobs VALUES (?,?,?,?,?)", (job_id, "claude", bridge.owner, "x",
                                                                      b.canonical({"job_id": job_id, "status": status[name]})))
            (state / job_id / "workspace").mkdir(parents=True)
            (state / job_id / "input.json").write_text("{}")
            if name.startswith("old"):
                os.utime(state / job_id, (old, old))
        for special in ("codex-home", "confinement", "staging-old", "staging-new"):
            (state / special).mkdir()
        os.utime(state / "staging-old", (old, old))
        os.utime(state / "codex-home", (old, old))
        summary = b.prune(state, 1)
        assert sorted(summary["pruned_jobs"]) == sorted([jobs["old_done"], jobs["old_cancelled"]])
        assert summary["removed_staging"] == 1 and summary["skipped_running"] == 1
        assert not (state / jobs["old_done"]).exists() and (state / jobs["new_done"]).exists()
        assert (state / jobs["old_running"] / "input.json").exists()
        for kept in ("codex-home", "confinement", "staging-new", "jobs.sqlite3", bridge.owner + ".lock"):
            assert (state / kept).exists()
        assert bridge.db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 4
        assert bridge.status(jobs["old_done"])["artifacts_pruned"] is True
        assert "artifacts_pruned" not in bridge.status(jobs["new_done"])
        with pytest.raises(b.BridgeError):
            b.prune(state, 0)
    finally:
        bridge.close()
    run = subprocess.run([sys.executable, str(SCRIPT), "--prune", "--older-than-days", "1", "--state-dir", str(state)],
                         capture_output=True, text=True, timeout=10)
    assert run.returncode == 0, run.stderr
    assert json.loads(run.stdout)["pruned_jobs"] == []
    assert subprocess.run([sys.executable, str(SCRIPT), "--prune", "--state-dir", str(state)], capture_output=True).returncode == 2
    assert subprocess.run([sys.executable, str(SCRIPT), "--state-dir", str(state)], capture_output=True).returncode == 2


def test_stdio_inspect_root_and_job_status_list(tmp_path):
    root = tmp_path.resolve()
    messages = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "job_status", "arguments": {}}},
                {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "job_status", "arguments": {"job_id": "x", "extra": 1}}},
                {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "cancel_job", "arguments": {}}}]
    run = subprocess.run([sys.executable, str(SCRIPT), "--origin", "codex", "--state-dir", str(root / "state"), "--inspect-root", str(root)],
                         input="\n".join(map(json.dumps, messages)) + "\n", text=True, capture_output=True, timeout=10)
    assert run.returncode == 0, run.stderr
    rows = [json.loads(line) for line in run.stdout.splitlines()]
    assert rows[0]["result"]["serverInfo"]["version"] == "1.2.0"
    tools = rows[1]["result"]["tools"]
    assert [t["name"] for t in tools] == ["request_review", "request_task", "job_status", "cancel_job"]
    assert tools[0]["inputSchema"]["properties"]["access"]["enum"] == ["none", "inspect"]
    assert json.loads(rows[2]["result"]["content"][0]["text"]) == {"jobs": []}
    assert rows[3]["result"]["isError"] is True and rows[4]["result"]["isError"] is True


def test_run_process_output_limit_is_per_call(tmp_path):
    command = [sys.executable, "-c", "import sys; sys.stdout.write('x' * 4096)"]
    with pytest.raises(b.BridgeError, match="native output exceeded limit"):
        b.run_process(command, b"", tmp_path, 10, threading.Event(), limit=1024)
    assert b.run_process(command, b"", tmp_path, 10, threading.Event(), limit=8192)[1] == "x" * 4096
    assert b.INSPECT_MAX_OUTPUT > b.MAX_OUTPUT
