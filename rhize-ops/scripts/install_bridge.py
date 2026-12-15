#!/usr/bin/env python3
"""Install, re-activate or roll back a pinned rhize-bridge release, or mirror it into Claude Desktop.

Hosts: Claude Code, Codex and (if registered) Muse Code. --mirror-desktop copies the Claude Code
entry's command and args into Claude Desktop's existing rhize-bridge entry; it never creates one.

A release is an immutable copy at ~/.rhize/agent-bridge-releases/<version>/agent_bridge.py.
Activating one changes only the script path (args[0]) of each host's rhize-bridge entry; any
other configuration change is an error and the previous state is restored. Claude Desktop rewrites
its config from memory while it runs, so --mirror-desktop writes only while Desktop is quit. Procedure
and rationale: rhize-ops/docs/agent-bridge.md.
"""
import argparse
import copy
import datetime
import hashlib
import json
import os
import queue
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import uuid
from pathlib import Path

NAME = "rhize-bridge"
TOOLS = {"request_review", "request_task", "job_status", "cancel_job"}
SOURCE = "rhize-ops/scripts/agent_bridge.py"
MANIFEST = "rhize-ops/.claude-plugin/plugin.json"
RUNNING = ("Claude Desktop is running: quit it first (it rewrites its config from memory), "
           "or pass --wait-for-quit")
POLL_SECONDS = 0.5  # wait mode: an app update relaunched Desktop about 4 s after it quit


class InstallError(Exception):
    pass


def releases():
    return Path.home() / ".rhize" / "agent-bridge-releases"


def claude_json():
    return Path.home() / ".claude.json"


def codex_toml():
    return Path.home() / ".codex" / "config.toml"


def muse_json():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "muse" / "settings.json"


def desktop_json():
    return Path.home() / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def run(argv, timeout=60, text=True):
    try:
        r = subprocess.run(argv, capture_output=True, text=text, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise InstallError(f"{' '.join(map(str, argv[:3]))} timed out after {timeout}s")
    if r.returncode:
        err = r.stderr if text else r.stderr.decode(errors="replace")
        raise InstallError(f"{' '.join(map(str, argv[:3]))} failed (exit {r.returncode}): {err.strip()[:300]}")
    return r.stdout


def private_mkdir(path):
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(path, 0o700)
    return path


def release_version(script):
    script = Path(script)
    return script.parent.name if script.parent.parent == releases() else None


def mcp_entries(doc):
    """Every Claude MCP entry keyed by (scope, name): user scope plus each project scope."""
    out = {("user", k): v for k, v in (doc.get("mcpServers") or {}).items()}
    for project, data in (doc.get("projects") or {}).items():
        out.update({(project, k): v for k, v in ((data or {}).get("mcpServers") or {}).items()})
    return out


def registrations():
    claude = json.loads(claude_json().read_text()).get("mcpServers", {}).get(NAME)
    codex = tomllib.loads(codex_toml().read_text()).get("mcp_servers", {}).get(NAME)
    missing = [h for h, e in (("Claude", claude), ("Codex", codex)) if not e]
    if missing:
        raise InstallError(f"{NAME} is not registered in {' and '.join(missing)}; do the first install "
                           "by hand (rhize-ops/docs/agent-bridge.md)")
    if claude["args"][0] != codex["args"][0]:
        raise InstallError(f"hosts disagree: Claude runs {claude['args'][0]}, Codex runs "
                           f"{codex['args'][0]}; repair one entry by hand first")
    regs = {"claude": claude, "codex": codex}
    # Muse Code is optional and registered later, so it may run a different release than Claude/Codex.
    muse = json.loads(muse_json().read_text()).get("mcpServers", {}).get(NAME) if muse_json().exists() else None
    if muse:
        regs["muse"] = muse
    return regs


def supports_muse(entry, script):
    """True when the target script accepts --origin muse (rhize-ops 0.35.0+)."""
    out = subprocess.run([entry["command"], str(script), "--help"], capture_output=True, text=True, timeout=30)
    return out.returncode == 0 and "muse" in out.stdout


def swap_muse_text(text, new):
    """Point Muse's rhize-bridge args[0] at new; any other parsed change is an error."""
    doc = json.loads(text)
    doc["mcpServers"][NAME]["args"][0] = new
    result = json.dumps(doc, indent=2) + "\n"
    if json.loads(result) != doc:
        raise InstallError("Muse settings.json would change outside rhize-bridge args[0]")
    return result


def swap_codex_text(text, old, new):
    """Replace rhize-bridge's script path; any other parsed change is an error."""
    if text.count(old) != 1:
        raise InstallError(f"expected the old script path once in config.toml, found {text.count(old)}")
    result = text.replace(old, new)
    expect = tomllib.loads(text)
    expect["mcp_servers"][NAME]["args"][0] = new
    if tomllib.loads(result) != expect:
        raise InstallError("config.toml would change outside rhize-bridge args[0]")
    return result


def check_claude_entries(before, after, entry):
    want = mcp_entries(before)
    want[("user", NAME)] = entry
    got = mcp_entries(after)
    changed = sorted(k for k in want.keys() | got.keys() if want.get(k) != got.get(k))
    if changed:
        raise InstallError(f"Claude MCP entries differ from the expected result: {changed}")


def set_claude_entry(claude_bin, entry):
    # The entry is already gone when restoring after a failed add-json.
    if NAME in json.loads(claude_json().read_text()).get("mcpServers", {}):
        run([claude_bin, "mcp", "remove", NAME, "-s", "user"])
    run([claude_bin, "mcp", "add-json", NAME, "-s", "user", json.dumps(entry)])


class Server:
    """Minimal JSON-RPC stdio client for the handshake and optional live review."""

    def __init__(self, argv, stderr):
        self.proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=stderr, text=True)
        self.lines = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()
        self.seq = 0

    def _read(self):
        for line in self.proc.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def send(self, msg):
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()

    def call(self, method, params=None, timeout=30):
        self.seq += 1
        self.send({"jsonrpc": "2.0", "id": self.seq, "method": method, "params": params or {}})
        deadline = time.monotonic() + timeout
        while True:
            try:
                line = self.lines.get(timeout=max(0.0, deadline - time.monotonic()))
            except queue.Empty:
                raise InstallError(f"bridge did not answer {method} within {timeout}s")
            if line is None:
                raise InstallError(f"bridge exited before answering {method}")
            msg = json.loads(line)
            if msg.get("id") == self.seq:
                if "error" in msg:
                    raise InstallError(f"{method} failed: {msg['error']}")
                return msg["result"]

    def tool(self, name, arguments):
        return json.loads(self.call("tools/call", {"name": name, "arguments": arguments})["content"][0]["text"])

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            raise InstallError("bridge did not exit within 30s of stdin closing")


def probe(entry, origin, evidence, model):
    """Handshake (and, with a model, one synthetic review) against the registered argv."""
    argv = [entry["command"], *entry["args"], "--state-dir", str(evidence / f"state-{origin}")]
    with open(evidence / f"probe-{origin}.stderr", "w") as stderr:
        server = Server(argv, stderr)
        try:
            init = server.call("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                              "clientInfo": {"name": "install-bridge", "version": "1"}})
            server.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
            tools = {t["name"] for t in server.call("tools/list")["tools"]}
            if tools != TOOLS:
                raise InstallError(f"{origin} bridge lists tools {sorted(tools)}, expected {sorted(TOOLS)}")
            result = {"handshake": f"initialize {init['protocolVersion']}; {len(tools)} tools"}
            if model:
                result["live_review"] = live_review(server, "codex" if origin == "claude" else "claude", model)
        finally:
            server.close()
    return result


def live_review(server, target, model):
    job = server.tool("request_review", {
        "request_id": str(uuid.uuid4()), "target": target, "model": model, "effort": "low",
        "prompt": "Review this function for a bug and answer in one sentence: def add(a, b): return a - b",
        "authority": "Synthetic install verification of the bridge release; no files are involved.",
        "timeout_seconds": 180})
    job_id = job.get("job_id") or job.get("id")
    deadline = time.monotonic() + 240
    while True:
        status = server.tool("job_status", {"job_id": job_id})
        if status.get("status") not in ("queued", "running"):
            break
        if time.monotonic() > deadline:
            raise InstallError(f"live review to {target} still {status.get('status')} after 240s")
        time.sleep(3)
    if status.get("status") != "completed":
        raise InstallError(f"live review to {target} ended {status.get('status')}")
    meta = status.get("metadata") or {}
    return {"target": target, "status": "completed",
            **{k: meta.get(k, status.get(k)) for k in ("requested_model", "observed_model", "model_identity_status")}}


def resolve_source(repo, ref, version):
    commit = run(["git", "-C", repo, "rev-parse", "--verify", f"{ref}^{{commit}}"]).strip()
    found = json.loads(run(["git", "-C", repo, "show", f"{commit}:{MANIFEST}"]))["version"]
    if found != version:
        raise InstallError(f"{ref} ({commit[:12]}) is rhize-ops {found}, not {version}")
    data = run(["git", "-C", repo, "show", f"{commit}:{SOURCE}"], text=False)
    tags = run(["git", "-C", repo, "tag", "--points-at", commit]).split()
    return {"commit": commit, "tags": tags, "data": data, "sha256": sha256(data)}


def preflight():
    bins = {h: shutil.which(h) for h in ("claude", "codex")}
    if not all(bins.values()):
        raise InstallError(f"not on PATH: {[h for h, b in bins.items() if not b]}")
    auth = json.loads(run([bins["claude"], "auth", "status", "--json"]))
    if not auth.get("loggedIn") or auth.get("authMethod") != "claude.ai":
        raise InstallError("Claude must be logged in with its claude.ai subscription login")
    login = subprocess.run([bins["codex"], "login", "status"], capture_output=True, text=True, timeout=60)
    if "ChatGPT" not in login.stdout + login.stderr:
        raise InstallError("Codex must be logged in with ChatGPT")
    return bins, {h: run([b, "--version"]).strip() for h, b in bins.items()}


def desktop_running():
    """True while the Claude Desktop app runs. -a: macOS pgrep otherwise skips its own ancestors, and a shell in
    Desktop's Code tab is a child of Desktop. No pgrep (another platform) reads as not running."""
    try:
        return subprocess.run(["pgrep", "-a", "-x", "Claude"], capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def desktop_entry():
    """(parsed Desktop config, its rhize-bridge entry); (None, None) when the file is missing."""
    if not desktop_json().exists():
        return None, None
    doc = json.loads(desktop_json().read_text())
    return doc, (doc.get("mcpServers") or {}).get(NAME)


def mirrored(desktop, claude):
    """Desktop's entry with command and args taken from the Claude Code entry; its other keys (env, ...) kept."""
    return {**desktop, "command": claude["command"], "args": list(claude["args"])}


def flag_names(args):
    return [a for a in args[1:] if isinstance(a, str) and a.startswith("--")]


def desktop_text(doc):
    return json.dumps(doc, indent=2) + "\n"


def write_atomic(path, data, mode):
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        if os.path.lexists(tmp):
            os.unlink(tmp)
        raise


def reopen_desktop():
    try:
        subprocess.run(["open", "-a", "Claude"], capture_output=True, timeout=30, check=True)
    except (OSError, subprocess.SubprocessError) as e:
        print(f"warning: could not reopen Claude Desktop ({type(e).__name__}); open it by hand", file=sys.stderr)


def warn_stale_desktop(claude):
    """One stderr line when Desktop's rhize-bridge entry differs from the given Claude Code entry; never raises."""
    try:
        _, entry = desktop_entry()
        if entry and (entry.get("command"), entry.get("args")) != (claude["command"], claude["args"]):
            print("warning: Claude Desktop's rhize-bridge entry is stale; install_bridge.py --mirror-desktop updates it "
                  "(with Desktop quit, or --wait-for-quit N --reopen)", file=sys.stderr)
    except Exception:
        pass


def mirror_desktop(opts):
    doc, entry = desktop_entry()
    if not entry:
        print(f"Claude Desktop has no {NAME} entry; nothing to mirror")
        return 0
    claude = json.loads(claude_json().read_text()).get("mcpServers", {}).get(NAME)
    if not claude:
        raise InstallError(f"{NAME} is not registered in Claude Code; nothing to mirror from")
    want = mirrored(entry, claude)
    if want == entry:
        print(f"Claude Desktop's {NAME} entry already mirrors the Claude Code entry")
        return 0
    old_args, new_args = entry.get("args") or [None], want["args"]
    print(f"desktop: {old_args[0]} -> {new_args[0]}")
    if entry.get("command") != want["command"]:
        print(f"desktop command: {entry.get('command')} -> {want['command']}")
    if old_args[1:] != new_args[1:]:
        print(f"desktop flags: {flag_names(old_args)} -> {flag_names(new_args)}")
    if opts.dry_run:
        print("dry run: no files written")
        return 0

    was_running = desktop_running()
    if was_running and not opts.wait_for_quit:
        raise InstallError(RUNNING)
    base = release_base(claude)
    stamp = f"{datetime.datetime.now(datetime.UTC):%Y%m%dT%H%M%S.%fZ}"
    if base:
        evidence = private_mkdir(base / "evidence" / f"desktop-{stamp}")
    else:
        evidence = Path(tempfile.mkdtemp(prefix="rhize-bridge-desktop-"))
    print(f"desktop: {probe(want, 'claude', evidence, None)}")
    if was_running:
        return wait_and_mirror(opts, want, evidence)
    print(f"backup: {write_desktop(entry, want, base)}\nClaude Desktop reads this file at launch.")
    return 0


class DesktopRace(InstallError):
    """Desktop started again, or its config changed, between reading the file and writing it."""


def release_base(claude):
    version = release_version(claude["args"][0])
    return releases() / version if version and (releases() / version).is_dir() else None


def fresh_entries():
    """(Desktop entry, mirrored entry) read fresh from both files; None when either entry is gone."""
    _, entry = desktop_entry()
    claude = json.loads(claude_json().read_text()).get("mcpServers", {}).get(NAME)
    if not entry or not claude:
        return None
    return entry, mirrored(entry, claude)


def write_desktop(entry, want, base):
    """Replace Desktop's entry (read as `entry`) with `want` while Desktop is quit; return the backup path.
    Raises DesktopRace, having written nothing, when Desktop started or the file changed first."""
    stamp = f"{datetime.datetime.now(datetime.UTC):%Y%m%dT%H%M%S.%fZ}"
    path = desktop_json()
    original_bytes = path.read_bytes()
    original = json.loads(original_bytes)
    if (original.get("mcpServers") or {}).get(NAME) != entry:
        raise DesktopRace("Claude Desktop's config changed during the run; nothing written, run it again")
    expect = copy.deepcopy(original)
    expect["mcpServers"][NAME] = want
    backup = private_mkdir((base or releases()) / f"config-before-desktop-{stamp}")
    (backup / path.name).write_bytes(original_bytes)
    os.chmod(backup / path.name, 0o600)
    mode = stat.S_IMODE(path.stat().st_mode)
    if desktop_running() or path.read_bytes() != original_bytes:
        raise DesktopRace("Claude Desktop started again or its config changed; nothing written")
    write_atomic(path, desktop_text(expect).encode(), mode)
    try:
        got = json.loads(path.read_text())
    except ValueError:
        got = None
    if got != expect:
        write_atomic(path, original_bytes, mode)
        raise InstallError(f"Claude Desktop config did not read back as expected; restored it from {backup}")
    return backup / path.name


def wait_and_mirror(opts, probed, evidence):
    """Wait mode: write at each quit of Desktop until the entry mirrors, up to --wait-for-quit seconds.
    The handshake already ran for `probed`; a different entry read after a quit is handshaken again."""
    deadline = time.monotonic() + opts.wait_for_quit
    written = False
    handled = False  # this quit was already acted on; wait for Desktop to run and quit again
    while True:
        if desktop_running():
            handled = False
        elif not handled:
            handled = True
            fresh = fresh_entries()  # Desktop may have written its config on the way out
            if not fresh:
                print(f"Claude Desktop or Claude Code has no {NAME} entry any more; nothing to mirror")
                return 0
            entry, want = fresh
            if want == entry and not written:
                print(f"Claude Desktop's {NAME} entry already mirrors the Claude Code entry")
                return 0
            if want != entry:
                if want != probed:
                    print(f"desktop: {probe(want, 'claude', evidence, None)}")
                    probed = want
                try:
                    backup = write_desktop(entry, want, release_base(want))
                except DesktopRace:
                    print("Claude Desktop came back before the write; waiting for its next quit")
                    handled = False
                else:
                    written = True
                    print(f"backup: {backup}\nClaude Desktop reads this file at launch.")
                    if not desktop_running():
                        # Reopen only an app this run saw running and that is still closed.
                        if opts.reopen:
                            reopen_desktop()
                        return 0
                    print("note: Claude Desktop started again by itself around the write; "
                          "watching for it to revert the entry until the wait ends")
        if time.monotonic() >= deadline:
            break
        time.sleep(POLL_SECONDS)
    if not written:
        raise InstallError(RUNNING)
    fresh = fresh_entries()
    if fresh and fresh[0] != fresh[1]:
        raise InstallError(f"Claude Desktop reverted its {NAME} entry after the write; "
                           "run --mirror-desktop again with Desktop quit")
    print(f"Claude Desktop's {NAME} entry still mirrors the Claude Code entry at the end of the wait")
    return 0


def activate(version, opts):
    regs = registrations()
    old = regs["claude"]["args"][0]
    target = releases() / version
    script = target / "agent_bridge.py"
    manifest = target / "installation.json"
    if manifest.exists():
        recorded = json.loads(manifest.read_text()).get("script_sha256")
        if sha256(script.read_bytes()) != recorded:
            raise InstallError(f"{script} no longer matches the SHA-256 in its installation.json")
        source = None
        print(f"{version}: installed copy verified ({recorded[:12]})")
    else:
        source = resolve_source(opts.repo, opts.ref, version)
        if script.exists() and sha256(script.read_bytes()) != source["sha256"]:
            raise InstallError(f"{script} exists with different content and no installation.json; inspect it")
        tags = f" ({', '.join(source['tags'])})" if source["tags"] else ""
        print(f"{version}: {opts.ref} = {source['commit'][:12]}{tags}, sha256 {source['sha256'][:12]} "
              "(the script does not fetch; fetch first if this ref is stale)")
    hosts = [h for h, e in regs.items() if e["args"][0] != str(script)]
    wanted_claude = {**regs["claude"], "args": [str(script), *regs["claude"]["args"][1:]]}
    if not hosts:
        print(f"{NAME} already runs {script}; nothing to change")
        warn_stale_desktop(wanted_claude)
        return 0
    for h in hosts:
        print(f"{h}: {regs[h]['args'][0]} -> {script}")
    live = {"codex": opts.codex_model, "claude": opts.claude_model}
    print("live review: " + ", ".join(f"to {t} {m or 'not run'}" for t, m in live.items()))
    if opts.dry_run:
        print("dry run: no files written")
        warn_stale_desktop(wanted_claude)
        return 0

    bins, versions = preflight()
    private_mkdir(releases())
    private_mkdir(target)
    if source and not script.exists():
        with os.fdopen(os.open(script, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
            f.write(source["data"])
    if "muse" in hosts and not supports_muse(regs["muse"], script):
        hosts.remove("muse")
        print(f"warning: {version} does not accept --origin muse; leaving the Muse Code entry on "
              f"{regs['muse']['args'][0]}", file=sys.stderr)
    new = {h: copy.deepcopy(e) for h, e in regs.items()}
    for h in hosts:
        new[h]["args"][0] = str(script)
    evidence = private_mkdir(target / "evidence")
    validation = {o: probe(new[o], o, evidence, live.get("codex" if o == "claude" else "claude") if o != "muse" else None)
                  for o in hosts}

    backup = private_mkdir(target / f"config-before-{datetime.datetime.now(datetime.UTC):%Y%m%dT%H%M%S.%fZ}")
    for path in (claude_json(), codex_toml(), *([muse_json()] if "muse" in regs else [])):
        shutil.copy2(path, backup / path.name)
        os.chmod(backup / path.name, 0o600)
    codex_text = codex_toml().read_text()
    muse_text = muse_json().read_text() if "muse" in hosts else None
    claude_before = json.loads(claude_json().read_text())
    if "codex" in hosts:
        codex_toml().write_text(swap_codex_text(codex_text, old, str(script)))
    try:
        if muse_text is not None:
            muse_json().write_text(swap_muse_text(muse_text, str(script)))
        if "claude" in hosts:
            set_claude_entry(bins["claude"], new["claude"])
            check_claude_entries(claude_before, json.loads(claude_json().read_text()), new["claude"])
    except InstallError:
        codex_toml().write_text(codex_text)
        if muse_text is not None:
            muse_json().write_text(muse_text)
        if "claude" in hosts:
            try:
                set_claude_entry(bins["claude"], regs["claude"])
            except InstallError as restore:
                print(f"could not restore the Claude entry; restore it from {backup}: {restore}", file=sys.stderr)
        raise

    if source:
        manifest.write_text(json.dumps({
            "plugin_version": version, "script_sha256": source["sha256"], "script": str(script),
            "source_commit": source["commit"], "release_tags": source["tags"],
            "previous_release": release_version(old), "installed_at": datetime.date.today().isoformat(),
            "host_versions": versions, "registrations": new, "backup_directory": str(backup),
            "validation": {"stdio_probe": validation,
                           "live_parent_delegation": "not run (manual: docs/agent-bridge.md step 4)"},
        }, indent=1) + "\n")
        os.chmod(manifest, 0o600)
    for origin, result in validation.items():
        print(f"{origin}: {result}")
    print(f"backups: {backup}\nRestart Claude Code, Codex (and Muse Code) sessions to load {version}; running sessions "
          f"keep {old} until then. Nothing was deleted.")
    warn_stale_desktop(new["claude"])
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("version", nargs="?", help="rhize-ops version to install or re-activate")
    target.add_argument("--rollback", action="store_true",
                        help="re-activate the previous_release recorded by the active version")
    target.add_argument("--mirror-desktop", action="store_true",
                        help="copy the Claude Code entry's command and args into Claude Desktop's rhize-bridge entry")
    parser.add_argument("--wait-for-quit", type=int, metavar="SECONDS",
                        help="with --mirror-desktop: wait up to SECONDS for Claude Desktop to quit")
    parser.add_argument("--reopen", action="store_true", help="with --mirror-desktop: after a verified write, reopen Claude Desktop if this run waited for it to quit")
    parser.add_argument("--ref", default="origin/main", help="git ref to copy a new version from")
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]),
                        help="rhize-plugins checkout (default: the one holding this script)")
    parser.add_argument("--codex-model", help="also run a live review from Claude to Codex with this model")
    parser.add_argument("--claude-model", help="also run a live review from Codex to Claude with this model")
    parser.add_argument("--dry-run", action="store_true", help="print the plan; write nothing")
    opts = parser.parse_args(argv)
    if (opts.wait_for_quit is not None or opts.reopen) and not opts.mirror_desktop:
        parser.error("--wait-for-quit and --reopen are only valid with --mirror-desktop")
    if opts.wait_for_quit is not None and opts.wait_for_quit < 0:
        parser.error("--wait-for-quit must be 0 or more")
    opts.wait_for_quit = opts.wait_for_quit or 0
    try:
        if opts.mirror_desktop:
            return mirror_desktop(opts)
        version = opts.version
        if opts.rollback:
            active = release_version(registrations()["claude"]["args"][0])
            manifest = releases() / str(active) / "installation.json"
            version = json.loads(manifest.read_text()).get("previous_release") if manifest.exists() else None
            if not version:
                raise InstallError(f"no previous_release recorded for the active version ({active})")
        return activate(version, opts)
    except InstallError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
