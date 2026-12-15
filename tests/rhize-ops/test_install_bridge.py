import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "rhize-ops/scripts/install_bridge.py"
BRIDGE = ROOT / "rhize-ops/scripts/agent_bridge.py"
spec = importlib.util.spec_from_file_location("install_bridge", SCRIPT)
ib = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ib)

FAKE_CLAUDE = """\
import json, os, sys
from pathlib import Path
a = sys.argv[1:]
p = Path(os.environ["HOME"]) / ".claude.json"
if a == ["--version"]:
    print("9.0.0 (Claude Code)")
elif a[:2] == ["auth", "status"]:
    print(json.dumps({"loggedIn": True, "authMethod": "claude.ai"}))
elif a[:2] == ["mcp", "remove"]:
    d = json.loads(p.read_text()); d["mcpServers"].pop(a[2]); p.write_text(json.dumps(d))
elif a[:2] == ["mcp", "add-json"]:
    if os.environ.get("FAKE_FAIL") and os.environ["FAKE_FAIL"] in a[-1]:
        sys.exit("add-json refused")
    d = json.loads(p.read_text()); d["mcpServers"][a[2]] = json.loads(a[-1]); p.write_text(json.dumps(d))
"""
FAKE_CODEX = """\
import sys
print("Logged in using ChatGPT" if sys.argv[1:] == ["login", "status"] else "codex-cli 9.0.0")
"""


@pytest.fixture
def env(tmp_path):
    home = tmp_path.resolve() / "home"
    old = home / ".rhize/agent-bridge-releases/1.0.0/agent_bridge.py"
    old.parent.mkdir(parents=True)
    old.write_bytes(BRIDGE.read_bytes())
    (old.parent / "installation.json").write_text(json.dumps(
        {"script_sha256": hashlib.sha256(old.read_bytes()).hexdigest(), "previous_release": None}))
    (home / ".claude.json").write_text(json.dumps({
        "mcpServers": {"rhize-bridge": {"type": "stdio", "command": sys.executable, "env": {},
                                        "args": [str(old), "--origin", "claude", "--claude-bin", "/c"]},
                       "other": {"command": "x"}},
        "projects": {"/p": {"mcpServers": {"local": {"command": "y"}}}}, "oauth": "keep"}))
    (home / ".codex").mkdir()
    (home / ".codex/config.toml").write_text(
        'model = "m"\n\n[mcp_servers.rhize-bridge]\n'
        f'command = "{sys.executable}"\nargs = ["{old}", "--origin", "codex", "--claude-bin", "/l"]\n\n'
        '[mcp_servers.rhize-bridge.tools.job_status]\napproval_mode = "approve"\n\n'
        '[mcp_servers.other]\ncommand = "z"\n')
    bins = tmp_path.resolve() / "bin"
    bins.mkdir()
    for name, body in (("claude", FAKE_CLAUDE), ("codex", FAKE_CODEX)):
        (bins / name).write_text(f"#!{sys.executable}\n{body}")
        (bins / name).chmod(0o755)
    repo = tmp_path.resolve() / "repo"
    (repo / "rhize-ops/scripts").mkdir(parents=True)
    (repo / "rhize-ops/.claude-plugin").mkdir()
    (repo / "rhize-ops/.claude-plugin/plugin.json").write_text('{"version": "2.0.0"}')
    (repo / "rhize-ops/scripts/agent_bridge.py").write_bytes(BRIDGE.read_bytes() + b"# 2.0.0\n")
    git = ["git", "-C", str(repo), "-c", "core.excludesFile=/dev/null", "-c", "user.name=T",
           "-c", "user.email=t@example.invalid"]
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-qm", "release"], check=True)
    subprocess.run([*git, "tag", "v9.9.9"], check=True)
    return {"home": home, "repo": repo, "old": str(old),
            "new": str(home / ".rhize/agent-bridge-releases/2.0.0/agent_bridge.py"),
            "env": {**os.environ, "HOME": str(home), "PATH": f"{bins}:{os.environ['PATH']}"}}


def run(env, *args, **extra):
    return subprocess.run([sys.executable, str(SCRIPT), *args, "--repo", str(env["repo"]), "--ref", "HEAD"],
                          env={**env["env"], **extra}, capture_output=True, text=True, timeout=120)


def state(env):
    claude = json.loads((env["home"] / ".claude.json").read_text())
    return claude, (env["home"] / ".codex/config.toml").read_text()


def test_swap_codex_text_guards():
    text = '[mcp_servers.rhize-bridge]\nargs = ["/a/agent_bridge.py", "--origin", "codex"]\n'
    assert '"/b/agent_bridge.py"' in ib.swap_codex_text(text, "/a/agent_bridge.py", "/b/agent_bridge.py")
    with pytest.raises(ib.InstallError, match="found 0"):
        ib.swap_codex_text(text, "/missing.py", "/b.py")
    with pytest.raises(ib.InstallError, match="found 2"):
        ib.swap_codex_text(text + 'note = "/a/agent_bridge.py"\n', "/a/agent_bridge.py", "/b.py")
    with pytest.raises(ib.InstallError, match="outside"):
        ib.swap_codex_text('note = "/a.py"\n' + text.replace("/a/agent_bridge.py", "/x.py"), "/a.py", "/b.py")


def test_check_claude_entries_flags_unrelated_change():
    before = {"mcpServers": {"rhize-bridge": {"args": ["/a"]}}, "projects": {"/p": {"mcpServers": {"k": 1}}}}
    after = {"mcpServers": {"rhize-bridge": {"args": ["/b"]}}, "projects": {"/p": {"mcpServers": {"k": 2}}}}
    with pytest.raises(ib.InstallError, match="'/p', 'k'"):
        ib.check_claude_entries(before, after, {"args": ["/b"]})


def test_dry_run_writes_nothing(env):
    before = state(env)
    r = run(env, "2.0.0", "--dry-run")
    assert r.returncode == 0, r.stderr
    assert "dry run" in r.stdout and state(env) == before
    assert not Path(env["new"]).parent.exists()


def test_install_rollback_and_reactivate(env):
    claude0, codex0 = state(env)
    r = run(env, "2.0.0")
    assert r.returncode == 0, r.stderr
    claude, codex = state(env)
    assert claude["mcpServers"]["rhize-bridge"]["args"] == [env["new"], *claude0["mcpServers"]["rhize-bridge"]["args"][1:]]
    assert {k: v for k, v in claude.items() if k != "mcpServers"} == {k: v for k, v in claude0.items() if k != "mcpServers"}
    assert claude["mcpServers"]["other"] == claude0["mcpServers"]["other"]
    assert codex == codex0.replace(env["old"], env["new"])
    manifest = json.loads((Path(env["new"]).parent / "installation.json").read_text())
    assert manifest["previous_release"] == "1.0.0" and manifest["release_tags"] == ["v9.9.9"]
    assert manifest["script_sha256"] == hashlib.sha256(Path(env["new"]).read_bytes()).hexdigest()
    assert manifest["validation"]["stdio_probe"]["codex"] == {"handshake": "initialize 2025-06-18; 4 tools"}
    assert oct(Path(env["new"]).stat().st_mode & 0o777) == "0o600"

    r = run(env, "--rollback")
    assert r.returncode == 0, r.stderr
    assert state(env) == (claude0, codex0)

    r = run(env, "2.0.0")
    assert r.returncode == 0 and "installed copy verified" in r.stdout, r.stderr
    assert state(env)[1] == codex
    assert "nothing to change" in run(env, "2.0.0").stdout


def test_failed_claude_registration_restores_both_hosts(env):
    before = state(env)
    r = run(env, "2.0.0", FAKE_FAIL="2.0.0")
    assert r.returncode == 1 and "add-json" in r.stderr
    assert state(env) == before


def test_refuses_wrong_version_and_disagreeing_hosts(env):
    r = run(env, "3.0.0")
    assert r.returncode == 1 and "is rhize-ops 2.0.0, not 3.0.0" in r.stderr
    toml = env["home"] / ".codex/config.toml"
    toml.write_text(toml.read_text().replace(env["old"], "/elsewhere/agent_bridge.py"))
    r = run(env, "2.0.0", "--dry-run")
    assert r.returncode == 1 and "hosts disagree" in r.stderr


def add_muse(env, script=None):
    path = env["home"] / ".config/muse/settings.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"schema_version": 1, "theme": "keep", "mcpServers": {
        "rhize-bridge": {"command": sys.executable, "args": [script or env["old"], "--origin", "muse", "--codex-bin", "/m"]},
        "other": {"command": "q"}}}, indent=2) + "\n")
    env["env"]["XDG_CONFIG_HOME"] = str(env["home"] / ".config")
    return path


def test_install_and_rollback_move_the_muse_entry_too(env):
    path = add_muse(env)
    muse0 = json.loads(path.read_text())
    r = run(env, "2.0.0")
    assert r.returncode == 0, r.stderr
    muse = json.loads(path.read_text())
    expected = json.loads(json.dumps(muse0))
    expected["mcpServers"]["rhize-bridge"]["args"][0] = env["new"]
    assert muse == expected
    manifest = json.loads((Path(env["new"]).parent / "installation.json").read_text())
    assert manifest["registrations"]["muse"]["args"][0] == env["new"]
    assert manifest["validation"]["stdio_probe"]["muse"] == {"handshake": "initialize 2025-06-18; 4 tools"}
    assert run(env, "--rollback").returncode == 0
    assert json.loads(path.read_text()) == muse0


def test_muse_on_a_different_release_is_moved_and_failure_restores_it(env):
    path = add_muse(env, script="/older/agent_bridge.py")
    before = (*state(env), path.read_text())
    r = run(env, "2.0.0", FAKE_FAIL="2.0.0")
    assert r.returncode == 1 and (*state(env), path.read_text()) == before
    assert "muse: /older/agent_bridge.py ->" in run(env, "2.0.0", "--dry-run").stdout


def test_supports_muse_detects_pre_muse_scripts(tmp_path):
    old = tmp_path / "old.py"
    old.write_text("import argparse; p = argparse.ArgumentParser(); p.add_argument('--origin', choices=['claude', 'codex']); p.parse_args()\n")
    assert not ib.supports_muse({"command": sys.executable}, old)
    assert ib.supports_muse({"command": sys.executable}, BRIDGE)


# ---- --mirror-desktop: Claude Desktop's existing entry follows the Claude Code entry ----------------

def add_desktop(env, entry=True):
    path = env["home"] / "Library/Application Support/Claude/claude_desktop_config.json"
    path.parent.mkdir(parents=True)
    servers = {"other": {"command": "q", "args": ["--x"]}}
    if entry:
        servers["rhize-bridge"] = {"command": "/usr/bin/python3", "args": ["/older/agent_bridge.py", "--origin", "claude"],
                                   "env": {"KEEP": "1"}}
    path.write_text(json.dumps({"globalShortcut": "keep", "mcpServers": servers}, indent=2) + "\n")
    path.chmod(0o644)
    return path


@pytest.fixture
def mirror(env, monkeypatch):
    """In-process --mirror-desktop with HOME redirected and no real process checks, handshakes or app launches."""
    monkeypatch.setenv("HOME", str(env["home"]))
    calls = {"running": [], "probe": [], "open": 0, "sleep": 0, "clock": 0.0, "log": []}

    def running():
        calls["log"].append("running")
        return calls["running"].pop(0) if calls["running"] else False

    def sleep(seconds):  # a fake clock: sleeping advances time.monotonic, so waits are instant
        calls["sleep"] += 1
        calls["clock"] += seconds

    monkeypatch.setattr(ib, "desktop_running", running)
    monkeypatch.setattr(ib, "probe", lambda entry, origin, evidence, model: calls["log"].append("probe") or calls["probe"].append((entry, origin, evidence, model)) or {"handshake": "ok"})
    monkeypatch.setattr(ib, "reopen_desktop", lambda: calls.__setitem__("open", calls["open"] + 1))
    monkeypatch.setattr(ib.time, "sleep", sleep)
    monkeypatch.setattr(ib.time, "monotonic", lambda: calls["clock"])
    return calls


def claude_entry(env):
    return state(env)[0]["mcpServers"]["rhize-bridge"]


def test_mirror_desktop_without_entry_is_a_no_op(env, mirror, capsys):
    assert ib.main(["--mirror-desktop"]) == 0 and "nothing to mirror" in capsys.readouterr().out
    path = add_desktop(env, entry=False)
    before = path.read_bytes()
    assert ib.main(["--mirror-desktop"]) == 0 and "nothing to mirror" in capsys.readouterr().out
    assert path.read_bytes() == before and not mirror["probe"]


def test_mirror_desktop_writes_only_command_and_args(env, mirror, capsys):
    path = add_desktop(env)
    before = json.loads(path.read_text())
    assert ib.main(["--mirror-desktop"]) == 0
    out = capsys.readouterr().out
    assert "/older/agent_bridge.py -> " + env["old"] in out and "--claude-bin" in out and "/c" not in out.split("flags:")[1].split("\n")[0]
    after = json.loads(path.read_text())
    expected = json.loads(json.dumps(before))
    expected["mcpServers"]["rhize-bridge"].update(command=claude_entry(env)["command"], args=claude_entry(env)["args"])
    assert after == expected and after["mcpServers"]["rhize-bridge"]["env"] == {"KEEP": "1"}
    assert oct(path.stat().st_mode & 0o777) == "0o644" and path.read_text().endswith("}\n")
    entry, origin, evidence, model = mirror["probe"][0]
    assert entry == expected["mcpServers"]["rhize-bridge"] and origin == "claude" and model is None
    assert evidence.parent == Path(env["old"]).parent / "evidence"
    backups = list(Path(env["old"]).parent.glob("config-before-desktop-*/claude_desktop_config.json"))
    assert len(backups) == 1 and json.loads(backups[0].read_text()) == before
    assert oct(backups[0].stat().st_mode & 0o777) == "0o600" and "reads this file at launch" in out
    assert mirror["open"] == 0
    assert ib.main(["--mirror-desktop"]) == 0 and "already mirrors" in capsys.readouterr().out


def test_mirror_desktop_handshake_is_real(env, monkeypatch, capsys):
    monkeypatch.setenv("HOME", str(env["home"]))
    monkeypatch.setattr(ib, "desktop_running", lambda: False)
    path = add_desktop(env)
    assert ib.main(["--mirror-desktop"]) == 0, capsys.readouterr().err
    assert "initialize 2025-06-18; 4 tools" in capsys.readouterr().out
    assert json.loads(path.read_text())["mcpServers"]["rhize-bridge"]["args"] == claude_entry(env)["args"]


def test_mirror_desktop_refuses_while_running(env, mirror, capsys):
    path = add_desktop(env)
    before = path.read_bytes()
    mirror["running"] = [True] * 10
    assert ib.main(["--mirror-desktop"]) == 1
    assert "Claude Desktop is running" in capsys.readouterr().err and path.read_bytes() == before
    assert not mirror["probe"]
    mirror["running"] = [True] * 10  # the first check, then polls at 0, 0.5, ... 4.0 s
    assert ib.main(["--mirror-desktop", "--wait-for-quit", "4"]) == 1 and path.read_bytes() == before
    assert "Claude Desktop is running" in capsys.readouterr().err and mirror["clock"] == 4.0
    assert len(mirror["probe"]) == 1  # wait mode handshakes before it waits
    assert not list(Path(env["old"]).parent.glob("config-before-desktop-*"))


def test_mirror_desktop_waits_for_quit_and_reopens(env, mirror, capsys):
    path = add_desktop(env)
    mirror["running"] = [True, True, False]
    assert ib.main(["--mirror-desktop", "--wait-for-quit", "10", "--reopen"]) == 0, capsys.readouterr().err
    assert json.loads(path.read_text())["mcpServers"]["rhize-bridge"]["args"] == claude_entry(env)["args"]
    assert mirror["open"] == 1 and mirror["sleep"] == 1  # one 0.5 s poll; the write follows the quit at once
    assert mirror["log"][:2] == ["running", "probe"]  # (a) the handshake runs before the first wait


def desktop_args(path):
    return json.loads(path.read_text())["mcpServers"]["rhize-bridge"]["args"]


def backups(env):
    return sorted(Path(env["old"]).parent.glob("config-before-desktop-*/claude_desktop_config.json"))


def test_mirror_desktop_keeps_waiting_when_desktop_comes_back_before_the_write(env, mirror, capsys):
    path = add_desktop(env)
    before = path.read_bytes()
    # start, poll (running), poll (quit), pre-write re-check (back again), polls, quit, pre-write, post-write
    mirror["running"] = [True, True, False, True, True, True, False, False, False]
    assert ib.main(["--mirror-desktop", "--wait-for-quit", "30", "--reopen"]) == 0, capsys.readouterr().err
    out = capsys.readouterr().out
    assert out.count("came back before the write; waiting for its next quit") == 1
    assert desktop_args(path) == claude_entry(env)["args"] and mirror["open"] == 1
    # the abandoned attempt had already backed up the (unchanged) file, as every attempt does before writing
    assert len(backups(env)) == 2 and all(b.read_bytes() == before for b in backups(env))
    assert len(mirror["probe"]) == 1 and not mirror["running"]


def test_mirror_desktop_deadline_with_desktop_never_staying_quit(env, mirror, capsys):
    path = add_desktop(env)
    before = path.read_bytes()
    # every quit is followed by Desktop back before the write; after 3 s it stays running
    mirror["running"] = [True, False, True, True, False, True] + [True] * 10
    assert ib.main(["--mirror-desktop", "--wait-for-quit", "3", "--reopen"]) == 1
    captured = capsys.readouterr()
    assert captured.out.count("came back before the write") == 2 and "Claude Desktop is running" in captured.err
    assert path.read_bytes() == before and mirror["open"] == 0 and mirror["clock"] == 3.0


def test_mirror_desktop_rewrites_after_desktop_reverts_the_entry(env, mirror, monkeypatch, capsys):
    path = add_desktop(env)
    before = json.loads(path.read_text())
    # start, poll (quit), pre-write, post-write (running again by itself), polls, quit (reverted), pre-write
    mirror["running"] = [True, False, False, True, True, True]
    real_running = ib.desktop_running

    def running():  # Desktop rewrites the file from memory just before its second quit
        if mirror["log"].count("running") == 6:
            path.write_text(json.dumps(before, indent=2) + "\n")
        return real_running()

    monkeypatch.setattr(ib, "desktop_running", running)
    assert ib.main(["--mirror-desktop", "--wait-for-quit", "10", "--reopen"]) == 0, capsys.readouterr().err
    out = capsys.readouterr().out
    assert out.count("started again by itself") == 1 and out.count("backup: ") == 2
    assert desktop_args(path) == claude_entry(env)["args"]
    assert len(backups(env)) == 2 and all(json.loads(b.read_text()) == before for b in backups(env))
    # the second write left Desktop closed: --reopen starts it and the run ends before the deadline
    assert mirror["open"] == 1 and mirror["clock"] < 10 and len(mirror["probe"]) == 1


def test_mirror_desktop_reports_a_revert_at_the_deadline(env, mirror, monkeypatch, capsys):
    path = add_desktop(env)
    before = path.read_text()
    mirror["running"] = [True, False, False, True] + [True] * 30
    real_running = ib.desktop_running

    def running():  # reverted while Desktop runs, and it never quits again before the deadline
        if mirror["log"].count("running") == 6:
            path.write_text(before)
        return real_running()

    monkeypatch.setattr(ib, "desktop_running", running)
    assert ib.main(["--mirror-desktop", "--wait-for-quit", "5"]) == 1
    assert "reverted" in capsys.readouterr().err and path.read_text() == before


def test_mirror_desktop_aborts_if_desktop_starts_again(env, mirror, capsys):
    path = add_desktop(env)
    before = path.read_bytes()
    mirror["running"] = [False, True]
    assert ib.main(["--mirror-desktop"]) == 1 and "started again" in capsys.readouterr().err
    assert path.read_bytes() == before


def test_mirror_desktop_failed_handshake_writes_nothing(env, mirror, monkeypatch, capsys):
    path = add_desktop(env)
    before = path.read_bytes()
    monkeypatch.setattr(ib, "probe", lambda *a: (_ for _ in ()).throw(ib.InstallError("bridge exited before answering initialize")))
    assert ib.main(["--mirror-desktop"]) == 1 and path.read_bytes() == before


def test_mirror_desktop_verification_mismatch_restores(env, mirror, monkeypatch, capsys):
    path = add_desktop(env)
    before = path.read_bytes()
    monkeypatch.setattr(ib, "desktop_text", lambda doc: json.dumps({**doc, "globalShortcut": "changed"}))
    assert ib.main(["--mirror-desktop"]) == 1 and "restored" in capsys.readouterr().err
    assert path.read_bytes() == before and oct(path.stat().st_mode & 0o777) == "0o644"
    assert not list(path.parent.glob(".*.tmp"))


def test_mirror_desktop_dry_run_writes_nothing(env, mirror, capsys):
    path = add_desktop(env)
    before = path.read_bytes()
    assert ib.main(["--mirror-desktop", "--dry-run"]) == 0 and "dry run" in capsys.readouterr().out
    assert path.read_bytes() == before and not mirror["probe"]
    assert not list(Path(env["old"]).parent.glob("config-before-desktop-*"))


def test_mirror_desktop_flags_need_mirror_mode(env):
    for extra in (["--reopen"], ["--wait-for-quit", "5"]):
        r = run(env, "2.0.0", "--dry-run", *extra)
        assert r.returncode == 2 and "only valid with --mirror-desktop" in r.stderr
    assert run(env, "2.0.0", "--mirror-desktop").returncode == 2


def test_activate_warns_about_stale_desktop_entry_and_still_succeeds(env):
    path = add_desktop(env)
    r = run(env, "2.0.0", "--dry-run")
    assert r.returncode == 0 and "Desktop's rhize-bridge entry is stale" in r.stderr
    r = run(env, "2.0.0")
    assert r.returncode == 0 and "--mirror-desktop" in r.stderr, r.stderr
    path.write_text("{not json")
    r = run(env, "--rollback")
    assert r.returncode == 0 and "stale" not in r.stderr, r.stderr


def test_mirror_desktop_handshakes_again_when_the_entry_changed_during_the_wait(env, mirror, monkeypatch, capsys):
    path = add_desktop(env)
    mirror["running"] = [True, True, False]
    real_running = ib.desktop_running
    claude_json = env["home"] / ".claude.json"

    def running():  # the Claude Code entry gains a flag while Desktop is still running
        if mirror["log"].count("running") == 1:
            doc = json.loads(claude_json.read_text())
            doc["mcpServers"]["rhize-bridge"]["args"].append("--inspect-root")
            claude_json.write_text(json.dumps(doc))
        return real_running()

    monkeypatch.setattr(ib, "desktop_running", running)
    assert ib.main(["--mirror-desktop", "--wait-for-quit", "10"]) == 0, capsys.readouterr().err
    assert [e["args"][-1] for e, *_ in mirror["probe"]] == ["/c", "--inspect-root"]
    assert desktop_args(path) == claude_entry(env)["args"] and desktop_args(path)[-1] == "--inspect-root"
