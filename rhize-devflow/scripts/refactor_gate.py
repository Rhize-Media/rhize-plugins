#!/usr/bin/env python3
"""Stateful CodeGraph + impact-map + component-registry enforcement.

The hook modes consume Claude/Codex-compatible JSON on stdin. The CLI modes create and
reconcile a tool-neutral receipt under ~/.claude/rhize-devflow/refactor-gate by default.
The implementation is stdlib-only and never initializes CodeGraph.
"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path, PurePosixPath
from typing import Any


SCHEMA_VERSION = "rhize-refactor-gate-v1"
ACTIVATION_POLICIES = {"auto", "required"}
IMPLEMENTATION_TASK_KIND = "implementation"
REQUIRED_PLAN_SECTIONS = (
    "current behavior",
    "intended semantic delta",
    "invariants",
    "acceptance tests",
    "implementation order",
)
DISCOVERY_QUERY_LINE = re.compile(r"(?im)^Discovery query:\s*(.+?)\s*$")
PREPARATION_ID_LINE = re.compile(r"(?im)^Preparation ID:\s*([a-f0-9]{24})\s*$")
PLANNING_PATHS = (
    ".claude/plans/",
    ".codex/plans/",
    ".Codex/plans/",
    ".wolf/",
)
PLANNING_FILES = {
    "AGENTS.md",
    "CLAUDE.md",
    "CURRENT_SPRINT.md",
    "STATE.md",
}
# Context and documentation are prose about work, not source implementation.
# Keep this shared by write, reconciliation, and release classification so a
# permitted context update cannot become an unmapped-source failure later.
DOCS_PATHS = (
    # Agent-written reports/analyses (the global instructions' designated
    # location). Prose only: code parked here stays gated like any docs tree.
    ".claude/analyses/",
    ".codex/analyses/",
    "claudedocs/",
    ".planning/",
    "docs/",
)
DOCS_FILES = PLANNING_FILES | {"README.md", "ROADMAP.md", "GUIDE.md", "CHANGELOG.md"}
DOCS_EXTENSIONS = {".md", ".markdown", ".txt", ".rst"}
CONFIG_EXTENSIONS = {".json", ".yaml", ".yml", ".toml", ".ini", ".properties", ".cfg", ".conf"}
CONFIG_BASENAMES = {
    ".npmrc",
    ".nvmrc",
    ".yarnrc",
    ".gitignore",
    ".gitattributes",
    ".dockerignore",
    ".prettierignore",
    ".eslintignore",
    ".editorconfig",
    "yarn.lock",
    "bun.lockb",
    "Gemfile.lock",
    "poetry.lock",
    "Cargo.lock",
}
CODE_EXTENSIONS = {
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".mjs",
    ".cjs",
    ".mts",
    ".cts",
    ".py",
    ".rb",
    ".go",
    ".rs",
    ".sh",
    ".zsh",
    ".bash",
    ".swift",
    ".java",
    ".kt",
    ".php",
    ".sql",
    ".vue",
    ".svelte",
    ".astro",
}
SKIP_DISCOVERY_DIRS = {
    ".git",
    ".codegraph",
    ".next",
    ".turbo",
    "node_modules",
    "dist",
    "build",
    "coverage",
}
MATERIAL_VERBS = re.compile(
    r"\b(implement|refactor|restructure|rewrite|migrate|fix|repair|modify|change|"
    r"update|add|remove|delete|replace|build|create|reduce|"
    r"simplif(?:y|ies|ied|ication)|consolidat(?:e|es|ed|ing|ion)|"
    r"deduplicat(?:e|es|ed|ing|ion))\b",
    re.IGNORECASE,
)
CODE_CONTEXT = re.compile(
    r"\b(code|application|app|repository|repo|project|component|hook|function|class|"
    r"schema|migration|api|frontend|backend|test|tests|file|files|bug|issue|feature|"
    r"implementation|database|cache|route|endpoint)\b",
    re.IGNORECASE,
)
REVIEW_ONLY_LEAD = re.compile(
    r"^\s*(review|audit|inspect|explain|analy[sz]e|report|investigate|diagnose)\b",
    re.IGNORECASE,
)
PLAN_ONLY = re.compile(
    r"^\s*(?:(?:create|write|draft|design|prepare)\s+)?(?:an?\s+)?(?:implementation\s+|"
    r"refactor(?:ing)?\s+|remediation\s+)?plan\b",
    re.IGNORECASE,
)
EXECUTION_AFTER_REVIEW = re.compile(
    r"\b(then|and)\b.{0,80}\b(implement|refactor|fix|repair|modify|change|update|add|remove|"
    r"reduce|simplif(?:y|ies|ied)|consolidat(?:e|es|ed|ing)|"
    r"deduplicat(?:e|es|ed|ing))\b",
    re.IGNORECASE | re.DOTALL,
)
READ_ONLY_REQUEST = re.compile(
    r"(?:^\s*(?:please\s+)?(?:do\s+(?:an?|the)\s+)?read[- ]only\b|"
    r"\b(?:do not|don't)\s+(?:edit|change|modify)\b|"
    r"\bwithout\s+(?:editing|changing|modifying)\b|"
    r"\bno\s+(?:source\s+)?edits\b)",
    re.IGNORECASE,
)
# A bare path token stops at shell metacharacters so e.g. `-C /repo&&echo hi` does not
# swallow the operator into the path; a quoted path may contain anything.
_PATH_TOKEN = r"\"([^\"]+)\"|'([^']+)'|([^\s&;|()<>]+)"
GIT_DASH_C_PATH = re.compile(r"\bgit\s+-C\s+(" + _PATH_TOKEN + r")")
GIT_DIR_FLAG_PATH = re.compile(r"--git-dir=(" + _PATH_TOKEN + r")")
WORK_TREE_FLAG_PATH = re.compile(r"--work-tree=(" + _PATH_TOKEN + r")")
# Anchored at the very start of the command: only a single leading `cd <dir> &&`/
# `cd <dir>;` counts as unambiguous. A subshell (`(cd ... )`) or `pushd` never matches
# this pattern at all, so they fall through to the cwd fallback without special-casing.
LEADING_CD_PREFIX = re.compile(r"^\s*cd\s+(" + _PATH_TOKEN + r")\s*(?:&&|;)\s*")
# A variable or command-substitution token anywhere in a resolved path keeps the day's
# behavior (cwd) rather than expanding it ourselves.
AMBIGUOUS_PATH_TOKEN = re.compile(r"[$`]")
# Static shell-write detection. It recognizes the common ways an agent writes a file from a
# shell; anything it misses is caught after the fact by `hook-command-post`.
HEREDOC = re.compile(
    r"(?<!<)<<-?[ \t]*(['\"]?)([A-Za-z_][\w.-]*)\1([^\n]*)\n(.*?)^[ \t]*\2[ \t]*(?:\n|\Z)",
    re.DOTALL | re.MULTILINE,
)
SHELL_OPERATOR = re.compile(r"&>>|&>|>>|>\||>&|<&|<<<|<<-|<<|&&|\|\||\|&|;;|[<>|&;()\n]")
SHELL_SEPARATORS = {"&&", "||", ";", ";;", "|", "|&", "&", "(", ")", "\n"}
SHELL_OUTPUT_REDIRECTS = {">", ">>", ">|", "&>", "&>>"}
SHELL_INPUT_REDIRECTS = {"<", "<<", "<<-", "<<<", ">&", "<&"}
# Characters hidden from the lexer when quoted or escaped: posix shlex drops quotes, so
# `grep '>' f` would otherwise read as a redirect.
SHELL_MASK = {char: chr(0xE000 + index) for index, char in enumerate("<>|&;()#\n'\" \t")}
SHELL_UNMASK = {ord(masked): char for char, masked in SHELL_MASK.items()}
# Prefixes that run the next word as the command; `rtk`/`rtk proxy` is the local rewrite hook.
SHELL_WRAPPERS = {
    "rtk", "proxy", "env", "command", "builtin", "exec", "nohup", "time", "sudo", "npx", "bunx", "pnpx",
}
RUNNER_PREFIXES = {("uv", "run"), ("poetry", "run"), ("pipenv", "run"), ("pdm", "run"),
                   ("pnpm", "exec"), ("npm", "exec"), ("yarn", "exec"), ("bundle", "exec")}
IN_PLACE_EDITORS = {"sed", "gsed", "perl", "ruby"}
# Only boolean flags may precede `i` in a cluster: `-pi`, `-ni`, `-i.bak`, never `-Ilib`.
IN_PLACE_FLAG = re.compile(r"^-[nEsrzuplaw0]*i|^--in-place")
INTERPRETER = re.compile(r"^(?:python[\d.]*|node|bun|deno|ruby|perl)$")
SNIPPET_FLAGS = {"-c", "-e", "-E", "--eval"}
READ_ONLY_APPLY_FLAGS = {"--check", "--stat", "--numstat", "--summary", "--cached"}
# Text match on purpose, so `bash -c '… && git commit'` counts; global options may precede it.
GIT_COMMIT = re.compile(r"\bgit(?:\s+(?:-[Cc]\s+\S+|--?[\w-]+(?:=\S+)?))*\s+commit\b")
STRING_LITERAL = re.compile(r"""^[rRbBuU]{0,2}(['"])([^'"]*)\1$""")
SNIPPET_STRING = re.compile(r"""(['"])([^'"\n]{1,300})\1""")
PATH_WRAPPER = re.compile(r"^(?:(?:pathlib\.)?Path|str)\(\s*(.+?)\s*\)$")
_SNIPPET_ARG = r"((?:[^,()]|\([^()]*\))+?)"
# Interpreter idioms that write a file; group 1 is the target expression.
SNIPPET_WRITES = (
    re.compile(r"\bopen\(\s*" + _SNIPPET_ARG + r"\s*,\s*(?:mode\s*=\s*)?[rRbBuU]?['\"][rbt]*[wax+]"),
    re.compile(
        r"((?:pathlib\.)?Path\(\s*(?:['\"][^'\"]*['\"]|[A-Za-z_]\w*)\s*\)|['\"][^'\"]*['\"]|[A-Za-z_]\w*)"
        r"\.write_(?:text|bytes)\("
    ),
    re.compile(
        r"\b(?:shutil\.(?:copy2?|copyfile|move)|os\.(?:replace|rename))\(\s*"
        + _SNIPPET_ARG + r"\s*,\s*" + _SNIPPET_ARG + r"\s*[,)]"
    ),
    re.compile(r"\b(?:writeFileSync|writeFile|appendFileSync|appendFile|File\.write)\(\s*" + _SNIPPET_ARG + r"\s*,"),
    re.compile(r"\bopen\s*\(?\s*(?:my\s+)?\$\w+\s*,\s*['\"]\+?>{1,2}['\"]\s*,\s*" + _SNIPPET_ARG + r"\s*\)"),
)
DIFF_PATH = re.compile(r"^(?:\+\+\+|---) (?:[ab]/)?(\S+)", re.MULTILINE)
OFF_VALUES = {"0", "false", "off", "disabled"}
# Launcher-only switch for unattended runs: `hook-prompt` arms no new receipt. Receipts that
# already exist are enforced as usual, so it gives a running session nothing to skip.
AUTO_ARM_VARIABLE = "RHIZE_REFACTOR_GATE_AUTO_ARM"
# Every gate switch (`RHIZE_REFACTOR_GATE`, `…_AUTO_ARM`, `…_STATE_DIR`). They belong to the
# operator's launcher; a session may read and write about them but not set or persist them.
CONTROL_VARIABLE = re.compile(r"RHIZE_REFACTOR_GATE(?![a-z])")
CONTROL_ASSIGNMENT = re.compile(r"^RHIZE_REFACTOR_GATE(?:_[A-Z0-9_]+)?\+?=")
CONTROL_NAME = re.compile(r"^RHIZE_REFACTOR_GATE(?:_[A-Z0-9_]+)?$")
# Text that gives a switch a value: `NAME=`, `"NAME":`, `NAME:`, a plist `<key>`, `setenv NAME`,
# fish's `set -gx NAME`.
# The look-behind allows one attempt per run of name characters, which keeps the scan linear.
CONTROL_SETTING_TEXT = re.compile(
    r"(?<![A-Za-z0-9_])RHIZE_REFACTOR_GATE[A-Z0-9_]{0,64}(?:\+?=|[\"']?\s{0,64}:|\s{0,64}</key\s{0,8}>)"
    r"|(?<![A-Za-z0-9_])(?:setenv|set\s{1,8}-\w{1,8})\s{1,8}RHIZE_REFACTOR_GATE"
)
JSON_UNICODE_ESCAPE = re.compile(r"\\u([0-9a-fA-F]{4})")
ENVIRONMENT_BUILTINS = {"export", "declare", "typeset", "readonly", "setenv", "launchctl"}
# The plain shape of a setting, used where a command is too long or too odd to parse.
CONTROL_SETTING_SHAPE = re.compile(
    r"(?<![A-Za-z0-9_])RHIZE_REFACTOR_GATE[A-Z0-9_]{0,64}\+?=|(?<![A-Za-z0-9_])setenv\s{1,8}RHIZE_REFACTOR_GATE"
)
# Commands whose arguments may be `NAME=value` settings for what they run.
ENVIRONMENT_PREFIXES = ENVIRONMENT_BUILTINS | {
    "env", "command", "builtin", "exec", "nohup", "time", "sudo", "rtk", "proxy", "timeout",
}
# Files a later session's environment is built from.
SHELL_STARTUP_FILE = re.compile(
    r"^(?:\.(?:zsh|zprofile|zlogin|bash|profile|envrc|env|pam_environment|login|xprofile|xsessionrc|cshrc|tcshrc)"
    r"|config\.fish$|environment$)"
)
MAX_IGNORE_CHECK_PATHS = 64
# Turns the host starts by itself arrive as a prompt made only of these envelopes, or led by
# one of the notices below in the host's own wording (observed on hand-backs from subagents
# and background tasks). A person who pastes one of them verbatim is read as the host.
HOST_ENVELOPE = re.compile(
    r"\s*<(task-notification|system-reminder|system-note|local-command-stdout|"
    r"local-command-stderr|local-command-caveat)(?:\s[^>]*)?>.*?</\1>",
    re.DOTALL,
)
HOST_NOTICE = re.compile(
    r"\s*(?:<agent-message(?:\s[^>]{0,200})?>\s*)?(?:\[Subagent hand-back\] The text below is the final report of a subagent this session "
    r"delegated to\b|\[SYSTEM NOTIFICATION - NOT USER INPUT\]\s+This is an automated "
    r"background-task event\b)"
)
CONTROL_VARIABLE_BLOCK = (
    "BLOCKED: the refactor gate's switches (RHIZE_REFACTOR_GATE*) are set by the operator's "
    "launcher, not from inside a session. This {what} would set or persist one. Ask the "
    "operator to change the launcher.\n"
)


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def gate_disabled() -> bool:
    return os.environ.get("RHIZE_REFACTOR_GATE", "").strip().lower() in OFF_VALUES


def canonical(path: str | Path) -> Path:
    return Path(path).expanduser().resolve()


def is_host_generated_prompt(prompt: str) -> bool:
    """True when the whole prompt is envelopes the host wrote (a background-task or subagent
    hand-back, a system note, local command output). Any text outside them is treated as a
    person's request, so the prompt is classified as usual."""
    if HOST_NOTICE.match(prompt):
        return True
    position = 0
    while True:
        match = HOST_ENVELOPE.match(prompt, position)
        if not match:
            break
        position = match.end()
    return position > 0 and not prompt[position:].strip()


def settings_env_declares(name: str, workspace: Path) -> Path | None:
    """The first Claude settings file whose `env` block sets `name`, if any.

    A session can write those files (JSON is exempt from the source gate), so a value that
    arrives through one is not proof that the launcher set it. A file that names the
    variable but cannot be parsed counts as declaring it.
    """
    config_dir = canonical(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    roots = [config_dir]
    for start in (workspace, os.environ.get("CLAUDE_PROJECT_DIR")):
        if not start:
            continue
        directory = canonical(start)
        roots.extend(parent / ".claude" for parent in (directory, *directory.parents))
    seen: set[Path] = set()
    for root in roots:
        for filename in ("settings.json", "settings.local.json"):
            candidate = root / filename
            if candidate in seen:
                continue
            seen.add(candidate)
            try:
                text = candidate.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            try:
                env = json.loads(text).get("env")
            except (json.JSONDecodeError, AttributeError, RecursionError):
                # Unreadable as settings: any mention, escaped or not, counts as declaring it.
                if name in JSON_UNICODE_ESCAPE.sub(lambda found: chr(int(found.group(1), 16)), text):
                    return candidate
                continue
            if isinstance(env, dict) and name in env:
                return candidate
    return None


# ECC 2.2.3 observer-loop.sh, global job only. Hash the whole template so
# mixed requests and upstream changes fall back to the ordinary selector.
ECC_GLOBAL_OBSERVER_SHA256 = "67ce729edbdb814e3df95cdac047494f118206c8181ff66c2d9a728eb79e948e"


def is_ecc_global_observer(prompt: str, workspace: Path) -> bool:
    """Recognize the non-interactive learning pass without exempting a directory."""
    if os.environ.get("ECC_SKIP_OBSERVE") != "1" or os.environ.get("ECC_HOOK_PROFILE") != "minimal":
        return False
    root = Path.home() / ".local/share/ecc-homunculus"
    if workspace != root or any((parent / ".git").exists() for parent in (root, *root.parents)):
        return False
    if any(settings_env_declares(key, workspace) for key in ("ECC_SKIP_OBSERVE", "ECC_HOOK_PROFILE")):
        return False
    if prompt.count(str(root)) != 4:
        return False
    normalized = prompt.replace(str(root), "ROOT")
    files = re.findall(r"ROOT/\.observer-tmp/ecc-observer-analysis\.jsonl\.[A-Za-z0-9]{6}", normalized)
    if len(files) != 2 or files[0] != files[1]:
        return False
    template = normalized.replace(files[0], "ROOT/.observer-tmp/ecc-observer-analysis.jsonl.ABC123")
    return prompt_sha256(template) == ECC_GLOBAL_OBSERVER_SHA256


def auto_arm_opt_out(workspace: Path) -> tuple[bool, Path | None]:
    """Whether the launcher switched prompt arming off, and the settings file that makes the
    request untrusted (in which case it is ignored)."""
    if os.environ.get(AUTO_ARM_VARIABLE, "").strip().lower() not in OFF_VALUES:
        return False, None
    declared = settings_env_declares(AUTO_ARM_VARIABLE, workspace)
    return declared is None, declared


def is_filesystem_root(path: Path) -> bool:
    """True for `/` (and any platform's drive root).

    A filesystem root can never describe real work, but it *contains* every path on the
    machine — so a receipt armed there matches everything in `find_state_for_path`'s
    containment scan and blocks writes and releases for every session, in every repository
    (and turn end for its owning sessions, or for every session when no owner was recorded).
    Projectless contexts (no repo cwd) are how such a receipt gets written.
    """
    resolved = canonical(path)
    return resolved.parent == resolved


def state_directory() -> Path:
    override = os.environ.get("RHIZE_REFACTOR_GATE_STATE_DIR")
    directory = canonical(override) if override else Path.home() / ".claude/rhize-devflow/refactor-gate"
    directory.mkdir(parents=True, exist_ok=True)
    try:
        directory.chmod(0o700)
    except OSError:
        pass
    return directory


def workspace_key(workspace: Path) -> str:
    digest = hashlib.sha256(str(workspace).encode()).hexdigest()[:20]
    return f"{workspace.name or 'root'}-{digest}.json"


def state_path(workspace: Path) -> Path:
    return state_directory() / workspace_key(workspace)


def read_state(workspace: Path) -> dict[str, Any] | None:
    path = state_path(workspace)
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def write_state(workspace: Path, state: dict[str, Any]) -> None:
    path = state_path(workspace)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, indent=2, sort_keys=False) + "\n")
    try:
        temporary.chmod(0o600)
    except OSError:
        pass
    temporary.replace(path)


def all_states() -> list[dict[str, Any]]:
    states: list[dict[str, Any]] = []
    for path in state_directory().glob("*.json"):
        try:
            value = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(value, dict) and value.get("workspace"):
            states.append(value)
    return states


def find_state_for_path(path: Path) -> tuple[Path, dict[str, Any] | None]:
    direct = read_state(path)
    if direct:
        return path, direct
    matches: list[tuple[int, Path, dict[str, Any]]] = []
    for state in all_states():
        workspace = canonical(state["workspace"])
        if is_filesystem_root(workspace):
            # A stale root receipt (older version, or another machine) must never match.
            # Deliberately NOT filtered in read_state: `status`/`dismiss --workspace /` must
            # still see and clear such a file.
            continue
        try:
            path.relative_to(workspace)
        except ValueError:
            continue
        matches.append((len(str(workspace)), workspace, state))
    if not matches:
        return path, None
    _, workspace, state = max(matches, key=lambda item: item[0])
    return workspace, state


def read_payload() -> dict[str, Any] | None:
    try:
        value = json.load(sys.stdin)
    except Exception:
        return None
    return value if isinstance(value, dict) else None


def payload_workspace(payload: dict[str, Any] | None) -> Path:
    raw = (payload or {}).get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    return canonical(raw)


def payload_session_id(payload: dict[str, Any] | None) -> str | None:
    value = (payload or {}).get("session_id")
    return value if isinstance(value, str) and value.strip() else None


def record_owner(state: dict[str, Any], payload: dict[str, Any]) -> bool:
    """Record the writing session as an owner of the implementation; True when added.

    Owners are the only sessions the Stop hook holds to reconciliation. Write and release
    gates stay workspace-wide, so this never widens what any session may change.
    """
    session_id = payload_session_id(payload)
    if session_id is None:
        return False
    owners = state.get("owner_sessions")
    current = {item for item in owners if isinstance(item, str)} if isinstance(owners, list) else set()
    if session_id in current:
        return False
    state["owner_sessions"] = sorted(current | {session_id})
    return True


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_fingerprint(path: Path) -> str | None:
    try:
        return sha256_file(path) if path.is_file() else None
    except OSError:
        return None


def prompt_sha256(prompt: str) -> str:
    return hashlib.sha256(prompt.encode()).hexdigest()


def should_activate(prompt: str, policy: str, task_kind: str) -> bool:
    if policy == "required":
        return task_kind == IMPLEMENTATION_TASK_KIND
    return is_material_prompt(prompt)


def plugin_version() -> str:
    manifest = Path(__file__).resolve().parents[1] / ".claude-plugin/plugin.json"
    try:
        value = json.loads(manifest.read_text()).get("version")
    except (OSError, json.JSONDecodeError):
        value = None
    return value if isinstance(value, str) and value else "unavailable"


def source_commit() -> str:
    result = run(["git", "rev-parse", "HEAD"], Path(__file__).resolve().parents[1])
    commit = result.stdout.strip().lower() if result.returncode == 0 else ""
    return commit if re.fullmatch(r"[0-9a-f]{40}", commit) else "unavailable"


def source_identity() -> dict[str, str]:
    return {
        "plugin_version": plugin_version(),
        "source_commit": source_commit(),
        "gate_source_sha256": sha256_file(Path(__file__).resolve()),
    }


def new_lifecycle(
    workspace: Path,
    prompt: str | None,
    policy: str,
    task_kind: str,
    reason_code: str,
    at: str,
) -> dict[str, Any]:
    digest = prompt_sha256(prompt) if prompt is not None else None
    trial_material = f"{workspace}\0{digest or ''}\0{at}".encode()
    return {
        "trial_id": hashlib.sha256(trial_material).hexdigest()[:24],
        "activation": {"policy": policy, "reason_code": reason_code, "task_kind": task_kind},
        "prompt_sha256": digest,
        "source_identity": source_identity(),
        "hook_event_counts": {
            "UserPromptSubmit": 1 if prompt is not None else 0,
            "PreToolUse": 0,
            "Stop": 0,
        },
        "events": [{"phase": "pending", "at": at, "verdict": "activated"}]
        if prompt is not None
        else [],
    }


def ensure_lifecycle(state: dict[str, Any], workspace: Path) -> dict[str, Any]:
    lifecycle = state.get("lifecycle")
    if isinstance(lifecycle, dict):
        return lifecycle
    lifecycle = new_lifecycle(
        workspace,
        None,
        "auto",
        "",
        "manual-prepare",
        state.get("created_at") or utc_now(),
    )
    state["lifecycle"] = lifecycle
    return lifecycle


def count_hook_event(state: dict[str, Any], workspace: Path, event: str) -> None:
    lifecycle = ensure_lifecycle(state, workspace)
    counts = lifecycle.setdefault("hook_event_counts", {})
    counts[event] = int(counts.get(event, 0)) + 1


def active_receipt(state: dict[str, Any] | None) -> bool:
    return bool(
        state
        and state.get("phase") in {"pending", "prepared", "implementation", "reconciled"}
    )


def append_lifecycle_event(
    state: dict[str, Any], workspace: Path, phase: str, at: str, verdict: str | None = None
) -> None:
    lifecycle = ensure_lifecycle(state, workspace)
    event = {"phase": phase, "at": at}
    if verdict is not None:
        event["verdict"] = verdict
    lifecycle.setdefault("events", []).append(event)


def run(command: list[str], cwd: Path, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return subprocess.CompletedProcess(command, 127, "", str(exc))


def is_material_prompt(prompt: str) -> bool:
    if not MATERIAL_VERBS.search(prompt) or not CODE_CONTEXT.search(prompt):
        return False
    if READ_ONLY_REQUEST.search(prompt) and not EXECUTION_AFTER_REVIEW.search(prompt):
        return False
    if REVIEW_ONLY_LEAD.search(prompt) and not EXECUTION_AFTER_REVIEW.search(prompt):
        return False
    if PLAN_ONLY.search(prompt) and not EXECUTION_AFTER_REVIEW.search(prompt):
        return False
    return True


def discover_repositories(workspace: Path) -> list[Path]:
    top = run(["git", "rev-parse", "--show-toplevel"], workspace)
    if top.returncode == 0 and top.stdout.strip():
        return [canonical(top.stdout.strip())]

    repositories: set[Path] = set()
    workspace_depth = len(workspace.parts)
    for root, dirs, _files in os.walk(workspace):
        root_path = Path(root)
        depth = len(root_path.parts) - workspace_depth
        dirs[:] = [name for name in dirs if name not in SKIP_DISCOVERY_DIRS]
        git_marker = root_path / ".git"
        if git_marker.exists():
            repositories.add(root_path.resolve())
            dirs[:] = []
            continue
        if depth >= 3:
            dirs[:] = []
    return sorted(repositories)


def query_tokens(query: str) -> list[str]:
    ignored = {
        "the",
        "and",
        "for",
        "with",
        "from",
        "this",
        "that",
        "then",
        "code",
        "application",
        "implementation",
        "refactor",
    }
    tokens: list[str] = []
    for token in re.findall(r"[A-Za-z][A-Za-z0-9_-]{2,}", query):
        lowered = token.lower()
        if lowered in ignored or lowered in tokens:
            continue
        tokens.append(lowered)
    return tokens[:8] or ["source"]


def rg_fallback(repo: Path, query: str, reason: str) -> dict[str, Any]:
    rg = shutil.which("rg")
    if not rg:
        return {
            "mode": "python-fallback",
            "reason": f"{reason}; rg unavailable",
            "query": query,
            "matches": [],
        }
    pattern = "|".join(re.escape(token) for token in query_tokens(query))
    result = run(
        [
            rg,
            "-n",
            "-i",
            "-m",
            "20",
            "--glob",
            "!.git/**",
            "--glob",
            "!.codegraph/**",
            "--glob",
            "!node_modules/**",
            pattern,
            ".",
        ],
        repo,
    )
    matches = result.stdout.splitlines()[:20] if result.returncode in (0, 1) else []
    return {
        "mode": "rg-fallback",
        "reason": reason,
        "query": query,
        "matches": matches,
    }


def codegraph_evidence(repo: Path, query: str, reconcile: bool = False) -> dict[str, Any]:
    if not (repo / ".codegraph").is_dir():
        return rg_fallback(repo, query, "no .codegraph index")
    executable = shutil.which("codegraph")
    if not executable:
        return rg_fallback(repo, query, ".codegraph exists but CodeGraph CLI is unavailable")

    sync_output = None
    if reconcile:
        sync = run([executable, "sync"], repo, timeout=120)
        sync_output = (sync.stdout or sync.stderr)[-2000:]
        if sync.returncode != 0:
            fallback = rg_fallback(repo, query, "CodeGraph sync failed during reconciliation")
            fallback["codegraph_sync"] = sync_output
            return fallback

    status = run([executable, "status"], repo, timeout=60)
    status_text = (status.stdout or status.stderr)[-4000:]
    if status.returncode != 0:
        fallback = rg_fallback(repo, query, "CodeGraph status failed")
        fallback["codegraph_status"] = status_text
        return fallback

    if not reconcile and re.search(r"\b(stale|out of date|out-of-date)\b", status_text, re.I):
        sync = run([executable, "sync"], repo, timeout=120)
        sync_output = (sync.stdout or sync.stderr)[-2000:]
        if sync.returncode != 0:
            fallback = rg_fallback(repo, query, "stale CodeGraph index could not be synchronized")
            fallback["codegraph_status"] = status_text
            fallback["codegraph_sync"] = sync_output
            return fallback
        status = run([executable, "status"], repo, timeout=60)
        status_text = (status.stdout or status.stderr)[-4000:]
        if status.returncode != 0:
            return rg_fallback(repo, query, "CodeGraph status failed after synchronization")

    explore = run([executable, "explore", query], repo, timeout=120)
    explore_text = (explore.stdout or explore.stderr)[-8000:]
    if explore.returncode != 0:
        fallback = rg_fallback(repo, query, "CodeGraph explore failed")
        fallback["codegraph_status"] = status_text
        fallback["codegraph_explore"] = explore_text
        return fallback
    return {
        "mode": "codegraph",
        "query": query,
        "status": status_text,
        "explore": explore_text,
        "sync": sync_output,
    }


def discover_registries(workspace: Path, repositories: list[Path], query: str) -> list[dict[str, Any]]:
    candidates: set[Path] = set()
    direct_roots = {workspace, *repositories, *(repo.parent for repo in repositories)}
    for root in direct_roots:
        candidate = root / "COMPONENT_REGISTRY.md"
        if candidate.is_file():
            candidates.add(candidate.resolve())
    workspace_depth = len(workspace.parts)
    for root, dirs, files in os.walk(workspace):
        root_path = Path(root)
        depth = len(root_path.parts) - workspace_depth
        dirs[:] = [name for name in dirs if name not in SKIP_DISCOVERY_DIRS]
        if "COMPONENT_REGISTRY.md" in files:
            candidates.add((root_path / "COMPONENT_REGISTRY.md").resolve())
        if depth >= 3:
            dirs[:] = []

    tokens = query_tokens(query)
    evidence: list[dict[str, Any]] = []
    for path in sorted(candidates):
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        matches = [
            f"{number}:{line[:240]}"
            for number, line in enumerate(text.splitlines(), 1)
            if any(token in line.lower() for token in tokens)
        ][:20]
        evidence.append(
            {
                "path": str(path),
                "sha256": hashlib.sha256(text.encode()).hexdigest(),
                "query": query,
                "matches": matches,
            }
        )
    return evidence


def git_status_snapshot(repo: Path) -> dict[str, dict[str, str | None]]:
    result = run(["git", "status", "--porcelain=v1", "-z", "--untracked-files=all"], repo)
    if result.returncode != 0:
        return {}
    entries = result.stdout.split("\0")
    snapshot: dict[str, dict[str, str | None]] = {}
    index = 0
    while index < len(entries):
        entry = entries[index]
        index += 1
        if not entry:
            continue
        status = entry[:2]
        path = entry[3:] if len(entry) > 3 else ""
        if status[0] in {"R", "C"} and index < len(entries):
            path = entries[index]
            index += 1
        # With --untracked-files=all the only directory entries git prints are untracked nested
        # repositories/worktrees (e.g. `.claude/worktrees/<agent>/`). Git never commits their
        # contents and they carry their own receipts, so they are not a change in this repo.
        if status == "??" and path.endswith("/"):
            continue
        if path:
            snapshot[path] = {
                "status": status,
                "sha256": file_fingerprint(repo / path),
            }
    return snapshot


def git_head(repo: Path) -> str | None:
    result = run(["git", "rev-parse", "HEAD"], repo)
    return result.stdout.strip() if result.returncode == 0 else None


def repo_display_prefix(workspace: Path, repo: Path) -> str:
    try:
        relative = repo.relative_to(workspace)
    except ValueError:
        return repo.name
    return "" if str(relative) == "." else str(relative)


def dirty_snapshots(workspace: Path) -> list[dict[str, Any]]:
    """Arm-time state per repository. `head` only lets hook-command-post see a `git commit`
    made while pending (it advances past other HEAD moves); prepare takes HEAD fresh."""
    return [
        {
            "root": str(repo),
            "workspace_prefix": repo_display_prefix(workspace, repo),
            "head": git_head(repo),
            "dirty": git_status_snapshot(repo),
        }
        for repo in discover_repositories(workspace)
    ]


def baseline_repository(workspace: Path, repo: Path, query: str) -> dict[str, Any]:
    return {
        "root": str(repo),
        "workspace_prefix": repo_display_prefix(workspace, repo),
        "head": git_head(repo),
        "dirty": git_status_snapshot(repo),
        "structural_evidence": codegraph_evidence(repo, query),
    }


def primary_checkout(workspace: Path) -> Path | None:
    """The primary checkout when `workspace` is a linked worktree, else None."""
    result = run(["git", "rev-parse", "--git-dir", "--git-common-dir"], workspace)
    lines = result.stdout.splitlines()
    if result.returncode != 0 or len(lines) != 2:
        return None
    git_dir, common_dir = (resolve_relative_to(line.strip(), workspace) for line in lines)
    return common_dir.parent if git_dir != common_dir and common_dir.name == ".git" else None


def validate_plan(plan: Path, workspace: Path) -> str:
    try:
        plan.relative_to(workspace)
    except ValueError as exc:
        # An orchestrator preparing a subagent's linked worktree may keep the map in the
        # primary checkout's plans directory instead of copying it in.
        primary = primary_checkout(workspace)
        if primary is None or not plan.is_relative_to(primary):
            raise ValueError(
                "impact map must be stored inside the workspace "
                "(or, for a linked worktree, inside its primary checkout)"
            ) from exc
    if not plan.is_file():
        raise ValueError(f"impact map does not exist: {plan}")
    text = plan.read_text(encoding="utf-8", errors="ignore")
    lowered = text.lower()
    for section in REQUIRED_PLAN_SECTIONS:
        if section not in lowered:
            raise ValueError(f"impact map missing required section: {section}")
    return text


def state_plan_is_current(state: dict[str, Any]) -> bool:
    plan = Path(state.get("plan", {}).get("path", ""))
    expected = state.get("plan", {}).get("sha256")
    return bool(plan.is_file() and expected and sha256_file(plan) == expected)


def prepare(workspace: Path, plan: Path, query: str, *, quiet: bool = False) -> int:
    if is_filesystem_root(workspace):
        # Warn, but exit 0 and write nothing. A nonzero exit here would be a NEW failure
        # mode in automation that cannot ask a human; a no-op only ever removes a block.
        sys.stderr.write(
            "SKIPPED: refusing to arm a refactor-evidence receipt at the filesystem root "
            f"({workspace}) — it would match every path on this machine. Re-run prepare with "
            "--workspace pointing at the repository you are actually changing.\n"
        )
        return 0
    try:
        plan_text = validate_plan(plan, workspace)
    except (OSError, ValueError) as exc:
        sys.stderr.write(f"BLOCKED: {exc}\n")
        return 2
    repositories = discover_repositories(workspace)
    if not repositories:
        sys.stderr.write("BLOCKED: no Git repository roots were found in the workspace\n")
        return 2
    previous = read_state(workspace) or {}
    previous_repositories = previous.get("repositories")
    preserve_baseline = (
        previous.get("phase") in {"prepared", "implementation"}
        and isinstance(previous_repositories, list)
        and {canonical(item["root"]) for item in previous_repositories}
        == set(repositories)
    )
    pending_baseline = previous.get("pending_baseline")
    if preserve_baseline:
        repository_states = previous_repositories
    elif (
        previous.get("phase") == "pending"
        and isinstance(pending_baseline, list)
        and {canonical(item["root"]) for item in pending_baseline} == set(repositories)
    ):
        # Edits made while pending (before any map existed) must not become baseline: keep
        # the arm-time dirty tree so reconcile still requires them in the map.
        repository_states = [
            {
                **snapshot,
                "head": git_head(canonical(snapshot["root"])),
                "structural_evidence": codegraph_evidence(canonical(snapshot["root"]), query),
            }
            for snapshot in pending_baseline
        ]
    else:
        repository_states = [baseline_repository(workspace, repo, query) for repo in repositories]
    prepared_at = utc_now()
    state: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "workspace": str(workspace),
        "phase": "prepared",
        "created_at": previous.get("created_at", prepared_at),
        "prepared_at": prepared_at,
        "query": query,
        "plan": {
            "path": str(plan),
            "sha256": hashlib.sha256(plan_text.encode()).hexdigest(),
        },
        # Re-preparing after an impact-map correction must not bless an already
        # dirty implementation as the new baseline. Preserve the original
        # repository snapshots until reconciliation succeeds.
        "repositories": repository_states,
        "registries": discover_registries(workspace, repositories, query),
        "reconciliation": None,
    }
    if isinstance(previous.get("lifecycle"), dict):
        state["lifecycle"] = previous["lifecycle"]
    if previous.get("phase") in {"pending", "prepared", "implementation"} and previous.get(
        "unprepared_source_changes"
    ):
        state["unprepared_source_changes"] = previous["unprepared_source_changes"]
    # Sessions that already wrote under this receipt still own the pending reconciliation.
    if previous.get("phase") in {"prepared", "implementation"} and isinstance(
        previous.get("owner_sessions"), list
    ):
        state["owner_sessions"] = previous["owner_sessions"]
    append_lifecycle_event(state, workspace, "prepared", prepared_at, "prepared")
    write_state(workspace, state)
    if not quiet:
        print(json.dumps(state, indent=2, sort_keys=False))
    return 0


def changed_since_baseline(workspace: Path, repo_state: dict[str, Any]) -> list[str]:
    repo = canonical(repo_state["root"])
    baseline_head = repo_state.get("head")
    baseline_dirty = repo_state.get("dirty") or {}
    candidates: set[str] = set()
    current_head = git_head(repo)
    if baseline_head and current_head and baseline_head != current_head:
        result = run(["git", "diff", "--name-only", f"{baseline_head}..{current_head}"], repo)
        if result.returncode == 0:
            candidates.update(line for line in result.stdout.splitlines() if line)
    current_dirty = git_status_snapshot(repo)
    for path, current in current_dirty.items():
        if baseline_dirty.get(path) != current:
            candidates.add(path)
    for path in list(candidates):
        baseline = baseline_dirty.get(path)
        if baseline and baseline.get("sha256") == file_fingerprint(repo / path):
            candidates.discard(path)

    prefix = repo_state.get("workspace_prefix") or ""
    displayed = [f"{prefix}/{path}" if prefix else path for path in candidates]
    return sorted(displayed)


def is_internal_evidence_path(path: str, plan_path: Path, workspace: Path) -> bool:
    try:
        relative_plan = str(plan_path.relative_to(workspace))
    except ValueError:
        relative_plan = str(plan_path)
    return (
        path == relative_plan
        or "/.codegraph/" in f"/{path}/"
        or path.startswith(".codegraph/")
        or path.startswith(".wolf/")
    )


def reconcile(workspace: Path) -> int:
    state = read_state(workspace)
    if not state or state.get("phase") not in {"prepared", "implementation", "reconciled"}:
        sys.stderr.write("BLOCKED: no prepared impact-map receipt exists for this workspace\n")
        return 2
    if not state_plan_is_current(state):
        sys.stderr.write("BLOCKED: impact map changed after preparation; run prepare again\n")
        return 2
    plan_path = canonical(state["plan"]["path"])
    plan_text = plan_path.read_text(encoding="utf-8", errors="ignore").lower()
    changed: list[str] = []
    structural: list[dict[str, Any]] = []
    exceptions: list[str] = []
    for repo_state in state["repositories"]:
        repo = canonical(repo_state["root"])
        changed.extend(changed_since_baseline(workspace, repo_state))
        evidence = codegraph_evidence(repo, state["query"], reconcile=True)
        structural.append({"root": str(repo), "evidence": evidence})
        if evidence.get("mode") != "codegraph":
            exceptions.append(f"{repo}: {evidence.get('reason', 'CodeGraph fallback')}")
    # Source changed while pending was recorded by hook-command-post; it must be mapped even
    # if a later re-arm folded it into the baseline.
    recorded = [path for path in state.get("unprepared_source_changes") or [] if isinstance(path, str)]
    changed = sorted(
        path
        for path in set(changed) | set(recorded)
        if not is_internal_evidence_path(path, plan_path, workspace)
    )
    unmapped = [
        path
        for path in changed
        if not is_config_path(path)
        and not is_planning_path(path)
        and not is_docs_path(path, workspace)
        and path.lower() not in plan_text
        and Path(path).name.lower() not in plan_text
    ]
    if unmapped:
        failed_at = utc_now()
        state["phase"] = "implementation"
        state["reconciliation"] = {
            "at": failed_at,
            "verdict": "OUT_OF_SYNC",
            "changed_files": changed,
            "unmapped_files": unmapped,
            "exceptions": exceptions,
            "structural_evidence": structural,
        }
        append_lifecycle_event(state, workspace, "reconciled", failed_at, "OUT_OF_SYNC")
        write_state(workspace, state)
        sys.stderr.write(
            "BLOCKED: actual changed files are missing from the impact map: "
            + ", ".join(unmapped)
            + "\n"
        )
        return 2
    verdict = "IN_SYNC_WITH_EXCEPTIONS" if exceptions else "IN_SYNC"
    state["phase"] = "reconciled"
    state["reconciled_at"] = utc_now()
    state["reconciliation"] = {
        "at": state["reconciled_at"],
        "verdict": verdict,
        "changed_files": changed,
        "unmapped_files": [],
        "exceptions": exceptions,
        "structural_evidence": structural,
    }
    append_lifecycle_event(state, workspace, "reconciled", state["reconciled_at"], verdict)
    write_state(workspace, state)
    print(json.dumps(state, indent=2, sort_keys=False))
    return 0


def extract_write_paths(payload: dict[str, Any]) -> list[str]:
    tool_input = payload.get("tool_input")
    if isinstance(tool_input, str):
        patch = tool_input
        direct: list[str] = []
    elif isinstance(tool_input, dict):
        direct = [
            value
            for value in (tool_input.get("file_path"), tool_input.get("path"))
            if isinstance(value, str) and value
        ]
        patch = next(
            (
                value
                for value in (
                    tool_input.get("input"),
                    tool_input.get("patch"),
                    tool_input.get("content"),
                    tool_input.get("command"),
                    tool_input.get("cmd"),
                )
                if isinstance(value, str) and "*** Begin Patch" in value
            ),
            "",
        )
    else:
        return []
    direct.extend(
        match.group(1).strip()
        for match in re.finditer(r"^\*\*\* (?:(?:Add|Update|Delete) File|Move to):\s*(.+)$", patch, re.MULTILINE)
    )
    return sorted(set(direct))


def normalized_relative_path(path: str, workspace: Path) -> str | None:
    candidate = canonical(path) if os.path.isabs(path) else canonical(workspace / path)
    try:
        return str(candidate.relative_to(workspace))
    except ValueError:
        return None


def is_planning_path(path: str) -> bool:
    normalized = path.replace("\\", "/")
    return normalized in PLANNING_FILES or any(normalized.startswith(prefix) for prefix in PLANNING_PATHS)


def is_obsidian_note(path: str, workspace: Path) -> bool:
    candidate = canonical(workspace / path)
    if candidate.suffix.lower() not in {".md", ".markdown"} or candidate.name == "SKILL.md":
        return False
    if candidate.name.startswith("."):
        return False
    for parent in candidate.parents:
        # Runtime directories and embedded projects must not inherit a vault's
        # prose exemption. Check package markers even for untracked plugins.
        if parent.name.startswith(".") or any(
            (parent / marker).exists() for marker in (".claude-plugin", ".codex-plugin")
        ):
            return False
        if (parent / ".obsidian").is_dir():
            return True
        if (parent / ".git").exists():
            return False
    return False


def is_docs_path(path: str, workspace: Path | None = None) -> bool:
    normalized = path.replace("\\", "/")
    posix = PurePosixPath(normalized)
    # Check extension first: executable code (including MDX) remains gated even
    # inside a documentation tree. Named context files can live in subprojects.
    return posix.suffix.lower() in DOCS_EXTENSIONS and (
        posix.name in DOCS_FILES
        or any(normalized.startswith(prefix) for prefix in DOCS_PATHS)
        or (workspace is not None and is_obsidian_note(normalized, workspace))
    )


def is_config_path(path: str) -> bool:
    normalized = path.replace("\\", "/")
    posix = PurePosixPath(normalized)
    basename = posix.name
    suffix = posix.suffix
    # Extension precedence is deliberate: a dotfile-shaped config path that is
    # actually executable code (e.g. `.eslintrc.js`) must stay gated.
    if suffix in CODE_EXTENSIONS:
        return False
    if suffix in CONFIG_EXTENSIONS:
        return True
    if basename in CONFIG_BASENAMES:
        return True
    if basename.startswith(".env"):
        return True
    return False


def receipt_repository_roots(state: dict[str, Any]) -> dict[Path, str | None]:
    """Repository roots recorded when the receipt was armed or prepared, deepest first, each
    with the commit it stood on then."""
    heads: dict[Path, str | None] = {}
    for key in ("repositories", "pending_baseline"):
        for item in state.get(key) or []:
            if isinstance(item, dict) and isinstance(item.get("root"), str) and item["root"]:
                head = item.get("head")
                root = canonical(item["root"])
                heads[root] = heads.get(root) or (head if isinstance(head, str) and head else None)
    return {root: heads[root] for root in sorted(heads, key=lambda item: len(item.parts), reverse=True)}


def _fold(name: str) -> str:
    return unicodedata.normalize("NFC", name).casefold()


def classify_against_roots(
    paths: list[Path], roots: dict[Path, str | None]
) -> tuple[set[Path], set[Path], set[Path]]:
    """Sort files under the receipt's repositories into tracked, ignored-and-untracked, and
    unanswerable.

    The question is put to the repositories the receipt recorded, never to whatever
    repository sits nearest the file: a `.git` planted below a root, a root whose work tree
    was pointed elsewhere, or a root whose `.git` was swapped for one that does not hold the
    recorded commit would otherwise answer for files the real repository tracks. Those
    files, and any Git cannot answer for, are unanswerable; callers treat them as source.
    Tracked is matched without regard to letter case, so a differently-cased name on a
    case-insensitive volume is still the tracked file. Files outside every root appear in
    none of the sets.
    """
    tracked: set[Path] = set()
    ignored: set[Path] = set()
    unanswerable: set[Path] = set()
    by_root: dict[Path, list[Path]] = {}
    under = [path for path in paths if any(path != root and path.is_relative_to(root) for root in roots)]
    try:
        for path in under:
            root = next(item for item in roots if path != item and path.is_relative_to(item))
            planted = any(
                (parent / ".git").exists()
                for parent in path.parents
                if parent != root and parent.is_relative_to(root)
            )
            if planted:
                unanswerable.add(path)
            else:
                by_root.setdefault(root, []).append(path)
        git_cmd = ["git", "-c", "core.quotePath=false"]
        for root, items in by_root.items():
            head = roots[root]
            top = run(["git", "rev-parse", "--show-toplevel"], root)
            known = head and run(["git", "cat-file", "-e", f"{head}^{{commit}}"], root).returncode == 0
            relatives = {str(path.relative_to(root)): path for path in items}
            listed = run(
                [*git_cmd, "ls-files", "-z", "--", *(f":(icase,literal){name}" for name in relatives)], root
            )
            if (
                not known
                or top.returncode != 0
                or not top.stdout.strip()
                or canonical(top.stdout.strip()) != root
                or listed.returncode != 0
            ):
                unanswerable.update(items)
                continue
            tracked_names = {_fold(name) for name in listed.stdout.split("\0") if name}
            # check-ignore takes plain paths (no pathspec magic) and -z only with --stdin.
            checked = run([*git_cmd, "check-ignore", "--", *relatives], root)
            if checked.returncode not in {0, 1}:
                unanswerable.update(items)
                continue
            ignored_names = set(checked.stdout.splitlines())
            for relative, path in relatives.items():
                if _fold(relative) in tracked_names:
                    tracked.add(path)
                elif relative in ignored_names:
                    ignored.add(path)
    except (OSError, ValueError, StopIteration):
        # A name the OS or Git rejects (too long, not UTF-8, NUL) is not answered for.
        return set(), set(), set(under)
    return tracked, ignored, unanswerable


def ignored_untracked_paths(paths: list[Path], roots: dict[Path, str | None]) -> set[Path]:
    """The given files that Git ignores and does not track: runtime output, caches, scratch.
    Nothing is exempt without a recorded repository or above a small number of paths."""
    if not roots or len(paths) > MAX_IGNORE_CHECK_PATHS:
        return set()
    return classify_against_roots(paths, roots)[1]


def recent_impact_maps(workspace: Path, state: dict[str, Any]) -> list[tuple[Path, str]]:
    """Find complete maps authored for this pending receipt, with explicit query metadata."""
    raw_created_at = state.get("created_at")
    lifecycle = state.get("lifecycle")
    trial_id = lifecycle.get("trial_id") if isinstance(lifecycle, dict) else None
    if not isinstance(raw_created_at, str) or not isinstance(trial_id, str):
        return []
    try:
        created_at = dt.datetime.fromisoformat(raw_created_at.replace("Z", "+00:00"))
    except ValueError:
        return []
    plans_dir = workspace / ".claude" / "plans"
    if not plans_dir.is_dir():
        return []

    matches: list[tuple[Path, str]] = []
    for candidate in plans_dir.glob("*.md"):
        try:
            if candidate.stat().st_mtime < created_at.timestamp():
                continue
            text = validate_plan(canonical(candidate), workspace)
        except (OSError, ValueError):
            continue
        preparation_match = PREPARATION_ID_LINE.search(text)
        query_match = DISCOVERY_QUERY_LINE.search(text)
        if preparation_match and preparation_match.group(1) == trial_id and query_match:
            query = query_match.group(1).strip().strip("`").strip('"').strip()
            if query:
                matches.append((canonical(candidate), query))
    return matches


def hook_prompt(
    activation_policy: str = "auto",
    task_kind: str = "",
) -> int:
    if gate_disabled():
        return 0
    payload = read_payload()
    if not payload:
        return 0
    prompt = payload.get("prompt") or payload.get("user_prompt")
    workspace = payload_workspace(payload)
    if is_filesystem_root(workspace):
        # Fail open and write nothing: a root receipt would match every path on the machine.
        return 0
    current = read_state(workspace)
    if active_receipt(current):
        count_hook_event(current, workspace, "UserPromptSubmit")
        write_state(workspace, current)
    if not isinstance(prompt, str) or not should_activate(prompt, activation_policy, task_kind):
        return 0
    if activation_policy == "auto" and "/rhize-devflow:impact-map" in prompt:
        return 0
    if activation_policy == "auto":
        # Only a person's prompt arms a receipt: nobody answers for a turn the host started,
        # and an unattended launcher says so through its own environment.
        if is_host_generated_prompt(prompt) or is_ecc_global_observer(prompt, workspace):
            return 0
        opted_out, declared_in = auto_arm_opt_out(workspace)
        if opted_out:
            return 0
        if declared_in is not None:
            print(
                f"Refactor evidence gate: {AUTO_ARM_VARIABLE} is ignored because {declared_in} "
                "declares it. Only the launcher's own environment may set it."
            )
    if current and current.get("phase") in {"prepared", "implementation"}:
        current["latest_prompt_sha256"] = prompt_sha256(prompt)
        current["updated_at"] = utc_now()
        write_state(workspace, current)
    else:
        created_at = utc_now()
        reason_code = (
            "material-prompt-selector"
            if activation_policy == "auto"
            else "caller-declared-implementation"
        )
        pending: dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "workspace": str(workspace),
            "phase": "pending",
            "created_at": created_at,
            "lifecycle": new_lifecycle(
                workspace,
                prompt,
                activation_policy,
                task_kind,
                reason_code,
                created_at,
            ),
        }
        if current and current.get("phase") == "pending" and current.get("unprepared_source_changes"):
            pending["unprepared_source_changes"] = current["unprepared_source_changes"]
        # Arm first: if the snapshot below outlives the hook timeout, the gate still holds.
        write_state(workspace, pending)
        pending["pending_baseline"] = dirty_snapshots(workspace)
        write_state(workspace, pending)
    active = read_state(workspace) or {}
    lifecycle = active.get("lifecycle")
    preparation_id = lifecycle.get("trial_id", "") if isinstance(lifecycle, dict) else ""
    auto_prepare_hint = (
        f" If the single-map auto-prepare fallback is needed, begin the map with "
        f"Preparation ID: {preparation_id} and Discovery query: <the exact query used for the map>."
        if active.get("phase") == "pending"
        else ""
    )
    print(
        "<user-prompt-submit-hook>\n"
        "Refactor evidence gate: impact-map evidence is required before source edits. "
        "Run /rhize-devflow:impact-map, persist its map, then execute the prepare command "
        f"shown by that workflow.{auto_prepare_hint}\n"
        f"Gate CLI: {Path(__file__).resolve()}\n"
        "</user-prompt-submit-hook>"
    )
    return 0


def enforce_write_payload(
    payload: dict[str, Any],
    *,
    count_invocation: bool = True,
    cwd_override: Path | None = None,
    paths: list[str] | None = None,
) -> int:
    cwd = cwd_override if cwd_override is not None else payload_workspace(payload)
    workspace, state = find_state_for_path(cwd)
    if count_invocation and active_receipt(state):
        count_hook_event(state, workspace, "PreToolUse")
        write_state(workspace, state)
    native = paths is None
    if native:
        paths = extract_write_paths(payload)
    relevant = [
        relative
        for path in paths
        if (relative := normalized_relative_path(path, workspace)) is not None
        and not is_planning_path(relative)
        and not is_config_path(relative)
        and not is_docs_path(relative, workspace)
    ]
    if not relevant or not state or state.get("phase") == "dismissed":
        return 0
    phase = state.get("phase")
    if native and phase == "pending":
        # A native write of a Git-ignored, untracked file (runtime output, a cache) is not
        # source, as on the shell path (`source_write_paths`). Only a pending receipt blocks
        # a write, so only there is anything exempted: once a map is prepared every write is
        # allowed and moves the receipt on exactly as before, which keeps an ignored file
        # that is later force-added in front of `reconcile`.
        try:
            targets = {relative: canonical(workspace / relative) for relative in relevant}
            exempt = ignored_untracked_paths(list(targets.values()), receipt_repository_roots(state))
        except (OSError, ValueError):
            targets, exempt = {}, set()
        relevant = [relative for relative in relevant if targets.get(relative) not in exempt]
        if not relevant:
            return 0
    if phase == "pending":
        candidates = recent_impact_maps(workspace, state)
        if len(candidates) != 1:
            reason = (
                "no recent complete map matching the active Preparation ID and Discovery query was found"
                if not candidates
                else f"{len(candidates)} recent maps match the active Preparation ID and Discovery query"
            )
            sys.stderr.write(
                "BLOCKED: source edits require a prepared refactor-evidence receipt; "
                f"{reason}. Blocked paths: {', '.join(relevant[:5])}. "
                "Keep the map in .claude/plans and run: python3 "
                f"{Path(__file__).resolve()} prepare --workspace \"{workspace}\" "
                "--plan \"<selected-map>\" --query \"<same discovery query>\".\n"
            )
            return 2
        plan, query = candidates[0]
        if prepare(workspace, plan, query, quiet=True) != 0:
            return 2
        sys.stdout.write(
            "Prepared the only complete impact map created for this request before the source write.\n"
        )
        state = read_state(workspace)
        if not state:
            sys.stderr.write("BLOCKED: auto-prepared impact-map receipt could not be re-read\n")
            return 2
        phase = state.get("phase")
    if phase in {"prepared", "implementation", "reconciled"} and not state_plan_is_current(state):
        sys.stderr.write("BLOCKED: impact map changed after preparation; run prepare again.\n")
        return 2
    if phase == "reconciled":
        state["reconciliation"] = None
    owner_added = phase in {"prepared", "implementation", "reconciled"} and record_owner(
        state, payload
    )
    if phase == "implementation" and owner_added:
        write_state(workspace, state)
    if phase in {"prepared", "reconciled"}:
        implementation_started_at = utc_now()
        state["phase"] = "implementation"
        state["implementation_started_at"] = implementation_started_at
        append_lifecycle_event(
            state,
            workspace,
            "implementation",
            implementation_started_at,
            "source-write-observed",
        )
        write_state(workspace, state)
    return 0


def hook_write() -> int:
    if gate_disabled():
        return 0
    payload = read_payload()
    if not payload:
        workspace = canonical(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
        _workspace, state = find_state_for_path(workspace)
        if state and state.get("phase") in {"pending", "prepared", "implementation", "reconciled"}:
            count_hook_event(state, _workspace, "PreToolUse")
            write_state(_workspace, state)
            sys.stderr.write(
                "BLOCKED: active refactor gate could not validate a malformed write payload. "
                "Retry the write with a valid harness payload.\n"
            )
            return 2
        return 0
    if persists_control_variable(payload, payload_workspace(payload)):
        sys.stderr.write(CONTROL_VARIABLE_BLOCK.format(what="write"))
        return 2
    return enforce_write_payload(payload)


def _quoted_or_bare(match: re.Match[str]) -> str:
    return match.group(2) or match.group(3) or match.group(4) or ""


def explicit_git_target(command: str) -> tuple[str, bool] | None:
    """Return `(raw_path, from_git_dir_flag)` for the first `git -C`, `--work-tree=`, or
    `--git-dir=` argument in `command`, checked in that priority order.

    These flags anchor the git invocation explicitly regardless of any `cd`, so they are
    resolved before a leading `cd` prefix is even considered.
    """
    for pattern, from_git_dir_flag in (
        (GIT_DASH_C_PATH, False),
        (WORK_TREE_FLAG_PATH, False),
        (GIT_DIR_FLAG_PATH, True),
    ):
        match = pattern.search(command)
        if match:
            raw = _quoted_or_bare(match)
            if raw:
                return raw, from_git_dir_flag
    return None


def leading_cd_target(command: str) -> str | None:
    """Return the raw argument of a single, unambiguous leading `cd <dir> &&`/`cd <dir>;`.

    Only exactly one `cd` in the whole command counts. Any further `cd` after the leading
    one — whether immediately chained (`cd a && cd b && ...`) or separated by another
    command (`cd a && npm test && cd b && git commit`) — makes the target ambiguous: the
    caller keeps today's cwd-based behavior instead of guessing which one the command
    actually meant to be in when the git verb ran. A subshell (`(cd ... )`) or `pushd`
    never matches the anchored pattern at all, so they fall through to the same cwd
    fallback without special-casing.
    """
    match = LEADING_CD_PREFIX.match(command)
    if not match:
        return None
    raw = _quoted_or_bare(match)
    if not raw or AMBIGUOUS_PATH_TOKEN.search(raw):
        return None
    remainder = command[match.end() :]
    if re.search(r"(?:^|[;&|]|\n)\s*cd\s", remainder):
        return None
    return raw


def resolve_relative_to(raw: str, base: Path) -> Path:
    if raw.startswith("~") or os.path.isabs(raw):
        return canonical(raw)
    return canonical(base / raw)


def repo_root_or_fallback(candidate: Path, cwd: Path) -> Path:
    """Resolve `candidate`'s Git repo root; fall back to `cwd` if it is not a directory
    inside a Git repository — the same trust the gate already places in `cwd` itself when
    nothing more specific is known. Never point a check at a directory with no receipt and
    no dirty-tree signal of its own just because a command happened to name it.
    """
    if not candidate.is_dir():
        return cwd
    top = run(["git", "rev-parse", "--show-toplevel"], candidate)
    if top.returncode != 0 or not top.stdout.strip():
        return cwd
    return canonical(top.stdout.strip())


def resolve_command_target_directory(command: str, cwd: Path) -> Path:
    """Resolve the Git workspace a shell command targets, when unambiguous.

    Checked in order: an explicit `git -C <dir>` / `--work-tree=<dir>` / `--git-dir=<dir>`
    (these anchor the git invocation regardless of shell state), then a single leading
    `cd <dir> &&` or `cd <dir>;` prefix with no further `cd` anywhere later in the command
    (absolute, `~`, or relative to `cwd`). Anything ambiguous — any further `cd` after the
    leading one, a subshell, `pushd`, or a variable/command substitution in the path —
    keeps today's behavior and returns `cwd` unchanged rather than guessing. A resolved
    directory that does not exist or is not inside a Git repository also falls back to
    `cwd` for the same reason.
    """
    if not command:
        return cwd

    explicit = explicit_git_target(command)
    if explicit is not None:
        raw, from_git_dir_flag = explicit
        if AMBIGUOUS_PATH_TOKEN.search(raw):
            return cwd
        candidate = resolve_relative_to(raw, cwd)
        if from_git_dir_flag and candidate.name == ".git":
            candidate = candidate.parent
        return repo_root_or_fallback(candidate, cwd)

    cd_target = leading_cd_target(command)
    if cd_target is not None:
        return repo_root_or_fallback(resolve_relative_to(cd_target, cwd), cwd)

    return cwd


def strip_heredocs(command: str) -> tuple[str, list[str]]:
    """Return the command with heredoc bodies removed (headers kept) and the bodies."""
    bodies: list[str] = []

    def keep_header(match: re.Match[str]) -> str:
        bodies.append(match.group(4))
        return f"<<{match.group(2)}{match.group(3)}\n"

    return HEREDOC.sub(keep_header, command), bodies


def mask_shell_text(command: str) -> str:
    """Hide quoted/escaped operator characters from the lexer and drop unquoted comments.

    A comment starts only where a word could (bash rules), so `x#frag` stays a word and a
    comment line no longer swallows the newline that ends it. `$'…'` becomes a plain word.
    """
    out: list[str] = []
    quote = ""
    index = 0
    while index < len(command):
        char = command[index]
        following = command[index + 1] if index + 1 < len(command) else ""
        if quote and char == "\\" and quote != "'" and following:
            out.append(SHELL_MASK.get(following, following))
            index += 1
        elif quote and char == quote[-1]:
            out.append("'" if quote == "$'" else char)
            quote = ""
        elif quote:
            out.append(SHELL_MASK.get(char, char))
        elif char == "\\" and following:
            out.append(SHELL_MASK.get(following, following))
            index += 1
        elif char == "#" and (not out or out[-1] in " \t\n;&|()<>"):
            while index + 1 < len(command) and command[index + 1] != "\n":
                index += 1
        elif char == "'" and out and out[-1] == "$":
            out[-1] = "'"
            quote = "$'"
        elif char in "'\"":
            out.append(char)
            quote = char
        else:
            out.append(char)
        index += 1
    return "".join(out)


def shell_segments(command: str) -> list[list[str]] | None:
    """Split a heredoc-free command into simple-command token lists; None if unparsable."""
    lexer = shlex.shlex(
        mask_shell_text(command.replace("\\\n", " ")), posix=True, punctuation_chars="();<>|&\n"
    )
    lexer.whitespace = " \t\r"  # newline separates commands
    lexer.whitespace_split = True  # any non-operator character belongs to the word
    lexer.commenters = ""  # stripped by mask_shell_text with bash's word-start rule
    try:
        raw = list(lexer)
    except ValueError:
        return None
    segments: list[list[str]] = [[]]
    for token in raw:
        # Words stay masked until segment_argv, so a quoted '>' never equals the operator.
        parts = SHELL_OPERATOR.findall(token) if token and set(token) <= set("();<>|&\n") else [token]
        for part in parts:
            if part in SHELL_SEPARATORS:
                segments.append([])
            else:
                segments[-1].append(part)
    return [segment for segment in segments if segment]


def segment_argv(segment: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Split a simple command into argv, output-redirect targets, and `<` inputs."""
    argv: list[str] = []
    outputs: list[str] = []
    inputs: list[str] = []
    index = 0
    while index < len(segment):
        token = segment[index]
        following = segment[index + 1].translate(SHELL_UNMASK) if index + 1 < len(segment) else None
        if token in SHELL_OUTPUT_REDIRECTS or token in SHELL_INPUT_REDIRECTS:
            if following is not None and token in SHELL_OUTPUT_REDIRECTS:
                outputs.append(following)
            elif following is not None and token == "<":
                inputs.append(following)
            index += 2
            continue
        argv.append(token.translate(SHELL_UNMASK))
        index += 1
    while argv:
        if tuple(argv[:2]) in RUNNER_PREFIXES:
            del argv[:2]
        elif argv[0] in SHELL_WRAPPERS or re.match(r"^[A-Za-z_]\w*=", argv[0]):
            argv.pop(0)
        else:
            break
    return argv, outputs, inputs


def expression_paths(expression: str, snippet: str = "", before: int = 0) -> list[str]:
    """Paths a snippet's write-target expression names: a literal, `Path('lit')`, or a name
    whose last binding before the write is one of those or a loop over a literal list.
    Anything else is left to hook-command-post rather than guessed from strings it reads."""
    expression = re.sub(r"\s+#.*$", "", expression).strip().rstrip(";").strip()
    wrapped = PATH_WRAPPER.match(expression)
    if wrapped:
        expression = wrapped.group(1)
    literal = STRING_LITERAL.match(expression)
    if literal:
        return [literal.group(2)]
    if not snippet or not re.fullmatch(r"[A-Za-z_]\w*", expression):
        return []
    bindings = [
        binding
        for binding in re.finditer(
            rf"(?m)^\s*(?:(?:const|let|var)\s+)?{expression}\s*=(?!=)\s*(.+)$"
            rf"|\bfor\s+{expression}\s+in\s+([\[(].*)$",
            snippet,
        )
        if binding.start() < before
    ]
    if not bindings:
        return []
    if bindings[-1].group(2) is not None:
        return [found.group(2) for found in SNIPPET_STRING.finditer(bindings[-1].group(2))]
    return expression_paths(bindings[-1].group(1))


def snippet_write_targets(snippet: str) -> list[str]:
    """Paths an interpreter snippet writes (the last group of each idiom is the target)."""
    return [
        path
        for pattern in SNIPPET_WRITES
        for match in pattern.finditer(snippet)
        for path in expression_paths(match.group(match.lastindex or 1) or "", snippet, match.start())
    ]


def read_patch_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")[:1_000_000]
    except OSError:
        return ""


def shell_write_candidates(command: str, cwd: Path) -> tuple[Path, list[Path]]:
    """Statically find the files a shell command is likely to write.

    Returns the directory relative paths resolve against (a single leading `cd`, else
    `cwd`) and the candidate files. Misses (`bash -c`, `eval`, scripts, `npm run`,
    `xargs`, variable paths) are left to `hook-command-post`.
    """
    if len(command) > 100_000:
        # shortcut: shlex is quadratic in word length and the hook has 5 s; the post check covers it.
        return cwd, []
    stripped, bodies = strip_heredocs(command)
    directory = cwd
    raw_cd = leading_cd_target(stripped)
    if raw_cd is not None and resolve_relative_to(raw_cd, cwd).is_dir():
        directory = resolve_relative_to(raw_cd, cwd)
    segments = shell_segments(stripped)
    if segments is None:
        return directory, []
    targets: list[str] = []  # may be new files
    existing: list[str] = []  # only counted when they already exist
    snippets: list[str] = []
    patch_texts: list[str] = []
    runs_interpreter = False
    for segment in segments:
        argv, outputs, inputs = segment_argv(segment)
        targets.extend(outputs)
        if not argv:
            continue
        name = PurePosixPath(argv[0]).name
        args = argv[1:]
        positional = [arg for arg in args if not arg.startswith("-")]
        if name == "tee":
            targets.extend(positional)
        elif name in IN_PLACE_EDITORS and any(IN_PLACE_FLAG.match(arg) for arg in args):
            existing.extend(positional)  # drops the expression: it is not an existing file
        elif name in {"cp", "mv", "install"} and len(positional) >= 2:
            *sources, destination = positional
            targets.append(destination)
            if destination.endswith("/") or resolve_relative_to(destination, directory).is_dir():
                targets.extend(f"{destination.rstrip('/')}/{PurePosixPath(src).name}" for src in sources)
            if name == "mv":
                existing.extend(sources)
        elif INTERPRETER.match(name):
            runs_interpreter = True
            snippets.extend(args[i + 1] for i, arg in enumerate(args[:-1]) if arg in SNIPPET_FLAGS)
        elif name == "patch" or (
            name == "git" and "apply" in args and not READ_ONLY_APPLY_FLAGS & set(args)
        ):
            # shortcut: diff paths resolve against the command directory, not `git -C`/-p levels.
            files = inputs + (positional[positional.index("apply") + 1 :] if name == "git" else positional)
            if name == "patch":
                existing.extend(positional)  # `patch [originalfile [patchfile]]`

            texts = [read_patch_text(resolve_relative_to(item, directory)) for item in files]
            patch_texts.extend([text for text in texts if text] or bodies)
    if runs_interpreter:
        snippets.extend(bodies)
    for snippet in snippets:
        targets.extend(snippet_write_targets(snippet))
    for text in patch_texts:
        targets.extend(path for path in DIFF_PATH.findall(text) if path != "/dev/null")

    resolved: dict[str, Path] = {}
    for items, must_exist in ((targets, False), (existing, True)):
        for item in items:
            if not item or AMBIGUOUS_PATH_TOKEN.search(item) or item.startswith("/dev/"):
                continue
            base = resolve_relative_to(item, directory)
            matches = [Path(match) for match in glob.glob(str(base))] if set(item) & set("*?[") else []
            for path in matches or [base]:
                if not must_exist or path.is_file():
                    resolved[str(path)] = path
    return directory, list(resolved.values())


def source_write_paths(paths: list[Path], directory: Path) -> list[str]:
    """Keep tracked files and new, non-ignored code files; drop scratch, logs and build output."""
    top = run(["git", "rev-parse", "--show-toplevel"], directory)
    if top.returncode != 0 or not top.stdout.strip():
        # shortcut: outside Git there is no tracked/ignored signal; keep code files only.
        return sorted(str(path) for path in paths if path.suffix in CODE_EXTENSIONS)
    repo = canonical(top.stdout.strip())
    inside = {path: str(path.relative_to(repo)) for path in paths if path.is_relative_to(repo)}
    kept = {str(path) for path in paths if path not in inside and path.suffix in CODE_EXTENSIONS}
    if inside:
        relatives = list(inside.values())
        git_cmd = ["git", "-c", "core.quotePath=false"]
        tracked = set(
            run([*git_cmd, "--literal-pathspecs", "ls-files", "-z", "--", *relatives], repo)
            .stdout.split("\0")
        )
        # check-ignore takes plain paths (no pathspec magic) and -z only with --stdin.
        ignored = set(run([*git_cmd, "check-ignore", "--", *relatives], repo).stdout.splitlines())
        kept |= {
            str(path)
            for path, relative in inside.items()
            if relative in tracked or (path.suffix in CODE_EXTENSIONS and relative not in ignored)
        }
    return sorted(kept)


def release_targets_only_exempt_changes(hint: Path) -> bool | None:
    """True if every dirty path at/above `hint` is config, planning, or documentation.

    None means the repo toplevel could not be resolved, so the caller should fall back
    to the existing unconditional block rather than guess.
    """
    top = run(["git", "rev-parse", "--show-toplevel"], hint)
    if top.returncode != 0 or not top.stdout.strip():
        return None
    repo = canonical(top.stdout.strip())
    dirty = git_status_snapshot(repo)
    if not dirty:
        # A pending/prepared receipt with nothing actually edited is a pure false
        # positive for this gate — allow it.
        return True
    return all(
        is_config_path(path) or is_planning_path(path) or is_docs_path(path, repo) for path in dirty
    )


def has_tracked_changes(hint: Path) -> bool | None:
    """Whether the repository at `hint` has a modified, staged, deleted or renamed tracked
    file. None when Git cannot answer, so the caller keeps blocking."""
    top = run(["git", "rev-parse", "--show-toplevel"], hint)
    if top.returncode != 0 or not top.stdout.strip():
        return None
    status = run(
        ["git", "status", "--porcelain=v1", "-z", "--untracked-files=no"],
        canonical(top.stdout.strip()),
    )
    return bool(status.stdout.strip("\0")) if status.returncode == 0 else None


class ShellUnsupported(Exception):
    """The command uses a shell form the release classifier does not model."""


class _Word:
    """One shell word. `text` is its value with quoting removed and expansions left out;
    `fixed` is False when the shell could turn it into something else (an expansion, a
    substitution, a glob or a brace list); `plain` means no quoting or expansion at all."""

    __slots__ = ("text", "raw", "fixed", "plain")

    def __init__(self, text: str, raw: str, fixed: bool, plain: bool) -> None:
        self.text, self.raw, self.fixed, self.plain = text, raw, fixed, plain


class _Command:
    """One simple command: its words, output-redirect targets and stdin sources."""

    __slots__ = ("words", "writes", "heredocs", "other_stdin")

    def __init__(self) -> None:
        self.words: list[_Word] = []
        self.writes: list[_Word] = []
        self.heredocs: list[tuple[str, bool, bool]] = []  # body, quoted delimiter, expands
        self.other_stdin = False


_WORD_END = " \t\n;&|()<>"
_REDIRECTS = ("&>>", "&>", "<<<", "<<-", "<<", "<>", "<&", ">>", ">&", ">|", "<", ">")
_CONTROL_OPERATORS = {";", "&", "&&", "||", "|", "|&"}
_PARAMETER = re.compile(r"\$(?:[A-Za-z_]\w*|[0-9@*#?$!-])")
# `${name}`, `${#name}` and the default/trim/replace forms whose word holds no expansion.
_PLAIN_PARAMETER = re.compile(r"#?(?:[A-Za-z_]\w*|[0-9@*])(?:(?::?[-+=?]|##?|%%?|//?)[^$`'\"{}\\()\[\]]*)?")
_MAX_SHELL_DEPTH = 6


class _ShellParser:
    """Reads a command string the way a POSIX-style shell would, far enough to list every
    simple command that would run: top level, subshells, `$(…)`, backticks, process
    substitutions, and substitutions inside double quotes and unquoted heredoc bodies.

    It never guesses. Anything it does not model (functions, `case`, arithmetic, nested
    parameter expansions, unterminated quotes or heredocs, zsh-only syntax) raises
    ShellUnsupported, and the caller falls back to the plain text match.
    """

    def __init__(self, text: str, commands: list[_Command], depth: int = 0) -> None:
        if depth > _MAX_SHELL_DEPTH:
            raise ShellUnsupported("nesting too deep")
        self.s = text
        self.i = 0
        self.commands = commands
        self.depth = depth
        self.pending: list[tuple[_Command, str, bool, bool]] = []

    def parse(self) -> None:
        self._list(None)

    def _child(self, text: str) -> "_ShellParser":
        return _ShellParser(text, self.commands, self.depth + 1)

    def _finish(self, command: _Command) -> None:
        if command.words or command.writes or command.heredocs or command.other_stdin:
            self.commands.append(command)

    def _skip_blanks(self) -> None:
        s = self.s
        while self.i < len(s):
            if s[self.i] in " \t\r":
                self.i += 1
            elif s.startswith("\\\n", self.i):
                self.i += 2
            else:
                break

    def _list(self, closer: str | None) -> None:
        s = self.s
        if closer and self.pending:
            # The shell reads that heredoc only after the line holding the closing parenthesis.
            raise ShellUnsupported("substitution or subshell while a heredoc is pending")
        command = _Command()
        while True:
            self._skip_blanks()
            if self.i >= len(s):
                if closer or self.pending:
                    raise ShellUnsupported("unterminated construct")
                self._finish(command)
                return
            char = s[self.i]
            if char == "\n":
                self.i += 1
                self._finish(command)
                command = _Command()
                self._heredoc_bodies()
            elif char == "#":
                end = s.find("\n", self.i)
                end = len(s) if end < 0 else end
                if RELEASE_TEXT.search(s[self.i : end]):
                    # A shell with comments switched off would run this text.
                    raise ShellUnsupported("release text in a comment")
                self.i = end
            elif char == ")":
                if closer != ")" or self.pending:
                    raise ShellUnsupported("unbalanced parenthesis")
                self.i += 1
                self._finish(command)
                return
            elif char == "(":
                if command.words or s.startswith("((", self.i):
                    raise ShellUnsupported("function, array or arithmetic")
                self.i += 1
                self._list(")")
            elif char in ";&|" and not s.startswith("&>", self.i):
                start = self.i
                while self.i < len(s) and s[self.i] in ";&|":
                    self.i += 1
                if s[start : self.i] not in _CONTROL_OPERATORS:
                    raise ShellUnsupported("operator")
                self._finish(command)
                command = _Command()
            elif char in "<>&" and not s.startswith(("<(", ">("), self.i):
                self._redirect(command)
            else:
                word = self._word()
                if word.plain and word.text.isdigit() and self.i < len(s) and s[self.i] in "<>":
                    self._redirect(command, int(word.text))  # `3<<EOF`, `2>file`
                    continue
                command.words.append(word)

    def _redirect(self, command: _Command, descriptor: int | None = None) -> None:
        s = self.s
        operator = next(op for op in _REDIRECTS if s.startswith(op, self.i))
        self.i += len(operator)
        self._skip_blanks()
        if self.i >= len(s) or (s[self.i] in _WORD_END and not s.startswith(("<(", ">("), self.i)):
            raise ShellUnsupported("redirect without a target")
        target = self._word()
        if operator in {"<<", "<<-"}:
            if not target.fixed:
                raise ShellUnsupported("dynamic heredoc delimiter")
            self.pending.append((command, target.text, not target.plain, operator == "<<-"))
            if descriptor not in {None, 0}:
                command.other_stdin = True  # the heredoc is not what the command reads as stdin
        elif operator in {"<<<", "<", "<>", "<&"}:
            command.other_stdin = True
        elif not (operator in {">&", "&>"} and target.plain and (target.text.isdigit() or target.text == "-")):
            command.writes.append(target)

    def _heredoc_bodies(self) -> None:
        s = self.s
        pending, self.pending = self.pending, []
        for command, delimiter, quoted, strip_tabs in pending:
            lines: list[str] = []
            while True:
                if self.i >= len(s):
                    raise ShellUnsupported("unterminated heredoc")
                end = s.find("\n", self.i)
                end = len(s) if end < 0 else end
                line = s[self.i : end]
                self.i = min(end + 1, len(s))
                if (line.lstrip("\t") if strip_tabs else line) == delimiter:
                    break
                if not quoted and line.endswith("\\"):
                    # The shell joins a continued line before it looks for the delimiter.
                    raise ShellUnsupported("line continuation in a heredoc body")
                lines.append(line)
            body = "\n".join(lines)
            expands = False
            if not quoted:
                # The shell expands an unquoted body before the command reads it.
                child = self._child(body)
                _, expands = child._expanding_text(None)
                expands = expands or "\\" in body
            command.heredocs.append((body, quoted, expands))

    def _word(self) -> _Word:
        s = self.s
        start = self.i
        text: list[str] = []
        fixed = plain = True
        while self.i < len(s):
            char = s[self.i]
            if char in _WORD_END:
                if char in "<>" and self.i == start and s.startswith("(", self.i + 1):
                    self.i += 2
                    self._list(")")  # process substitution
                    fixed = plain = False
                    continue
                break
            if char == "\\":
                if self.i + 1 >= len(s):
                    raise ShellUnsupported("trailing backslash")
                if s[self.i + 1] != "\n":
                    text.append(s[self.i + 1])
                    plain = False
                self.i += 2
            elif char == "'":
                end = s.find("'", self.i + 1)
                if end < 0:
                    raise ShellUnsupported("unterminated quote")
                text.append(s[self.i + 1 : end])
                self.i = end + 1
                plain = False
            elif char == '"':
                self.i += 1
                inner, dynamic = self._expanding_text('"')
                text.append(inner)
                fixed = fixed and not dynamic
                plain = False
            elif char == "$" and s.startswith("'", self.i + 1):
                self.i += 2  # $'…': escape sequences are not decoded, so the value is unknown
                while self.i < len(s) and s[self.i] != "'":
                    self.i += 2 if s[self.i] == "\\" else 1
                if self.i >= len(s):
                    raise ShellUnsupported("unterminated quote")
                self.i += 1
                fixed = plain = False
            elif char == "$" and s.startswith('"', self.i + 1):
                self.i += 1
            elif char == "$":
                if self._expansion():
                    fixed = False
                else:
                    text.append("$")
                plain = False
            elif char == "`":
                self._backtick()
                fixed = plain = False
            else:
                if self.i == start and char in "~=":
                    fixed = False  # tilde and zsh `=command` expansion
                elif char in "*?":
                    fixed = False
                elif char in "[{" and not (
                    self.i == start and (self.i + 1 >= len(s) or s[self.i + 1] in _WORD_END)
                ):
                    fixed = False  # glob class or brace list, not a lone `[` or `{`
                text.append(char)
                self.i += 1
        if self.i == start:
            raise ShellUnsupported("empty word")
        return _Word("".join(text), s[start : self.i], fixed, plain and fixed)

    def _expanding_text(self, end: str | None) -> tuple[str, bool]:
        """Scan double-quoted text (end='"') or an unquoted heredoc body (end=None)."""
        s = self.s
        text: list[str] = []
        dynamic = False
        escapable = '$`"\\' if end else "$`\\"
        while self.i < len(s):
            char = s[self.i]
            if char == end:
                self.i += 1
                return "".join(text), dynamic
            if char == "\\" and self.i + 1 < len(s):
                following = s[self.i + 1]
                if following in escapable:
                    text.append(following)
                elif following != "\n":
                    text.append(char + following)
                self.i += 2
            elif char == "$":
                if self._expansion():
                    dynamic = True
                else:
                    text.append("$")
            elif char == "`":
                self._backtick()
                dynamic = True
            else:
                text.append(char)
                self.i += 1
        if end:
            raise ShellUnsupported("unterminated quote")
        return "".join(text), dynamic

    def _expansion(self) -> bool:
        """Consume the `$…` at the cursor. False means it was a literal dollar sign."""
        s = self.s
        if s.startswith("$((", self.i) or s.startswith("$[", self.i):
            raise ShellUnsupported("arithmetic")
        if s.startswith("$(", self.i):
            self.i += 2
            self._list(")")
            return True
        if s.startswith("${", self.i):
            end = s.find("}", self.i + 2)
            if end < 0 or not _PLAIN_PARAMETER.fullmatch(s, self.i + 2, end):
                # Subscripts and `${name:offset}` are evaluated as arithmetic, which can run
                # a substitution stored in another variable.
                raise ShellUnsupported("parameter expansion")
            self.i = end + 1
            return True
        match = _PARAMETER.match(s, self.i)
        self.i = match.end() if match else self.i + 1
        return bool(match)

    def _backtick(self) -> None:
        s = self.s
        end = s.find("`", self.i + 1)
        if end < 0 or "\\" in s[self.i + 1 : end]:
            raise ShellUnsupported("backtick substitution")
        self._child(s[self.i + 1 : end]).parse()
        self.i = end + 1


# Fallback text match for a command the classifier cannot fully account for; git global
# options may sit between `git` and the verb.
RELEASE_TEXT = re.compile(
    r"(?:\bgit(?:\s+(?:-[Cc]\s+[^-\s]\S*|-[\w-]+(?:=\S+)?))*\s+(?:commit|push|merge)\b|\bgh\s+pr\s+merge\b)",
    re.IGNORECASE,
)
# The argv-list spelling an interpreter body uses: ["git", "-C", repo, "commit"].
RELEASE_ARGV_LIST = re.compile(
    r"""(['"])(?:git|gh)\1[\s,\[\]()]+(?:(?:(['"])[^'"\n]*\2|[\w.]+)[\s,\[\]()]+){0,8}?(['"])(?:commit|push|merge)\3""",
    re.IGNORECASE,
)
RELEASE_VERBS = {"commit", "push", "merge"}
SHELL_KEYWORD_PREFIXES = {"if", "then", "elif", "else", "do", "while", "until", "!", "{", "time"}
SHELL_KEYWORD_CLOSERS = {"fi", "done", "}"}
ASSIGNMENT_NAME = re.compile(r"^([A-Za-z_]\w*)\+?=")
# Assignments that cannot change what a later command runs: lowercase shell variables and a
# few display settings. `PATH`, `HOME`, `XDG_*`, `GIT_*`, `PERL5OPT`, `*PAGER` and every
# other exported-style name are treated as able to.
HARMLESS_ASSIGNMENT = re.compile(r"^(?:[a-z_][a-z0-9_]*|LC_ALL|LANG|TZ|NO_COLOR|FORCE_COLOR|CI|TERM|COLUMNS)$")
SHELL_NAMES = {"sh", "bash", "zsh", "dash", "ksh"}
# Commands that only read, print or move data: nothing in their arguments, stdin or
# redirects is run as a command. Interpreters, `sed`, `awk`, `find`, `xargs`, `ssh`,
# `trap`, `source`, `alias` and anything unlisted are deliberately absent.
DATA_ONLY_COMMANDS = {
    "echo", "printf", "cat", "tee", "grep", "egrep", "fgrep", "rg", "head", "tail", "wc", "sort",
    "uniq", "cut", "tr", "nl", "jq", "ls", "pwd", "cd", "pushd", "popd", "mkdir", "touch", "true",
    "false", ":", "date", "sleep", "basename", "dirname", "realpath", "readlink", "stat", "file",
    "du", "df", "diff", "cmp", "comm", "which", "type", "cp", "mv", "rm", "ln", "chmod", "column",
    "fold", "seq", "md5", "sha256sum", "base64", "tree",
}
# `read`, `test`, `[`, `wait` and `printf -v` are absent on purpose: bash evaluates an array
# subscript in their variable-name argument as arithmetic, which runs a `$(…)` inside it.
FILE_WRITERS = {"tee", "cp", "mv", "ln"}
# Arguments that make a data-only command run a program or write a file. Long options may be
# abbreviated, so a long flag is matched by prefix in both directions (see `_flag_denied`).
DATA_ONLY_DENIED_FLAGS = {
    "rg": ("--pre", "--hostname-bin"),
    "sort": ("--compress-program", "--output", "--files0-from"),
    "printf": ("-v",),
}
DATA_ONLY_DENIED_PATTERN = {"sort": re.compile(r"^-[^-]*[oT]")}
DATA_ONLY_MAX_POSITIONAL = {"uniq": 1}  # `uniq IN OUT` writes OUT
# Git subcommands that never run a command taken from their own arguments. Network verbs,
# `config`, `rebase`, `bisect`, `submodule`, `filter-branch` and aliases are not listed.
GIT_INERT_SUBCOMMANDS = {
    "status", "log", "show", "diff", "add", "grep", "rev-parse", "ls-files", "blame", "branch",
    "tag", "describe", "cat-file", "merge-base", "rev-list", "shortlog", "reflog", "show-ref",
    "for-each-ref", "ls-tree", "diff-tree", "name-rev", "check-ignore", "stash", "checkout",
    "switch", "restore", "reset", "mv", "rm", "worktree", "cherry", "count-objects", "version",
}
GIT_VALUE_OPTIONS = {"-C", "--git-dir", "--work-tree", "--namespace", "--super-prefix"}
GIT_UNSAFE_OPTIONS = ("-c", "--config-env", "--exec-path")
GIT_DENIED_FLAGS = ("--exec", "--upload-pack", "--receive-pack", "--open-files-in-pager", "-O", "--output")
GH_INERT_SUBCOMMANDS = {
    ("pr", "create"), ("pr", "comment"), ("pr", "edit"), ("pr", "view"), ("pr", "list"),
    ("pr", "status"), ("pr", "checks"), ("pr", "diff"), ("pr", "review"), ("pr", "ready"),
    ("issue", "create"), ("issue", "comment"), ("issue", "edit"), ("issue", "view"),
    ("issue", "list"), ("run", "view"), ("run", "list"), ("repo", "view"),
}
# `rtk <tool>` (the local rewrite hook) runs the tool itself only for these; `rtk proxy` runs anything.
RTK_PASSTHROUGH = {"git", "gh", "grep", "ls", "wc", "diff"}
# `git merge --ff-only`: flags that cannot turn it into anything but a fast-forward. Long
# options are matched whole, so an abbreviation or `--no-ff` leaves it a plain merge.
FAST_FORWARD_MERGE_FLAGS = {
    "--ff-only", "-q", "--quiet", "-v", "--verbose", "--stat", "--no-stat", "-n", "--no-edit",
    "--progress", "--no-progress",
}
# `git fetch [flags] [remote [refspec…]]` from a configured remote name. A URL, a path or an
# `ext::` transport as the remote, and `--upload-pack`, stay unmodelled.
PLAIN_FETCH_FLAGS = {
    "-q", "--quiet", "-v", "--verbose", "-p", "--prune", "-t", "--tags", "--no-tags", "--all",
    "--progress", "--no-progress",
}
REMOTE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
REFSPEC = re.compile(r"^\+?[A-Za-z0-9._/-]+(?::[A-Za-z0-9._/-]+)?$")
GATE_CLI_SUBCOMMANDS = {"status", "dismiss", "reconcile", "prepare"}
RELEASE, INERT, UNKNOWN, FAST_FORWARD = "release", "inert", "unknown", "fast-forward"


def _write_target_is_inert(word: _Word) -> bool:
    """A fixed path that Git would not later run or read as configuration."""
    if not word.fixed:
        return False
    parts = [part.lower() for part in PurePosixPath(word.text).parts]
    return not any(part in {".git", ".gitconfig", ".husky"} or "hook" in part for part in parts)


def _flag_denied(text: str, denied: tuple[str, ...]) -> bool:
    name = text.split("=", 1)[0]
    if not name.startswith("-") or name == "--":
        return False
    return any(
        name.startswith(flag) or (flag.startswith("--") and len(name) > 2 and flag.startswith(name))
        for flag in denied
    )


def _combine(verdicts: list[str]) -> str:
    if RELEASE in verdicts:
        return RELEASE
    if UNKNOWN in verdicts:
        return UNKNOWN
    return FAST_FORWARD if FAST_FORWARD in verdicts else INERT


def _is_fast_forward_merge(args: list[_Word]) -> bool:
    """`git merge --ff-only [refs]`: it can only move the branch to commits that already
    exist, so it publishes no local work and creates no commit."""
    if not all(word.fixed for word in args):
        return False
    flags = [word.text for word in args if word.text.startswith("-")]
    return "--ff-only" in flags and all(flag in FAST_FORWARD_MERGE_FLAGS for flag in flags)


def _is_plain_fetch(args: list[_Word]) -> bool:
    if not all(word.fixed for word in args):
        return False
    flags = [word.text for word in args if word.text.startswith("-")]
    positional = [word.text for word in args if not word.text.startswith("-")]
    return (
        all(flag in PLAIN_FETCH_FLAGS for flag in flags)
        and (not positional or bool(REMOTE_NAME.match(positional[0])))
        and all(REFSPEC.match(item) for item in positional[1:])
    )


def _is_gate_cli(interpreter: str, args: list[_Word]) -> bool:
    """`python3 <this file> status|dismiss|reconcile|prepare …`. The gate reads its arguments
    as data, so a release named in a dismissal reason is not a release. Substitutions inside
    the arguments are separate commands and are classified on their own."""
    # The bare interpreter name only: a path could be any program.
    if interpreter not in {"python3", "python"} or len(args) < 2 or not (args[0].fixed and args[1].fixed):
        return False
    script = args[0].text
    try:
        same = os.path.isabs(script) and Path(script).resolve() == Path(__file__).resolve()
    except (OSError, ValueError):
        return False
    return same and args[1].text in GATE_CLI_SUBCOMMANDS


def _classify_script(text: str, depth: int, effects: set[str]) -> str:
    commands: list[_Command] = []
    try:
        _ShellParser(text, commands, depth).parse()
    except ShellUnsupported:
        return UNKNOWN
    return _combine([_classify_command(command, depth, effects) for command in commands])


def _classify_git(args: list[_Word]) -> str:
    unsafe = False
    index = 0
    while index < len(args):
        word = args[index]
        if not word.fixed:
            return UNKNOWN
        if not word.text.startswith("-"):
            break
        if word.text.startswith(GIT_UNSAFE_OPTIONS):
            unsafe = True
        # `-C "$repo"` is the one place a dynamic value is expected and harmless.
        index += 2 if word.text in GIT_VALUE_OPTIONS or word.text == "-c" else 1
    if index >= len(args):
        return UNKNOWN if unsafe or index > len(args) else INERT
    if not args[index].fixed:
        return UNKNOWN
    subcommand = args[index].text.lower()
    if subcommand in RELEASE_VERBS:
        if args[index].text == "merge" and not unsafe and _is_fast_forward_merge(args[index + 1 :]):
            return FAST_FORWARD
        return RELEASE
    if args[index].text == "fetch" and not unsafe and _is_plain_fetch(args[index + 1 :]):
        return INERT
    if unsafe or args[index].text not in GIT_INERT_SUBCOMMANDS:
        return UNKNOWN
    if any(_flag_denied(word.text, GIT_DENIED_FLAGS) for word in args[index + 1 :]):
        return UNKNOWN
    return INERT


def _classify_gh(args: list[_Word]) -> str:
    index = 0
    while index < len(args) and args[index].fixed and args[index].text.startswith("-"):
        index += 1 if "=" in args[index].text else 2
    pair = args[index : index + 2]
    if len(pair) < 2 or not all(word.fixed for word in pair):
        return UNKNOWN
    names = (pair[0].text.lower(), pair[1].text.lower())
    if names == ("pr", "merge"):
        return RELEASE
    return INERT if (pair[0].text, pair[1].text) in GH_INERT_SUBCOMMANDS else UNKNOWN


def _classify_shell(command: _Command, args: list[_Word], depth: int, effects: set[str]) -> str:
    for index, word in enumerate(args):
        if not word.fixed:
            return UNKNOWN
        if re.fullmatch(r"-[a-zA-Z]*c[a-zA-Z]*", word.text):
            body = args[index + 1] if index + 1 < len(args) else None
            return _classify_script(body.text, depth + 1, effects) if body and body.fixed else UNKNOWN
        if not re.fullmatch(r"-[eluxvs]+", word.text):
            return UNKNOWN  # a script file or an option this does not model
    if len(command.heredocs) != 1 or command.other_stdin:
        return UNKNOWN  # reads a pipe, a file or a terminal
    body, _quoted, expands = command.heredocs[0]
    return UNKNOWN if expands else _classify_script(body, depth + 1, effects)


def _classify_command(command: _Command, depth: int, effects: set[str]) -> str:
    """Classify one simple command: a release, provably not one, or not provable."""
    words = list(command.words)
    if any(target.text != "/dev/null" for target in command.writes):
        effects.add("write")
    while words and words[0].plain and words[0].text in SHELL_KEYWORD_PREFIXES:
        words.pop(0)
    verdicts = [INERT if _write_target_is_inert(target) else UNKNOWN for target in command.writes]
    if words and words[0].plain:
        keyword = words[0].text
        if keyword in SHELL_KEYWORD_CLOSERS and len(words) == 1:
            return _combine(verdicts)
        if keyword == "for" and len(words) >= 2 and words[1].plain and (
            len(words) == 2 or (words[2].plain and words[2].text == "in")
        ):
            return _combine(verdicts)
        if keyword in SHELL_KEYWORD_CLOSERS | {"for", "case", "esac", "in", "function", "select", "coproc", "[["}:
            return UNKNOWN
    for _ in range(8):  # assignments and wrappers in front of the real command
        while words and ASSIGNMENT_NAME.match(words[0].raw):
            if not HARMLESS_ASSIGNMENT.match(ASSIGNMENT_NAME.match(words[0].raw).group(1)):
                return UNKNOWN
            words.pop(0)
        if not words:
            return _combine(verdicts)
        if not words[0].fixed:
            return UNKNOWN
        name = PurePosixPath(words[0].text).name
        following = words[1] if len(words) > 1 else None
        if name == "rtk":
            if following is None or not following.fixed:
                return UNKNOWN
            if following.text == "proxy":
                del words[:2]
            elif following.text in RTK_PASSTHROUGH:
                del words[:1]
            else:
                return UNKNOWN
        elif name in {"command", "builtin", "exec", "nohup", "env"}:
            if following is not None and following.fixed and following.text.startswith("-"):
                return _combine(verdicts) if name == "command" and following.text in {"-v", "-V"} else UNKNOWN
            del words[:1]
        elif name == "timeout":
            if following is None or not following.fixed or following.text.startswith("-") or len(words) < 3:
                return UNKNOWN
            del words[:2]
        else:
            break
    else:
        return UNKNOWN
    args = words[1:]
    lowered = name.lower()
    if name in FILE_WRITERS:
        effects.add("write")
    if lowered == "git":
        effects.add("git")
        verdicts.append(_classify_git(args))
    elif lowered == "gh":
        effects.add("git")
        verdicts.append(_classify_gh(args))
    elif name in SHELL_NAMES:
        verdicts.append(_classify_shell(command, args, depth, effects))
    elif name == "eval":
        fixed = all(word.fixed for word in args)
        script = " ".join(word.text for word in args)
        verdicts.append(_classify_script(script, depth + 1, effects) if fixed else UNKNOWN)
    elif name in DATA_ONLY_COMMANDS:
        denied = DATA_ONLY_DENIED_FLAGS.get(name, ())
        pattern = DATA_ONLY_DENIED_PATTERN.get(name)
        positional = [
            word for word in args if not (word.fixed and word.text.startswith("-") and word.text != "-")
        ]
        if (denied or pattern) and any(
            not word.fixed or _flag_denied(word.text, denied) or (pattern and pattern.match(word.text))
            for word in args
        ):
            verdicts.append(UNKNOWN)
        elif len(positional) > DATA_ONLY_MAX_POSITIONAL.get(name, len(positional)):
            verdicts.append(UNKNOWN)
        elif name in FILE_WRITERS and not all(
            _write_target_is_inert(word) for word in args if not (word.fixed and word.text.startswith("-"))
        ):
            verdicts.append(UNKNOWN)
        else:
            verdicts.append(INERT)
    elif _is_gate_cli(words[0].text, args):
        verdicts.append(INERT)
    else:
        verdicts.append(UNKNOWN)  # interpreters, scripts, package runners, anything unlisted
    return _combine(verdicts)


def command_profile(command: str) -> tuple[str, set[str]]:
    """The classifier's verdict for a command and the effects it saw (`write`, `git`)."""
    if len(command) > 100_000:
        return UNKNOWN, set()  # same bound as shell_write_candidates; the hook has 5 s
    effects: set[str] = set()
    try:
        return _classify_script(command, 0, effects), effects
    except RecursionError:
        return UNKNOWN, effects


def release_verdict(command: str) -> str:
    """`release` when a commit/push/merge would run, `fast-forward` when the only such
    command is `git merge --ff-only`, `inert` when every command that would run is accounted
    for and none is one, `unknown` otherwise."""
    verdict, effects = command_profile(command)
    if verdict in {INERT, FAST_FORWARD} and {"write", "git"} <= effects:
        # A script that both writes a file and runs git or gh is never proven harmless: the
        # file could be a hook, a config or a crafted repository the later command loads.
        return UNKNOWN
    return verdict


def is_fast_forward_update(command: str) -> bool:
    """Every command is accounted for and the only release is a fast-forward-only merge."""
    return release_verdict(command) == FAST_FORWARD


def _script_sets_control_variable(text: str, cwd: Path, depth: int) -> bool:
    commands: list[_Command] = []
    try:
        _ShellParser(text, commands, depth).parse()
    except (ShellUnsupported, RecursionError):
        # Not modelled: fall back to the plain shape of an assignment or `setenv`.
        return bool(CONTROL_SETTING_SHAPE.search(text))
    carries_setting: bool | None = None  # worked out once, and only if a launch file is written
    for command in commands:
        texts = [word.text for word in command.words]
        while texts and texts[0] in SHELL_KEYWORD_PREFIXES:
            texts.pop(0)
        leading = 0
        while leading < len(texts) and ASSIGNMENT_NAME.match(texts[leading]):
            if CONTROL_ASSIGNMENT.match(texts[leading]):
                return True  # `NAME=v cmd`
            leading += 1
        names = [PurePosixPath(item).name for item in texts]
        if leading < len(names) and names[leading] in ENVIRONMENT_PREFIXES and any(
            CONTROL_ASSIGNMENT.match(item) for item in texts[leading + 1 :]
        ):
            return True  # `export NAME=v`, `env NAME=v cmd`, `declare -x NAME=v`
        if any(CONTROL_NAME.match(item) for item in texts):
            builtins = ENVIRONMENT_BUILTINS & set(names)
            if "launchctl" in builtins and "setenv" not in texts:
                builtins.discard("launchctl")  # `launchctl getenv NAME` reads
            if builtins and not ({"-p", "-f", "-F"} & set(texts)):  # `export -p`, `declare -p NAME` print
                return True  # `export NAME`, `launchctl setenv NAME off`
        if (SHELL_NAMES | {"eval"}) & set(names) and any(
            CONTROL_VARIABLE.search(item) and _script_sets_control_variable(item, cwd, depth + 1)
            for item in texts
        ):
            return True
        # A setting written into a file a later session's environment comes from.
        targets = [target.text for target in command.writes]
        if names and names[0] in FILE_WRITERS | {"install"}:
            targets.extend(item for item in texts[1:] if not item.startswith("-"))
        if any(is_launch_environment_path(os.path.expanduser(target), cwd) for target in targets):
            if carries_setting is None:
                carries_setting = bool(
                    CONTROL_SETTING_TEXT.search(
                        "\n".join(
                            [word.text for item in commands for word in item.words]
                            + [body for item in commands for body, _quoted, _expands in item.heredocs]
                        )
                    )
                )
            if carries_setting:
                return True
    return False


def sets_control_variable(command: str, cwd: Path) -> bool:
    """A shell command that would give a gate switch a value for a child session, or persist
    one for a later session.

    Caught: an assignment or `export`/`env`/`declare`/`launchctl setenv` of the name (after
    quote removal, also inside `sh -c`/`eval` bodies and substitutions) and a redirect, `tee`
    or copy of a setting into Claude settings, a shell start-up or env file, or a plist. Text
    that only mentions a switch (a commit message, a search, documentation) passes. Best
    effort: values built at run time, interpreter bodies and launcher scripts of other names
    are not followed. A command too long to parse is judged by the plain shape of a setting.
    """
    stripped = command.replace("'", "").replace('"', "").replace("\\", "")
    if not CONTROL_VARIABLE.search(stripped):
        return False
    if len(command) > 100_000:
        return bool(CONTROL_SETTING_SHAPE.search(stripped))
    return _script_sets_control_variable(command, cwd, 0)


def write_payload_text(payload: dict[str, Any]) -> str:
    """The text a native write would put into its target."""
    tool_input = payload.get("tool_input")
    if isinstance(tool_input, str):
        return tool_input
    if not isinstance(tool_input, dict):
        return ""
    parts = [
        value
        for key in ("content", "new_string", "new_source", "input", "patch", "command", "cmd")
        if isinstance(value := tool_input.get(key), str)
    ]
    edits = tool_input.get("edits")
    if isinstance(edits, list):
        parts.extend(
            edit["new_string"]
            for edit in edits
            if isinstance(edit, dict) and isinstance(edit.get("new_string"), str)
        )
    return "\n".join(parts)


def is_launch_environment_path(path: str, cwd: Path) -> bool:
    """A file a later session's environment is built from: Claude settings, a shell start-up
    or env file, or a launchd plist. Other scripts are not followed (see
    `sets_control_variable`)."""
    try:
        candidate = canonical(path) if os.path.isabs(path) else canonical(cwd / path)
    except (OSError, ValueError):
        return False
    name = candidate.name
    if candidate.parent.name == ".claude" and name in {"settings.json", "settings.local.json"}:
        return True
    if candidate.parent.name == "environment.d" and candidate.suffix == ".conf":
        return True
    return name == ".claude.json" or candidate.suffix == ".plist" or bool(SHELL_STARTUP_FILE.match(name))


def persists_control_variable(payload: dict[str, Any], cwd: Path) -> bool:
    """A native write that puts a gate switch setting into a launch-environment file."""
    text = JSON_UNICODE_ESCAPE.sub(lambda found: chr(int(found.group(1), 16)), write_payload_text(payload))
    if not CONTROL_SETTING_TEXT.search(text):
        return False
    return any(is_launch_environment_path(path, cwd) for path in extract_write_paths(payload))


def is_release_command(command: str) -> bool:
    """Whether the gate must treat a shell command as a commit, push or merge.

    The command is parsed into the simple commands that would actually execute. Text that
    only mentions a release (a commit message, a grep pattern, a document written through a
    heredoc) is ignored only when every executable command is understood and none can run
    its arguments. Anything dynamic or unmodelled fails closed to the text match.
    """
    verdict = release_verdict(command)
    if verdict == RELEASE:
        return True
    if verdict == FAST_FORWARD:
        return True
    if verdict == INERT:
        return False
    return bool(RELEASE_TEXT.search(command) or RELEASE_ARGV_LIST.search(command))


def payload_command(payload: dict[str, Any]) -> str:
    tool_input = payload.get("tool_input") or {}
    if isinstance(tool_input, dict):
        command = tool_input.get("command") or tool_input.get("cmd") or tool_input.get("input") or ""
    else:
        command = tool_input
    return command if isinstance(command, str) else ""


def hook_command() -> int:
    if gate_disabled():
        return 0
    payload = read_payload()
    if not payload:
        return 0
    command = payload_command(payload)
    cwd = payload_workspace(payload)
    if command.lstrip().startswith("*** Begin Patch"):
        tampering = persists_control_variable(payload, cwd)  # patch text, not a shell command
    else:
        tampering = sets_control_variable(command, cwd) or (
            "*** Begin Patch" in command and persists_control_variable(payload, cwd)
        )
    if tampering:
        sys.stderr.write(CONTROL_VARIABLE_BLOCK.format(what="command"))
        return 2
    is_release = isinstance(command, str) and is_release_command(command)
    # A leading `cd <dir> &&`/`cd <dir>;`, a `git -C <path>`, or a `--git-dir=`/
    # `--work-tree=` flag can target a different repo than the payload's own cwd;
    # resolve that target once (falling back to cwd whenever it is ambiguous or does
    # not resolve to a real Git repo) and reuse it for the receipt lookup, the
    # patch-carried source-write check, and the dirty check below, so a receipt under
    # the resolved target is not missed.
    resolved_hint = (
        resolve_command_target_directory(command, cwd) if isinstance(command, str) else cwd
    )
    event_hint = resolved_hint if is_release else cwd
    event_workspace, event_state = find_state_for_path(event_hint)
    if active_receipt(event_state):
        count_hook_event(event_state, event_workspace, "PreToolUse")
        write_state(event_workspace, event_state)
    if isinstance(command, str) and "*** Begin Patch" in command:
        write_result = enforce_write_payload(
            payload, count_invocation=False, cwd_override=resolved_hint
        )
        if write_result != 0:
            return write_result
    elif isinstance(command, str) and command:
        # Shell writes (redirects, tee, sed -i, interpreter heredocs, cp/mv, patches) get the
        # same receipt checks and exemptions as native edit tools.
        try:
            directory, written = shell_write_candidates(command, cwd)
        except (OSError, ValueError):
            # A path the OS rejects (ENAMETOOLONG/NUL on Python 3.9) is no write target; fail
            # open here, hook-command-post still sees anything that actually changed.
            directory, written = cwd, []
        directory_state = find_state_for_path(directory)[1]
        if written and active_receipt(directory_state):
            sources = source_write_paths(written, directory)
            if sources:
                write_result = enforce_write_payload(
                    payload, count_invocation=False, cwd_override=directory, paths=sources
                )
                if write_result != 0:
                    return write_result
    if not is_release:
        return 0
    hint = event_hint
    state = event_state
    phase = state.get("phase") if state else None
    if phase not in {None, "reconciled", "completed", "dismissed"}:
        if phase in {"pending", "prepared"}:
            # No gated source write has happened yet in either phase. Rather than
            # block on the receipt's existence alone, check whether the release
            # command's own repo is actually dirty with anything other than
            # config/planning changes — that is the real false-positive case.
            only_exempt = release_targets_only_exempt_changes(hint)
            if only_exempt is True:
                return 0
            # A fast-forward-only merge publishes no local work, so untracked files (run
            # logs, notes) do not hold it; a tracked change still does.
            if is_fast_forward_update(command) and has_tracked_changes(hint) is False:
                return 0
        gate = Path(__file__).resolve()
        next_step = (
            "No impact map is prepared for this receipt: write the map and run prepare, or, if no "
            f"source was edited under it, run: python3 {gate} dismiss --workspace "
            f"\"{event_workspace}\" --if-unedited --reason \"<why>\"."
            if phase == "pending"
            else f"Run: python3 {gate} reconcile --workspace \"{event_workspace}\"."
        )
        sys.stderr.write(
            "BLOCKED: commit/push/merge requires a reconciled refactor-evidence receipt. "
            "Only configuration, planning, or documentation-only changes are exempt from this gate. "
            f"{next_step}\n"
        )
        return 2
    return 0


def hook_command_post() -> int:
    """PostToolUse: report source the static check missed that changed while pending.

    It cannot undo the write. It records the drift on the receipt (reconcile then requires
    those files in the map) and tells the agent, once per file.
    """
    if gate_disabled():
        return 0
    payload = read_payload()
    if not payload:
        return 0
    workspace, state = find_state_for_path(payload_workspace(payload))
    baseline = (state or {}).get("pending_baseline")
    if not state or state.get("phase") != "pending" or not isinstance(baseline, list):
        return 0
    # Only this command's own `git commit` is charged; a pull, checkout or rebase just
    # advances the stored HEAD so other people's commits never count as unprepared edits.
    committed = bool(GIT_COMMIT.search(payload_command(payload)))
    heads = {repo_state["root"]: git_head(canonical(repo_state["root"])) for repo_state in baseline}
    moved = any(repo_state.get("head") != heads[repo_state["root"]] for repo_state in baseline)
    if not committed:
        for repo_state in baseline:
            repo_state["head"] = heads[repo_state["root"]]
    reported = set(state.get("unprepared_source_changes") or [])
    changed = {path for repo_state in baseline for path in changed_since_baseline(workspace, repo_state)}
    for repo_state in baseline:
        repo_state["head"] = heads[repo_state["root"]]
    candidates = [
        path
        for path in changed - reported
        if not is_planning_path(path)
        and not is_config_path(path)
        and not is_docs_path(path, workspace)
        and not path.startswith(".codegraph/")
    ]
    # Same rule as the pre-command check: tracked files and new code files, not logs or notes.
    sources = set(source_write_paths([workspace / path for path in candidates], workspace))
    new = sorted(path for path in candidates if str(workspace / path) in sources)
    if not new:
        if moved:
            write_state(workspace, state)
        return 0
    state["unprepared_source_changes"] = sorted(reported | set(new))
    append_lifecycle_event(state, workspace, "pending", utc_now(), "unprepared-source-change")
    write_state(workspace, state)
    sys.stderr.write(
        "REFACTOR GATE: source changed while no impact map is prepared: "
        f"{', '.join(new[:10])}. This check runs after the command, so the edit already "
        "happened outside the pre-edit gate. Stop editing source, write the impact map naming "
        f"these files, and run: python3 {Path(__file__).resolve()} prepare --workspace "
        f"\"{workspace}\" --plan \"<map>\" --query \"<discovery query>\". The receipt has "
        "recorded them; reconcile will require them in the map.\n"
    )
    return 2


def hook_stop() -> int:
    if gate_disabled():
        return 0
    payload = read_payload()
    if not payload:
        return 0
    cwd = payload_workspace(payload)
    _workspace, state = find_state_for_path(cwd)
    if state and state.get("phase") not in {None, "completed", "dismissed"}:
        count_hook_event(state, _workspace, "Stop")
        write_state(_workspace, state)
    if state and state.get("phase") == "implementation":
        # Only sessions that wrote under this receipt owe the reconciliation. A session with
        # no identity, or a receipt with no recorded owner (legacy, or reached through an
        # OUT_OF_SYNC reconcile), fails closed so nothing unreconciled slips past.
        owners = state.get("owner_sessions")
        session_id = payload_session_id(payload)
        if session_id is not None and isinstance(owners, list) and owners and session_id not in owners:
            return 0
        sys.stderr.write(
            "BLOCKED: implementation changed after preparation but has not been reconciled. "
            "Run the impact-map reconciliation before declaring completion.\n"
        )
        return 2
    if state and state.get("phase") == "reconciled":
        workspace = canonical(state["workspace"])
        state["phase"] = "completed"
        state["completed_at"] = utc_now()
        append_lifecycle_event(
            state, workspace, "completed", state["completed_at"], "completed"
        )
        write_state(workspace, state)
    return 0


def source_changes_since_arm(workspace: Path, state: dict[str, Any]) -> list[str] | None:
    """Source that visibly differs from the tree the receipt was armed or prepared on, with
    anything `hook-command-post` recorded. None when that cannot be established: a missing
    baseline, local commits or a stash made since, a repository or worktree that appeared
    afterwards, or index entries Git was told not to compare (assume-unchanged,
    skip-worktree). It reads what Git reports, so it is a check against accidents, not proof."""
    phase = state.get("phase")
    baseline = state.get("pending_baseline") if phase == "pending" else state.get("repositories")
    if not isinstance(baseline, list) or not baseline:
        return None
    try:
        armed_at = dt.datetime.fromisoformat(str(state.get("created_at")).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None
    roots = {canonical(item["root"]) for item in baseline if isinstance(item, dict) and item.get("root")}
    if len(roots) != len(baseline) or roots != set(discover_repositories(workspace)):
        return None
    changed = {path for path in state.get("unprepared_source_changes") or [] if isinstance(path, str)}
    for repo_state in baseline:
        repo = canonical(repo_state["root"])
        raw = run(["git", "status", "--porcelain=v1", "-z", "--untracked-files=all"], repo)
        if raw.returncode != 0:
            return None
        # A repository created below this one after arming hides its files from `git status`.
        for entry in raw.stdout.split("\0"):
            marker = repo / entry[3:] / ".git"
            if entry.startswith("?? ") and entry.endswith("/"):
                try:
                    if marker.lstat().st_mtime >= armed_at:
                        return None
                except OSError:
                    return None
        head, base = git_head(repo), repo_state.get("head")
        if head != base:
            # Moved by a pull is fine; a commit that no remote has is local work.
            local = run(["git", "rev-list", "--max-count=1", f"{base}..HEAD", "--not", "--remotes"], repo)
            ancestor = run(["git", "merge-base", "--is-ancestor", str(base), "HEAD"], repo)
            if not base or ancestor.returncode != 0 or local.returncode != 0 or local.stdout.strip():
                return None
        # A stash made since arming may hold the edits: go by the commit time, the reflog
        # time and the time the stash log was last written.
        stashed = run(["git", "log", "-g", "--format=%ct %gd", "--date=unix", "refs/stash"], repo)
        stamps = [int(stamp) for stamp in re.findall(r"\d{9,}", stashed.stdout)]
        if stashed.stdout.strip():
            log_path = run(["git", "rev-parse", "--git-path", "logs/refs/stash"], repo).stdout.strip()
            try:
                stamps.append(int((repo / log_path).stat().st_mtime))
            except OSError:
                return None
        if any(stamp >= armed_at for stamp in stamps):
            return None
        flagged = run(["git", "ls-files", "-v"], repo)
        if flagged.returncode != 0 or any(
            line[:1] == "S" or line[:1].islower() for line in flagged.stdout.splitlines()
        ):
            return None
        before = repo_state.get("dirty") or {}
        current = git_status_snapshot(repo)
        candidates = [
            path
            for path in set(current) | set(before)
            if before.get(path) != current.get(path)
            and not is_planning_path(path)
            and not is_config_path(path)
            and not is_docs_path(path, repo)
            and not path.startswith(".codegraph/")
        ]
        sources = set(source_write_paths([repo / path for path in candidates], repo))
        prefix = repo_state.get("workspace_prefix") or ""
        changed |= {
            f"{prefix}/{path}" if prefix else path
            for path in candidates
            if str(repo / path) in sources or path in before
        }
    return sorted(changed)


def dismiss(workspace: Path, reason: str, if_unedited: bool = False) -> int:
    if len(reason.strip()) < 10:
        sys.stderr.write("BLOCKED: dismissal requires a specific reason of at least 10 characters\n")
        return 2
    if if_unedited:
        current = read_state(workspace)
        phase = current.get("phase") if current else None
        if phase not in {"pending", "prepared", "implementation"}:
            print(f"refactor evidence gate: nothing to dismiss ({phase or 'none'}) ({workspace})")
            return 0
        changes = None if phase == "implementation" else source_changes_since_arm(workspace, current)
        if changes is None or changes:
            detail = (
                "source was written under it"
                if phase == "implementation"
                else "its starting tree could not be compared"
                if changes is None
                else "source changed since it was armed: " + ", ".join(changes[:10])
            )
            sys.stderr.write(
                f"BLOCKED: this receipt is not unedited ({detail}). Prepare and reconcile the "
                "impact map.\n"
            )
            return 2
    state = read_state(workspace) or {
        "schema_version": SCHEMA_VERSION,
        "workspace": str(workspace),
        "created_at": utc_now(),
    }
    if if_unedited:
        state["dismissal_check"] = "no-visible-source-change"
    state["phase"] = "dismissed"
    state["dismissed_at"] = utc_now()
    state["dismissal_reason"] = reason.strip()
    append_lifecycle_event(state, workspace, "dismissed", state["dismissed_at"], "dismissed")
    write_state(workspace, state)
    print(json.dumps(state, indent=2, sort_keys=False))
    return 0


def status(workspace: Path, as_json: bool) -> int:
    state = read_state(workspace) or {
        "schema_version": SCHEMA_VERSION,
        "workspace": str(workspace),
        "phase": "none",
    }
    if as_json:
        print(json.dumps(state, indent=2, sort_keys=False))
    else:
        print(f"refactor evidence gate: {state['phase']} ({workspace})")
        if state.get("plan", {}).get("path"):
            print(f"impact map: {state['plan']['path']}")
        verdict = (state.get("reconciliation") or {}).get("verdict")
        if verdict:
            print(f"reconciliation: {verdict}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prompt_parser = sub.add_parser("hook-prompt")
    prompt_parser.add_argument(
        "--activation-policy", choices=sorted(ACTIVATION_POLICIES), default="auto"
    )
    prompt_parser.add_argument("--task-kind", default="")
    for hook in ("hook-write", "hook-command", "hook-command-post", "hook-stop"):
        sub.add_parser(hook)
    prepare_parser = sub.add_parser("prepare")
    prepare_parser.add_argument("--workspace", required=True)
    prepare_parser.add_argument("--plan", required=True)
    prepare_parser.add_argument("--query", required=True)
    reconcile_parser = sub.add_parser("reconcile")
    reconcile_parser.add_argument("--workspace", required=True)
    status_parser = sub.add_parser("status")
    status_parser.add_argument("--workspace", required=True)
    status_parser.add_argument("--json", action="store_true")
    dismiss_parser = sub.add_parser("dismiss")
    dismiss_parser.add_argument("--workspace", required=True)
    dismiss_parser.add_argument("--reason", required=True)
    dismiss_parser.add_argument(
        "--if-unedited",
        action="store_true",
        help="dismiss only a pending/prepared receipt with no source change since it was armed",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.command == "hook-prompt":
        return hook_prompt(args.activation_policy, args.task_kind.strip().lower())
    if args.command == "hook-write":
        return hook_write()
    if args.command == "hook-command":
        return hook_command()
    if args.command == "hook-command-post":
        return hook_command_post()
    if args.command == "hook-stop":
        return hook_stop()
    workspace = canonical(args.workspace)
    if args.command == "prepare":
        return prepare(workspace, canonical(args.plan), args.query.strip())
    if args.command == "reconcile":
        return reconcile(workspace)
    if args.command == "status":
        return status(workspace, args.json)
    if args.command == "dismiss":
        return dismiss(workspace, args.reason, args.if_unedited)
    return 2


if __name__ == "__main__":
    sys.exit(main())
