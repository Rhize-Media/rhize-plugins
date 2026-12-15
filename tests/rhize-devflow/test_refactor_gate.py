#!/usr/bin/env python3
"""Behavior tests for the global refactor evidence gate."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "rhize-devflow/scripts/refactor_gate.py"


def run_gate(
    state_dir: Path,
    *args: str,
    payload: dict | str | None = None,
    cwd: Path | None = None,
    extra_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["RHIZE_REFACTOR_GATE_STATE_DIR"] = str(state_dir)
    if extra_env:
        env.update(extra_env)
    stdin = "" if payload is None else payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        input=stdin,
        capture_output=True,
        text=True,
        cwd=cwd,
        env=env,
    )


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=True
    )
    return result.stdout.strip()


def init_repo(path: Path) -> None:
    path.mkdir(parents=True)
    git(path, "init", "-q")
    git(path, "config", "user.email", "test@example.com")
    git(path, "config", "user.name", "Test")
    (path / "src").mkdir()
    (path / "src/example.ts").write_text("export const value = 1\n")
    git(path, "add", ".")
    git(path, "commit", "-qm", "initial")


def write_plan(
    path: Path,
    mentioned_files: tuple[str, ...] = (),
    *,
    preparation_id: str | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    files = "\n".join(f"- `{name}`" for name in mentioned_files)
    preparation = f"Preparation ID: {preparation_id}\n" if preparation_id else ""
    path.write_text(
        f"""# Impact Map: Example refactor

{preparation}Discovery query: `Refactor the application example safely`

## Current behavior and evidence
- Existing behavior.

## Intended semantic delta
- Change the behavior safely.

## Invariants and must-not-change boundaries
- Preserve compatibility.

## Current structural touchpoints
{files or '- No production files yet.'}

## Acceptance tests
- Boundary behavior remains covered.

## Implementation order
1. Add tests.
2. Implement.
3. Reconcile.
"""
    )


RELEASE_FIXTURE = "git " + "commit -m unrelated-work"


@pytest.mark.parametrize("entrypoint", ["hook-write", "hook-command"])
@pytest.mark.parametrize(
    ("path", "expected"),
    [
        (".planning/STATE.md", 0),
        (".planning/phases/01/01-SUMMARY.md", 0),
        ("docs/design-record.md", 0),
        ("docs/context/notes.rst", 0),
        ("README.md", 0),
        ("packages/app/AGENTS.md", 0),
        ("packages/app/STATE.md", 0),
        (".planning/fix.py", 2),
        ("docs/fix.ts", 2),
        ("docs/component.mdx", 2),
        (".planning/component.mdx", 2),
        ("claudedocs/component.mdx", 2),
        (".claude/analyses/mcp-impact.md", 0),
        (".codex/analyses/report.md", 0),
        (".claude/analyses/probe.py", 2),
        (".codex/analyses/probe.py", 2),
        ("src/example.ts", 2),
        ("src/content.md", 2),
    ],
)
def test_context_documents_are_exempt_but_source_stays_gated(
    tmp_path: Path, entrypoint: str, path: str, expected: int
) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Refactor the application code"))
    # Native edit paths and the exact absolute-path Codex patch shape both matter.
    tool_input = {"file_path": str(workspace / path)} if entrypoint == "hook-write" else {
        "input": f"*** Begin Patch\n*** Update File: {workspace / path}\n@@\n-old\n+new\n*** End Patch"
    }
    result = run_gate(state_dir, entrypoint, payload={"cwd": str(workspace), "tool_input": tool_input})
    assert result.returncode == expected, result.stderr
    status = run_gate(state_dir, "status", "--workspace", str(workspace), "--json")
    assert json.loads(status.stdout)["phase"] == "pending"


def test_context_document_patch_cannot_hide_a_source_edit(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Refactor the application code"))
    patch = "*** Begin Patch\n*** Update File: .planning/STATE.md\n@@\n-old\n+new\n*** Update File: src/example.ts\n@@\n-old\n+new\n*** End Patch"
    result = run_gate(state_dir, "hook-command", payload={"cwd": str(workspace), "tool_input": {"input": patch}})
    assert result.returncode == 2


@pytest.mark.parametrize("path", [".planning/STATE.md", "docs/triage.md", "packages/app/AGENTS.md"])
def test_context_only_release_and_reconciliation_exemptions(tmp_path: Path, path: str) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Refactor the application code"))
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan, ("src/example.ts",))
    prepared = run_gate(state_dir, "prepare", "--workspace", str(workspace), "--plan", str(plan), "--query", "Refactor the application example safely")
    assert prepared.returncode == 0, prepared.stderr
    document = workspace / path
    document.parent.mkdir(parents=True, exist_ok=True)
    document.write_text("Verified investigation findings.\n")
    payload = {"cwd": str(workspace), "tool_input": {"command": RELEASE_FIXTURE}}
    allowed = run_gate(state_dir, "hook-command", payload=payload)
    assert allowed.returncode == 0, allowed.stderr
    # Docs need no mention in the source impact map, but source is never exempt.
    (workspace / "src/example.ts").write_text("export const value = 2\n")
    blocked = run_gate(state_dir, "hook-command", payload=payload)
    assert blocked.returncode == 2, blocked.stderr
    reconciled = run_gate(state_dir, "reconcile", "--workspace", str(workspace))
    assert reconciled.returncode == 0, reconciled.stderr


@pytest.mark.parametrize("entrypoint", ["hook-write", "hook-command"])
@pytest.mark.parametrize("operation", ["Add", "Update"])
@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("Projects/Client/Planning/Telemetry — review.md", 0),
        ("Daily Notes/Follow-up.markdown", 0),
        ("Projects/Client/script.py", 2),
        ("Projects/Client/component.mdx", 2),
        (".obsidian/plugins/example/main.js", 2),
        (".obsidian/plugins/example/instructions.md", 2),
        (".agents/skills/example/instructions.md", 2),
        ("Projects/Client/SKILL.md", 2),
    ],
)
def test_obsidian_documents_are_exempt_without_exempting_runtime_files(
    tmp_path: Path, entrypoint: str, operation: str, path: str, expected: int
) -> None:
    workspace = tmp_path / "Obsidian Vault"
    (workspace / ".obsidian").mkdir(parents=True)
    target = workspace / path
    if operation == "Update":
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("old\n")
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Refactor the application code"))
    tool_input = {"file_path": str(target)} if entrypoint == "hook-write" else {
        "input": f"*** Begin Patch\n*** {operation} File: {target}\n+new\n*** End Patch"
    }
    result = run_gate(state_dir, entrypoint, payload={"cwd": str(workspace), "tool_input": tool_input})
    assert result.returncode == expected, result.stderr
    status = run_gate(state_dir, "status", "--workspace", str(workspace), "--json")
    assert json.loads(status.stdout)["phase"] == "pending"


@pytest.mark.parametrize("boundary", ["subfolder", "nested-vault", "git-dir", "git-file", "plugin", "symlink"])
def test_obsidian_detection_respects_workspace_and_repository_boundaries(
    tmp_path: Path, boundary: str
) -> None:
    workspace = tmp_path / "workspace"
    (workspace / ".obsidian").mkdir(parents=True)
    folder = workspace / "Projects" / "Client"
    folder.mkdir(parents=True)
    target = folder / "content.md"
    expected = 0
    if boundary == "subfolder":
        workspace = folder
    elif boundary == "nested-vault":
        workspace = tmp_path
    elif boundary == "git-dir":
        (folder / ".git").mkdir()
        expected = 2
    elif boundary == "git-file":
        (folder / ".git").write_text("gitdir: elsewhere\n")
        expected = 2
    elif boundary == "plugin":
        (folder / ".claude-plugin").mkdir()
        expected = 2
    elif boundary == "symlink":
        (folder / ".git").mkdir()
        target.write_text("runtime instructions\n")
        link = workspace / "Linked note.md"
        link.symlink_to(target)
        target = link
        expected = 2
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Refactor the application code"))
    result = run_gate(state_dir, "hook-write", payload={"cwd": str(workspace), "tool_input": {"file_path": str(target)}})
    assert result.returncode == expected, result.stderr


def test_obsidian_note_patch_cannot_hide_source(tmp_path: Path) -> None:
    workspace = tmp_path / "vault"
    (workspace / ".obsidian").mkdir(parents=True)
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Refactor the application code"))
    patch = "*** Begin Patch\n*** Add File: Projects/note.md\n+note\n*** Add File: Projects/script.py\n+print(1)\n*** End Patch"
    result = run_gate(state_dir, "hook-command", payload={"cwd": str(workspace), "tool_input": {"input": patch}})
    assert result.returncode == 2, result.stderr


def test_obsidian_only_release_and_reconciliation(tmp_path: Path) -> None:
    workspace = tmp_path / "vault"
    init_repo(workspace)
    (workspace / ".obsidian").mkdir()
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Refactor the application code"))
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan, ("src/example.ts",))
    prepared = run_gate(state_dir, "prepare", "--workspace", str(workspace), "--plan", str(plan), "--query", "Refactor the application example safely")
    assert prepared.returncode == 0, prepared.stderr
    note = workspace / "Projects/new note.md"
    note.parent.mkdir()
    note.write_text("A new document.\n")
    payload = {"cwd": str(workspace), "tool_input": {"command": RELEASE_FIXTURE}}
    assert run_gate(state_dir, "hook-command", payload=payload).returncode == 0
    (workspace / "src/example.ts").write_text("export const value = 2\n")
    assert run_gate(state_dir, "hook-command", payload=payload).returncode == 2
    reconciled = run_gate(state_dir, "reconcile", "--workspace", str(workspace))
    assert reconciled.returncode == 0, reconciled.stderr
    assert json.loads(reconciled.stdout)["reconciliation"]["unmapped_files"] == []


def prompt_payload(workspace: Path, prompt: str) -> dict:
    return {"prompt": prompt, "cwd": str(workspace), "hook_event_name": "UserPromptSubmit"}


def test_material_prompt_creates_pending_gate_but_review_prompt_does_not(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"

    review = run_gate(
        state_dir,
        "hook-prompt",
        payload=prompt_payload(workspace, "Review the current implementation and report findings"),
    )
    assert review.returncode == 0
    assert review.stdout == ""

    plan_only = run_gate(
        state_dir,
        "hook-prompt",
        payload=prompt_payload(workspace, "Create an implementation plan for refactoring the API"),
    )
    assert plan_only.returncode == 0
    assert plan_only.stdout == ""

    material = run_gate(
        state_dir,
        "hook-prompt",
        payload=prompt_payload(workspace, "Create a plan and then refactor the API implementation"),
    )
    assert material.returncode == 0
    assert "impact-map evidence is required" in material.stdout

    status = run_gate(state_dir, "status", "--workspace", str(workspace), "--json")
    assert json.loads(status.stdout)["phase"] == "pending"


@pytest.mark.parametrize(
    ("prompt", "should_gate"),
    [
        ("Simplify and consolidate this React component code", True),
        ("Deduplicate this repository function", True),
        ("Reduce complexity in this app code", True),
        ("Review this code for simplification opportunities and report findings", False),
        ("Simplify this component code, but do not edit anything", False),
        ("Simplify the fraction 12/18", False),
        ("Review this code and then simplify the implementation", True),
        ("Change the read-only field in this schema", True),
    ],
)
def test_simplify_prompts_respect_material_and_read_only_boundaries(
    tmp_path: Path, prompt: str, should_gate: bool
) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"

    result = run_gate(
        state_dir,
        "hook-prompt",
        payload=prompt_payload(workspace, prompt),
    )

    assert result.returncode == 0
    if should_gate:
        assert "impact-map evidence is required" in result.stdout
        status = run_gate(state_dir, "status", "--workspace", str(workspace), "--json")
        assert json.loads(status.stdout)["phase"] == "pending"
    else:
        assert result.stdout == ""
        status = run_gate(state_dir, "status", "--workspace", str(workspace), "--json")
        assert status.returncode == 0
        assert json.loads(status.stdout)["phase"] == "none"


def test_pending_gate_blocks_claude_write_and_codex_patch_but_allows_plan(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    run_gate(
        state_dir,
        "hook-prompt",
        payload=prompt_payload(workspace, "Refactor the application code"),
    )

    claude = run_gate(
        state_dir,
        "hook-write",
        payload={"cwd": str(workspace), "tool_input": {"file_path": str(workspace / "src/example.ts")}},
    )
    assert claude.returncode == 2
    assert "BLOCKED" in claude.stderr

    patch = "*** Begin Patch\n*** Update File: src/example.ts\n@@\n-old\n+new\n*** End Patch"
    codex = run_gate(
        state_dir,
        "hook-command",
        payload={"cwd": str(workspace), "tool_input": {"input": patch}},
    )
    assert codex.returncode == 2

    codex_orchestrated = run_gate(
        state_dir,
        "hook-command",
        payload={
            "cwd": str(workspace),
            "tool_input": {"input": f"const patch = `{patch}`; await tools.apply_patch(patch);"},
        },
    )
    assert codex_orchestrated.returncode == 2

    plan_write = run_gate(
        state_dir,
        "hook-write",
        payload={
            "cwd": str(workspace),
            "tool_input": {"file_path": str(workspace / ".claude/plans/refactor.md")},
        },
    )
    assert plan_write.returncode == 0


def test_pending_gate_auto_prepares_one_recent_complete_map_before_source_write(
    tmp_path: Path,
) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    pending = run_gate(
        state_dir,
        "hook-prompt",
        payload=prompt_payload(workspace, "Refactor the application code"),
    )
    preparation_id = re.search(r"Preparation ID: ([a-f0-9]{24})", pending.stdout)
    assert preparation_id
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan, ("src/example.ts",), preparation_id=preparation_id.group(1))

    result = run_gate(
        state_dir,
        "hook-write",
        payload={"cwd": str(workspace), "tool_input": {"file_path": str(workspace / "src/example.ts")}},
    )

    assert result.returncode == 0, result.stderr
    assert "Prepared the only complete impact map" in result.stdout
    status = run_gate(state_dir, "status", "--workspace", str(workspace), "--json")
    receipt = json.loads(status.stdout)
    assert receipt["phase"] == "implementation"
    assert Path(receipt["plan"]["path"]) == plan
    assert [event["phase"] for event in receipt["lifecycle"]["events"]] == [
        "pending",
        "prepared",
        "implementation",
    ]


def test_pending_gate_keeps_multiple_recent_maps_blocked(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    pending = run_gate(
        state_dir,
        "hook-prompt",
        payload=prompt_payload(workspace, "Refactor the application code"),
    )
    preparation_id = re.search(r"Preparation ID: ([a-f0-9]{24})", pending.stdout)
    assert preparation_id
    write_plan(workspace / ".claude/plans/first.md", preparation_id=preparation_id.group(1))
    write_plan(workspace / ".claude/plans/second.md", preparation_id=preparation_id.group(1))

    result = run_gate(
        state_dir,
        "hook-write",
        payload={"cwd": str(workspace), "tool_input": {"file_path": str(workspace / "src/example.ts")}},
    )

    assert result.returncode == 2
    assert "2 recent maps" in result.stderr
    status = run_gate(state_dir, "status", "--workspace", str(workspace), "--json")
    assert json.loads(status.stdout)["phase"] == "pending"


def test_pending_gate_does_not_auto_prepare_a_map_from_another_request(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    first = run_gate(
        state_dir,
        "hook-prompt",
        payload=prompt_payload(workspace, "Refactor the application code"),
    )
    first_id = re.search(r"Preparation ID: ([a-f0-9]{24})", first.stdout)
    assert first_id
    plan = workspace / ".claude/plans/old.md"
    write_plan(plan, preparation_id=first_id.group(1))
    os.utime(plan, (0, 0))

    second = run_gate(
        state_dir,
        "hook-prompt",
        payload=prompt_payload(workspace, "Fix the application route"),
    )
    second_id = re.search(r"Preparation ID: ([a-f0-9]{24})", second.stdout)
    assert second_id and second_id.group(1) != first_id.group(1)
    result = run_gate(
        state_dir,
        "hook-write",
        payload={"cwd": str(workspace), "tool_input": {"file_path": str(workspace / "src/example.ts")}},
    )

    assert result.returncode == 2
    assert "no recent complete map matching the active Preparation ID" in result.stderr


def test_pending_gate_does_not_auto_prepare_an_incomplete_map(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    pending = run_gate(
        state_dir,
        "hook-prompt",
        payload=prompt_payload(workspace, "Refactor the application code"),
    )
    preparation_id = re.search(r"Preparation ID: ([a-f0-9]{24})", pending.stdout)
    assert preparation_id
    plan = workspace / ".claude/plans/incomplete.md"
    plan.parent.mkdir(parents=True)
    plan.write_text(
        f"Preparation ID: {preparation_id.group(1)}\n"
        "Discovery query: `Refactor the application example safely`\n"
        "This map lacks the required sections.\n"
    )

    result = run_gate(
        state_dir,
        "hook-write",
        payload={"cwd": str(workspace), "tool_input": {"file_path": str(workspace / "src/example.ts")}},
    )

    assert result.returncode == 2
    assert "no recent complete map matching the active Preparation ID" in result.stderr


def test_prepare_requires_complete_plan_and_records_registry_fallback(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    plan = workspace / ".claude/plans/refactor.md"
    plan.parent.mkdir(parents=True)
    plan.write_text("# incomplete\n")
    (workspace / "COMPONENT_REGISTRY.md").write_text("# Registry\n- ExampleWidget\n")

    bad = run_gate(
        state_dir,
        "prepare",
        "--workspace",
        str(workspace),
        "--plan",
        str(plan),
        "--query",
        "example widget refactor",
    )
    assert bad.returncode == 2
    assert "missing required section" in bad.stderr

    write_plan(plan, ("src/example.ts",))
    good = run_gate(
        state_dir,
        "prepare",
        "--workspace",
        str(workspace),
        "--plan",
        str(plan),
        "--query",
        "example widget refactor",
    )
    assert good.returncode == 0, good.stderr
    receipt = json.loads(good.stdout)
    assert receipt["phase"] == "prepared"
    # refactor_gate resolves rg via shutil.which, so the fallback mode depends on whether an
    # rg BINARY exists (a shell function/alias is invisible to which). Assert the exact mode
    # this environment should produce rather than assuming ripgrep is installed.
    expected_mode = "rg-fallback" if shutil.which("rg") else "python-fallback"
    assert receipt["repositories"][0]["structural_evidence"]["mode"] == expected_mode
    assert receipt["registries"][0]["path"].endswith("COMPONENT_REGISTRY.md")


def test_prepare_discovers_nested_repos_and_uses_existing_codegraph(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    backend = workspace / "backend"
    frontend = workspace / "frontend"
    init_repo(backend)
    init_repo(frontend)
    (backend / ".codegraph").mkdir()
    (frontend / ".codegraph").mkdir()
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan, ("backend/src/example.ts", "frontend/src/example.ts"))
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    codegraph = fake_bin / "codegraph"
    codegraph.write_text(
        "#!/bin/sh\n"
        "case \"$1\" in\n"
        "  status) echo 'Index is up to date' ;;\n"
        "  explore) echo 'symbol callers tests' ;;\n"
        "  sync) echo 'Index synchronized' ;;\n"
        "esac\n"
    )
    codegraph.chmod(0o755)

    result = run_gate(
        tmp_path / "state",
        "prepare",
        "--workspace",
        str(workspace),
        "--plan",
        str(plan),
        "--query",
        "example refactor callers tests",
        extra_env={"PATH": f"{fake_bin}:{os.environ['PATH']}"},
    )
    assert result.returncode == 0, result.stderr
    receipt = json.loads(result.stdout)
    assert len(receipt["repositories"]) == 2
    assert {item["structural_evidence"]["mode"] for item in receipt["repositories"]} == {
        "codegraph"
    }


def test_prepare_synchronizes_a_stale_existing_codegraph_without_initializing(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    (workspace / ".codegraph").mkdir()
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan, ("src/example.ts",))
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    marker = tmp_path / "synced"
    codegraph = fake_bin / "codegraph"
    codegraph.write_text(
        "#!/bin/sh\n"
        "if [ \"$1\" = status ]; then\n"
        "  if [ -f \"$FAKE_CODEGRAPH_MARKER\" ]; then echo 'Index is up to date'; else echo 'Index is stale'; fi\n"
        "elif [ \"$1\" = sync ]; then touch \"$FAKE_CODEGRAPH_MARKER\"; echo 'Index synchronized'\n"
        "elif [ \"$1\" = explore ]; then echo 'symbol callers tests'\n"
        "fi\n"
    )
    codegraph.chmod(0o755)
    result = run_gate(
        tmp_path / "state",
        "prepare",
        "--workspace",
        str(workspace),
        "--plan",
        str(plan),
        "--query",
        "example callers tests",
        extra_env={
            "PATH": f"{fake_bin}:{os.environ['PATH']}",
            "FAKE_CODEGRAPH_MARKER": str(marker),
        },
    )
    assert result.returncode == 0, result.stderr
    evidence = json.loads(result.stdout)["repositories"][0]["structural_evidence"]
    assert evidence["mode"] == "codegraph"
    assert marker.is_file()


def test_plan_hash_change_relocks_source_writes(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan, ("src/example.ts",))
    prepared = run_gate(
        state_dir,
        "prepare",
        "--workspace",
        str(workspace),
        "--plan",
        str(plan),
        "--query",
        "example refactor",
    )
    assert prepared.returncode == 0
    plan.write_text(plan.read_text() + "\n- New scope.\n")

    result = run_gate(
        state_dir,
        "hook-write",
        payload={"cwd": str(workspace), "tool_input": {"file_path": str(workspace / "src/example.ts")}},
    )
    assert result.returncode == 2
    assert "impact map changed" in result.stderr


def test_reprepare_after_map_change_preserves_original_git_baseline(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan, ("src/example.ts",))
    assert run_gate(
        state_dir,
        "prepare",
        "--workspace",
        str(workspace),
        "--plan",
        str(plan),
        "--query",
        "example refactor",
    ).returncode == 0

    (workspace / "src/example.ts").write_text("export const value = 2\n")
    plan.write_text(plan.read_text() + "\n- Expanded acceptance evidence.\n")

    prepared_again = run_gate(
        state_dir,
        "prepare",
        "--workspace",
        str(workspace),
        "--plan",
        str(plan),
        "--query",
        "example refactor",
    )
    assert prepared_again.returncode == 0, prepared_again.stderr
    receipt = json.loads(prepared_again.stdout)
    assert "src/example.ts" not in receipt["repositories"][0]["dirty"]

    reconciled = run_gate(state_dir, "reconcile", "--workspace", str(workspace))
    assert reconciled.returncode == 0, reconciled.stderr
    assert "src/example.ts" in json.loads(reconciled.stdout)["reconciliation"]["changed_files"]


def test_reconcile_requires_actual_changed_files_in_map_and_unblocks_commit(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan, ("src/example.ts",))
    assert run_gate(
        state_dir,
        "prepare",
        "--workspace",
        str(workspace),
        "--plan",
        str(plan),
        "--query",
        "example refactor",
    ).returncode == 0

    write_hook = run_gate(
        state_dir,
        "hook-write",
        payload={"cwd": str(workspace), "tool_input": {"file_path": str(workspace / "src/example.ts")}},
    )
    assert write_hook.returncode == 0
    (workspace / "src/example.ts").write_text("export const value = 2\n")

    blocked = run_gate(
        state_dir,
        "hook-command",
        payload={"cwd": str(workspace), "tool_input": {"cmd": "git commit -am refactor"}},
    )
    assert blocked.returncode == 2

    reconciled = run_gate(state_dir, "reconcile", "--workspace", str(workspace))
    assert reconciled.returncode == 0, reconciled.stderr
    assert json.loads(reconciled.stdout)["reconciliation"]["verdict"] == "IN_SYNC_WITH_EXCEPTIONS"

    allowed = run_gate(
        state_dir,
        "hook-command",
        payload={"cwd": str(workspace), "tool_input": {"command": "git commit -am refactor"}},
    )
    assert allowed.returncode == 0


def test_reconcile_rejects_an_unmapped_changed_file(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan, ("src/example.ts",))
    assert run_gate(
        state_dir,
        "prepare",
        "--workspace",
        str(workspace),
        "--plan",
        str(plan),
        "--query",
        "example refactor",
    ).returncode == 0
    (workspace / "src/unmapped.ts").write_text("export const missed = true\n")

    result = run_gate(state_dir, "reconcile", "--workspace", str(workspace))
    assert result.returncode == 2
    assert "src/unmapped.ts" in result.stderr


def test_stop_closes_reconciled_receipt_without_contaminating_the_next_task(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan, ("src/example.ts",))
    assert run_gate(
        state_dir,
        "prepare",
        "--workspace",
        str(workspace),
        "--plan",
        str(plan),
        "--query",
        "example refactor",
    ).returncode == 0
    assert run_gate(
        state_dir,
        "hook-write",
        payload={"cwd": str(workspace), "tool_input": {"file_path": str(workspace / "src/example.ts")}},
    ).returncode == 0
    (workspace / "src/example.ts").write_text("export const value = 2\n")
    assert run_gate(state_dir, "reconcile", "--workspace", str(workspace)).returncode == 0

    stopped = run_gate(
        state_dir,
        "hook-stop",
        payload={"cwd": str(workspace), "hook_event_name": "Stop"},
    )
    assert stopped.returncode == 0
    status = run_gate(state_dir, "status", "--workspace", str(workspace), "--json")
    assert json.loads(status.stdout)["phase"] == "completed"

    unrelated_write = run_gate(
        state_dir,
        "hook-write",
        payload={"cwd": str(workspace), "tool_input": {"file_path": str(workspace / "src/unrelated.ts")}},
    )
    assert unrelated_write.returncode == 0
    status = run_gate(state_dir, "status", "--workspace", str(workspace), "--json")
    assert json.loads(status.stdout)["phase"] == "completed"

    next_refactor = run_gate(
        state_dir,
        "hook-prompt",
        payload=prompt_payload(workspace, "Refactor the application code again"),
    )
    assert next_refactor.returncode == 0
    status = run_gate(state_dir, "status", "--workspace", str(workspace), "--json")
    assert json.loads(status.stdout)["phase"] == "pending"


def test_unchanged_preexisting_dirty_file_is_not_charged_to_refactor(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    (workspace / "src/preexisting.ts").write_text("export const userWork = true\n")
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan, ("src/example.ts",))
    state_dir = tmp_path / "state"
    assert run_gate(
        state_dir,
        "prepare",
        "--workspace",
        str(workspace),
        "--plan",
        str(plan),
        "--query",
        "example refactor",
    ).returncode == 0
    (workspace / "src/example.ts").write_text("export const value = 3\n")

    result = run_gate(state_dir, "reconcile", "--workspace", str(workspace))
    assert result.returncode == 0, result.stderr
    changed = json.loads(result.stdout)["reconciliation"]["changed_files"]
    assert "src/example.ts" in changed
    assert "src/preexisting.ts" not in changed


def test_dismiss_and_environment_bypass_prevent_lockout(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    run_gate(
        state_dir,
        "hook-prompt",
        payload=prompt_payload(workspace, "Refactor the application code"),
    )
    dismissed = run_gate(
        state_dir,
        "dismiss",
        "--workspace",
        str(workspace),
        "--reason",
        "False positive: documentation-only task",
    )
    assert dismissed.returncode == 0
    assert run_gate(
        state_dir,
        "hook-write",
        payload={"cwd": str(workspace), "tool_input": {"file_path": str(workspace / "src/example.ts")}},
    ).returncode == 0

    bypassed = run_gate(
        state_dir,
        "hook-write",
        payload={"cwd": str(workspace), "tool_input": {"file_path": str(workspace / "src/example.ts")}},
        extra_env={"RHIZE_REFACTOR_GATE": "off"},
    )
    assert bypassed.returncode == 0


@pytest.mark.parametrize("command", ["hook-prompt", "hook-write", "hook-command", "hook-stop"])
def test_hook_modes_fail_open_on_malformed_json_without_state(tmp_path: Path, command: str) -> None:
    result = run_gate(tmp_path / "state", command, payload="not json{{{")
    assert result.returncode == 0


def test_malformed_write_payload_fails_closed_when_workspace_is_pending(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    run_gate(
        state_dir,
        "hook-prompt",
        payload=prompt_payload(workspace, "Refactor the application code"),
    )
    result = run_gate(
        state_dir,
        "hook-write",
        payload="not json{{{",
        extra_env={"CLAUDE_PROJECT_DIR": str(workspace)},
    )
    assert result.returncode == 2
    assert "malformed write payload" in result.stderr


# --- filesystem-root arming ------------------------------------------------------------
# Regression cluster for 2026-09-09: a Projectless context (no repo cwd) armed a `pending`
# receipt at "/". Because find_state_for_path falls back to a longest-prefix containment
# scan, that receipt matched every path on the machine - blocking release commands in
# unrelated repositories, and (via hook_stop on phase "implementation") blocking turn end
# for every session, which is how a scheduled routine could hang mid-run.


def test_material_prompt_at_filesystem_root_arms_nothing(tmp_path: Path) -> None:
    state_dir = tmp_path / "state"
    state_dir.mkdir()

    result = run_gate(
        state_dir,
        "hook-prompt",
        payload={
            # Exactly the prompt the sibling test proves IS material, so this asserts the
            # root guard specifically and not merely that the prompt was uninteresting.
            "prompt": "Create a plan and then refactor the API implementation",
            "cwd": "/",
            "hook_event_name": "UserPromptSubmit",
        },
    )

    assert result.returncode == 0, result.stderr
    assert list(state_dir.glob("*.json")) == []


def test_stale_root_receipt_never_blocks_a_release_elsewhere(tmp_path: Path) -> None:
    state_dir = tmp_path / "state"
    state_dir.mkdir()
    # Hand-write the exact artifact the old version produced.
    root_state = {
        "schema_version": 1,
        "workspace": "/",
        "phase": "pending",
        "created_at": "2026-09-09T12:45:42Z",
        "prompt": "Generate 0 to 3 hyperpersonalized suggestions in this Projectless task",
    }
    (state_dir / "root-8a5edab282632443219e.json").write_text(json.dumps(root_state))

    outside = tmp_path / "not-a-repo"
    outside.mkdir()

    result = run_gate(
        state_dir,
        "hook-command",
        payload={
            "tool_name": "Bash",
            "tool_input": {"command": RELEASE_FIXTURE},
            "cwd": str(outside),
        },
    )

    assert result.returncode == 0, result.stderr
    assert "BLOCKED" not in result.stderr


def test_stale_root_receipt_stays_visible_to_operators(tmp_path: Path) -> None:
    state_dir = tmp_path / "state"
    state_dir.mkdir()
    (state_dir / "root-8a5edab282632443219e.json").write_text(
        json.dumps({"schema_version": 1, "workspace": "/", "phase": "pending"})
    )

    # The guard lives in the containment scan, not in read_state, so a direct lookup of the
    # root workspace must still report it - otherwise nobody could find or clear the file.
    result = run_gate(state_dir, "status", "--workspace", "/")

    assert result.returncode == 0, result.stderr
    assert "pending" in result.stdout


def test_prepare_at_filesystem_root_is_a_warning_not_a_failure(tmp_path: Path) -> None:
    state_dir = tmp_path / "state"
    state_dir.mkdir()
    plan = tmp_path / "plan.md"
    write_plan(plan)

    result = run_gate(state_dir, "prepare", "--workspace", "/", "--plan", str(plan), "--query", "q")

    # Exit 0 on purpose: a nonzero exit here would be a NEW failure mode in automation that
    # cannot ask a human, which is strictly worse than doing nothing.
    assert result.returncode == 0, result.stderr
    assert "SKIPPED" in result.stderr
    assert list(state_dir.glob("*.json")) == []


# --- Command-derived workspace resolution (cd / git -C / --git-dir / --work-tree) -----------
#
# Regression coverage for: a session whose payload cwd is repo A running
# `cd /path/to/repoB && git commit ...` (no `git -C`) must be judged against repo B's own
# receipt, not repo A's — mirroring the `git -C` support that already existed. Each test below
# arms repo A with a hard-blocking `implementation`-phase receipt (any release command judged
# against repo A must return 2) so a returncode of 0 can only mean the gate correctly resolved
# the command to a *different*, unblocked repo.


def arm_implementation_receipt(state_dir: Path, workspace: Path) -> None:
    """Prepare `workspace`, then trigger a gated source write so its receipt lands in the
    `implementation` phase — the phase that unconditionally blocks commit/push/merge with no
    config/planning exemption, making it an unambiguous blocking signal for these tests."""
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan, ("src/example.ts",))
    assert run_gate(
        state_dir, "prepare", "--workspace", str(workspace), "--plan", str(plan), "--query", "example refactor"
    ).returncode == 0
    write_hook = run_gate(
        state_dir,
        "hook-write",
        payload={"cwd": str(workspace), "tool_input": {"file_path": str(workspace / "src/example.ts")}},
    )
    assert write_hook.returncode == 0
    (workspace / "src/example.ts").write_text("export const value = 2\n")
    status = run_gate(state_dir, "status", "--workspace", str(workspace), "--json")
    assert json.loads(status.stdout)["phase"] == "implementation"


def test_cd_prefixed_release_is_judged_against_target_repo_not_cwd(tmp_path: Path) -> None:
    repo_a = tmp_path / "repoA"
    repo_b = tmp_path / "repoB"
    init_repo(repo_a)
    init_repo(repo_b)
    state_dir = tmp_path / "state"
    arm_implementation_receipt(state_dir, repo_a)

    # Sanity: committing against cwd (repo A) directly is genuinely blocked.
    direct = run_gate(
        state_dir, "hook-command", payload={"cwd": str(repo_a), "tool_input": {"command": "git commit -am x"}}
    )
    assert direct.returncode == 2, direct.stderr

    # A leading `cd <repoB> &&` must be judged against repo B's (clean, receipt-free) state.
    redirected = run_gate(
        state_dir,
        "hook-command",
        payload={"cwd": str(repo_a), "tool_input": {"command": f"cd {repo_b} && git commit -am x"}},
    )
    assert redirected.returncode == 0, redirected.stderr

    # A `cd <repoB>;` (semicolon separator) form resolves the same way.
    redirected_semicolon = run_gate(
        state_dir,
        "hook-command",
        payload={"cwd": str(repo_a), "tool_input": {"command": f"cd {repo_b}; git commit -am x"}},
    )
    assert redirected_semicolon.returncode == 0, redirected_semicolon.stderr


def test_git_dash_c_release_is_judged_against_target_repo_not_cwd(tmp_path: Path) -> None:
    repo_a = tmp_path / "repoA"
    repo_b = tmp_path / "repoB"
    init_repo(repo_a)
    init_repo(repo_b)
    state_dir = tmp_path / "state"
    arm_implementation_receipt(state_dir, repo_a)

    result = run_gate(
        state_dir,
        "hook-command",
        payload={"cwd": str(repo_a), "tool_input": {"command": f"git -C {repo_b} commit -am x"}},
    )
    assert result.returncode == 0, result.stderr


def test_git_dir_and_work_tree_flags_are_judged_against_target_repo(tmp_path: Path) -> None:
    repo_a = tmp_path / "repoA"
    repo_b = tmp_path / "repoB"
    init_repo(repo_a)
    init_repo(repo_b)
    state_dir = tmp_path / "state"
    arm_implementation_receipt(state_dir, repo_a)

    work_tree = run_gate(
        state_dir,
        "hook-command",
        payload={
            "cwd": str(repo_a),
            "tool_input": {"command": f"git --work-tree={repo_b} --git-dir={repo_b}/.git commit -am x"},
        },
    )
    assert work_tree.returncode == 0, work_tree.stderr

    git_dir_only = run_gate(
        state_dir,
        "hook-command",
        payload={"cwd": str(repo_a), "tool_input": {"command": f"git --git-dir={repo_b}/.git commit -am x"}},
    )
    assert git_dir_only.returncode == 0, git_dir_only.stderr


def test_relative_cd_resolves_against_payload_cwd(tmp_path: Path) -> None:
    repo_a = tmp_path / "repoA"
    repo_b = tmp_path / "repoB"
    init_repo(repo_a)
    init_repo(repo_b)
    state_dir = tmp_path / "state"
    arm_implementation_receipt(state_dir, repo_a)

    result = run_gate(
        state_dir,
        "hook-command",
        payload={"cwd": str(repo_a), "tool_input": {"command": "cd ../repoB && git commit -am x"}},
    )
    assert result.returncode == 0, result.stderr


def test_ambiguous_multi_cd_stays_cwd_based(tmp_path: Path) -> None:
    repo_a = tmp_path / "repoA"
    repo_b = tmp_path / "repoB"
    repo_c = tmp_path / "repoC"
    init_repo(repo_a)
    init_repo(repo_b)
    init_repo(repo_c)
    state_dir = tmp_path / "state"
    arm_implementation_receipt(state_dir, repo_a)

    # Two different leading `cd` targets before the git verb: today's cwd-based behavior
    # must be kept rather than guessing which target was meant, so this still resolves to
    # repo A (which is blocked) instead of either repo B or repo C (both clean).
    chained = run_gate(
        state_dir,
        "hook-command",
        payload={
            "cwd": str(repo_a),
            "tool_input": {"command": f"cd {repo_b} && cd {repo_c} && git commit -am x"},
        },
    )
    assert chained.returncode == 2, chained.stderr

    # A second `cd` separated by an intervening command is just as ambiguous as one
    # immediately chained onto the first — the git verb actually runs in repo C here, not
    # repo B, so naively taking the *first* `cd` would silently point the check at the
    # wrong repo instead of falling back to cwd.
    separated = run_gate(
        state_dir,
        "hook-command",
        payload={
            "cwd": str(repo_a),
            "tool_input": {"command": f"cd {repo_b} && npm test && cd {repo_c} && git commit -am x"},
        },
    )
    assert separated.returncode == 2, separated.stderr


@pytest.mark.parametrize("bogus_kind", ["nonexistent", "not-a-git-repo"])
def test_nonexistent_or_non_git_cd_target_falls_back_to_cwd(tmp_path: Path, bogus_kind: str) -> None:
    repo_a = tmp_path / "repoA"
    init_repo(repo_a)
    state_dir = tmp_path / "state"
    arm_implementation_receipt(state_dir, repo_a)

    if bogus_kind == "nonexistent":
        bogus = tmp_path / "does-not-exist"
    else:
        bogus = tmp_path / "plain-dir"
        bogus.mkdir()

    # The `cd` target does not resolve to a real Git repository, so the gate must fall back
    # to judging the command against cwd (repo A, which is blocked) rather than silently
    # allowing it because the bogus target has no receipt of its own.
    result = run_gate(
        state_dir,
        "hook-command",
        payload={"cwd": str(repo_a), "tool_input": {"command": f"cd {bogus} && git commit -am x"}},
    )
    assert result.returncode == 2, result.stderr


def test_subshell_and_pushd_cd_stay_cwd_based(tmp_path: Path) -> None:
    repo_a = tmp_path / "repoA"
    repo_b = tmp_path / "repoB"
    init_repo(repo_a)
    init_repo(repo_b)
    state_dir = tmp_path / "state"
    arm_implementation_receipt(state_dir, repo_a)

    subshell = run_gate(
        state_dir,
        "hook-command",
        payload={"cwd": str(repo_a), "tool_input": {"command": f"(cd {repo_b} && git commit -am x)"}},
    )
    assert subshell.returncode == 2, subshell.stderr

    pushd = run_gate(
        state_dir,
        "hook-command",
        payload={"cwd": str(repo_a), "tool_input": {"command": f"pushd {repo_b} && git commit -am x"}},
    )
    assert pushd.returncode == 2, pushd.stderr

    variable = run_gate(
        state_dir,
        "hook-command",
        payload={"cwd": str(repo_a), "tool_input": {"command": "cd $REPO && git commit -am x"}},
    )
    assert variable.returncode == 2, variable.stderr


def test_apply_patch_source_write_resolves_cd_prefixed_target_repo(tmp_path: Path) -> None:
    """The same command-derived resolution applies to the patch-carried source-write check
    (Codex `functions.exec`/apply_patch text arriving through `hook-command`), not just the
    release-command block."""
    repo_a = tmp_path / "repoA"
    repo_b = tmp_path / "repoB"
    init_repo(repo_a)
    init_repo(repo_b)
    state_dir = tmp_path / "state"
    # repo B is pending (material prompt seen, no map prepared yet), so a gated source write
    # routed there must be blocked; repo A (cwd) has no receipt at all, so if the write were
    # mis-attributed to cwd it would be wrongly allowed.
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(repo_b, "Refactor the application code"))
    patch = "*** Begin Patch\n*** Update File: src/example.ts\n@@\n-old\n+new\n*** End Patch"

    result = run_gate(
        state_dir,
        "hook-command",
        payload={"cwd": str(repo_a), "tool_input": {"command": f"cd {repo_b} && apply_patch <<'EOF'\n{patch}\nEOF"}},
    )
    assert result.returncode == 2, result.stderr


# --- Stop ownership ---------------------------------------------------------------------
# Regression for 2026-09-28: a read-only Q&A session in the same checkout was blocked at
# every Stop while a different session held the workspace in "implementation". The Stop
# block now applies only to sessions that performed a gated source write (the owners);
# write and release gates stay workspace-wide, and missing identity fails closed.


def _prepared_workspace(tmp_path: Path) -> tuple[Path, Path, Path]:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan, ("src/example.ts",))
    assert run_gate(
        state_dir, "prepare", "--workspace", str(workspace), "--plan", str(plan),
        "--query", "example refactor",
    ).returncode == 0
    return workspace, state_dir, plan


def _owned_write(state_dir: Path, workspace: Path, session_id: str) -> None:
    result = run_gate(
        state_dir,
        "hook-write",
        payload={
            "session_id": session_id,
            "cwd": str(workspace),
            "tool_input": {"file_path": str(workspace / "src/example.ts")},
        },
    )
    assert result.returncode == 0, result.stderr


def _stop(state_dir: Path, workspace: Path, session_id: str | None) -> subprocess.CompletedProcess[str]:
    payload: dict = {"cwd": str(workspace), "hook_event_name": "Stop"}
    if session_id is not None:
        payload["session_id"] = session_id
    return run_gate(state_dir, "hook-stop", payload=payload)


def _status(state_dir: Path, workspace: Path) -> dict:
    return json.loads(run_gate(state_dir, "status", "--workspace", str(workspace), "--json").stdout)


def test_stop_blocks_the_session_that_wrote(tmp_path: Path) -> None:
    workspace, state_dir, _plan = _prepared_workspace(tmp_path)
    _owned_write(state_dir, workspace, "writer-session")

    stopped = _stop(state_dir, workspace, "writer-session")

    assert stopped.returncode == 2
    assert "has not been reconciled" in stopped.stderr
    state = _status(state_dir, workspace)
    assert state["phase"] == "implementation"
    assert state["owner_sessions"] == ["writer-session"]


def test_stop_allows_a_read_only_session_in_the_same_workspace(tmp_path: Path) -> None:
    workspace, state_dir, _plan = _prepared_workspace(tmp_path)
    _owned_write(state_dir, workspace, "writer-session")

    stopped = _stop(state_dir, workspace, "reader-session")

    assert stopped.returncode == 0, stopped.stderr
    state = _status(state_dir, workspace)
    assert state["phase"] == "implementation"
    assert state["owner_sessions"] == ["writer-session"]
    # The owner is still held to reconciliation.
    assert _stop(state_dir, workspace, "writer-session").returncode == 2


def test_stop_fails_closed_without_a_session_id(tmp_path: Path) -> None:
    workspace, state_dir, _plan = _prepared_workspace(tmp_path)
    _owned_write(state_dir, workspace, "writer-session")

    assert _stop(state_dir, workspace, None).returncode == 2
    assert _stop(state_dir, workspace, "").returncode == 2


def test_stop_fails_closed_when_no_owner_was_recorded(tmp_path: Path) -> None:
    workspace, state_dir, _plan = _prepared_workspace(tmp_path)
    # A source change made outside the write hooks reaches "implementation" only through an
    # OUT_OF_SYNC reconcile, which has no session identity to record.
    (workspace / "src/unmapped.ts").write_text("export const other = 1\n")
    assert run_gate(state_dir, "reconcile", "--workspace", str(workspace)).returncode == 2
    assert _status(state_dir, workspace)["phase"] == "implementation"

    assert _stop(state_dir, workspace, "any-session").returncode == 2


def test_every_writing_session_is_an_owner(tmp_path: Path) -> None:
    workspace, state_dir, _plan = _prepared_workspace(tmp_path)
    _owned_write(state_dir, workspace, "session-b")
    _owned_write(state_dir, workspace, "session-a")
    _owned_write(state_dir, workspace, "session-b")

    assert _status(state_dir, workspace)["owner_sessions"] == ["session-a", "session-b"]
    assert _stop(state_dir, workspace, "session-a").returncode == 2
    assert _stop(state_dir, workspace, "session-b").returncode == 2
    assert _stop(state_dir, workspace, "session-c").returncode == 0


def test_reprepare_during_implementation_keeps_owners(tmp_path: Path) -> None:
    workspace, state_dir, plan = _prepared_workspace(tmp_path)
    _owned_write(state_dir, workspace, "writer-session")
    write_plan(plan, ("src/example.ts", "src/extra.ts"))
    assert run_gate(
        state_dir, "prepare", "--workspace", str(workspace), "--plan", str(plan),
        "--query", "example refactor",
    ).returncode == 0

    assert _status(state_dir, workspace)["owner_sessions"] == ["writer-session"]


def test_non_owner_stop_does_not_relax_workspace_release_gate(tmp_path: Path) -> None:
    workspace, state_dir, _plan = _prepared_workspace(tmp_path)
    _owned_write(state_dir, workspace, "writer-session")
    (workspace / "src/example.ts").write_text("export const value = 2\n")
    assert _stop(state_dir, workspace, "reader-session").returncode == 0

    release = run_gate(
        state_dir,
        "hook-command",
        payload={
            "session_id": "reader-session",
            "cwd": str(workspace),
            "tool_input": {"command": RELEASE_FIXTURE},
        },
    )

    assert release.returncode == 2
    assert "reconciled refactor-evidence receipt" in release.stderr


# --- Shell writes while pending (2026-10-16: an executor edited six source files through Bash
# heredocs, `sed -i` and redirects before any map existed; only the commit was caught). ---

SHELL_PATCH = """diff --git a/src/example.ts b/src/example.ts
--- a/src/example.ts
+++ b/src/example.ts
@@ -1 +1 @@
-export const value = 1
+export const value = 2
"""

SHELL_SOURCE_WRITES = [
    "python3 - <<'EOF'\np = 'src/example.ts'\nopen(p, 'w').write('export const value = 2\\n')\nEOF",
    "python3 -c \"open('src/example.ts', 'w').write('x')\"",
    "node -e \"require('fs').writeFileSync('src/example.ts', 'x')\"",
    "sed -i '' 's/1/2/' src/example.ts",
    "perl -pi -e 's/1/2/' src/example.ts",
    "echo 'export const value = 2' > src/example.ts",
    "cat <<'EOF' > src/created.ts\nexport const created = true\nEOF",
    "printf x | tee -a src/example.ts",
    "cp /etc/hosts src/example.ts",
    "cd src && echo x >> example.ts",
    "git apply fix.patch",
    "rtk sed -i '' 's/1/2/' src/example.ts",
    "rtk proxy python3 -c \"open('src/example.ts', 'w').write('x')\"",
    "FOO=1 rtk proxy tee src/example.ts < /dev/null",
    # Verifier follow-ups: comments, `#` inside a word, ANSI-C quotes, runner prefixes, loops.
    "npm test # run tests first\nsed -i '' 's/1/2/' src/example.ts",
    "curl -s https://example.test/#frag > src/example.ts",
    "echo $'it\\'s' && sed -i '' 's/1/2/' src/example.ts",
    "uv run python -c \"open('src/example.ts', 'w')\"",
    "python3 - <<'EOF'\nfor p in ['src/example.ts']:\n    Path(p).write_text('x')\nEOF",
    "echo x > src/my\\ file.ts",
]


def _isolated_repo(workspace: Path) -> None:
    init_repo(workspace)
    # The gate shells out to git itself; keep the user's global excludes out of the fixture.
    git(workspace, "config", "core.excludesFile", "/dev/null")
    (workspace / ".gitignore").write_text("dist/\n")
    (workspace / "fix.patch").write_text(SHELL_PATCH)
    git(workspace, "add", ".gitignore", "fix.patch")
    git(workspace, "commit", "-qm", "ignore build output; patch fixture")


def _shell(state_dir: Path, workspace: Path, command: str, mode: str = "hook-command"):
    return run_gate(
        state_dir,
        mode,
        payload={"session_id": "executor", "cwd": str(workspace), "tool_input": {"command": command}},
    )


@pytest.mark.parametrize("command", SHELL_SOURCE_WRITES)
def test_pending_gate_blocks_shell_writes_to_source(tmp_path: Path, command: str) -> None:
    workspace = tmp_path / "workspace"
    _isolated_repo(workspace)
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Refactor the application code"))

    blocked = _shell(state_dir, workspace, command)

    assert blocked.returncode == 2, blocked.stderr
    assert "source edits require a prepared refactor-evidence receipt" in blocked.stderr
    assert "prepare --workspace" in blocked.stderr
    assert "src/" in blocked.stderr
    assert _status(state_dir, workspace)["phase"] == "pending"


@pytest.mark.parametrize("command", SHELL_SOURCE_WRITES)
def test_prepared_gate_allows_shell_writes_and_records_the_owner(tmp_path: Path, command: str) -> None:
    workspace = tmp_path / "workspace"
    _isolated_repo(workspace)
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Refactor the application code"))
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan, ("src/example.ts", "src/created.ts"))
    assert run_gate(
        state_dir, "prepare", "--workspace", str(workspace), "--plan", str(plan),
        "--query", "Refactor the application example safely",
    ).returncode == 0

    allowed = _shell(state_dir, workspace, command)

    assert allowed.returncode == 0, allowed.stderr
    receipt = _status(state_dir, workspace)
    assert receipt["phase"] == "implementation"
    assert receipt["owner_sessions"] == ["executor"]


@pytest.mark.parametrize(
    "command",
    [
        "cat src/example.ts",
        "grep -n value src/example.ts",
        "rtk grep -n value src",
        "git diff -- src/example.ts",
        "rtk git diff",
        "python3 -m pytest -q 2>&1 | tail -5",
        "npm run build > /dev/null 2>&1",
        "python3 -c \"print(open('src/example.ts').read())\"",
        "sed -n 1p src/example.ts",
        "git apply --check fix.patch",
        "echo 'a > b.ts' | cat",
        "echo x > dist/out.js",
        "echo x > build.log",
        "echo notes > docs/notes.md",
        "cat <<'EOF' > .claude/plans/next.md\n# plan > src/example.ts\nEOF",
        "python3 - <<'EOF'\nimport json\njson.dump({}, open('/tmp/out.json', 'w'))\nEOF",
        "cp src/example.ts {scratch}/copy.ts",
        "echo x > {scratch}/out.ts",
        # Quoted or escaped operators are arguments, not redirects.
        "grep -c '>' src/example.ts",
        "rg -n \">>\" src/example.ts",
        "echo 'x' \\> src/example.ts",
        "perl -Ilib src/example.ts",
        # A variable write target no longer charges every file the snippet reads.
        "python3 -c \"import sys; d = open('src/example.ts').read(); open(sys.argv[1], 'w').write(d)\" /tmp/x",
        "python3 - <<'EOF'\nimport os, tempfile\nout = os.path.join(tempfile.gettempdir(), 'probe.py')\nopen(out, 'w').write('x')\nEOF",
        "python3 - <<'EOF'\nf = 'src/example.ts'\ndata = open(f).read()\nf = '/tmp/out.ts'\nopen(f, 'w').write(data)\nEOF",
        "echo ok 2>&1 | tee test-output.log",
    ],
)
def test_pending_gate_allows_read_only_and_non_source_shell_commands(tmp_path: Path, command: str) -> None:
    workspace = tmp_path / "workspace"
    _isolated_repo(workspace)
    (workspace / "dist").mkdir()
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Refactor the application code"))

    result = _shell(state_dir, workspace, command.replace("{scratch}", str(scratch)))

    assert result.returncode == 0, result.stderr
    assert _status(state_dir, workspace)["phase"] == "pending"


@pytest.mark.parametrize(
    "interpreter",
    [sys.executable] + (["/usr/bin/python3"] if Path("/usr/bin/python3").exists() else []),
)
@pytest.mark.parametrize(
    "command",
    [
        "sed -i '' 's/1/2/' " + "a" * 3000 + ".ts",
        "echo x > " + "b" * 3000 + "/c.ts",
        "sed -i '' 's/1/2/' src/ex\x00ample.ts",
        "echo 'unterminated > src/example.ts",
        "python3 - <<'EOF'\nopen('src/example.ts', 'w')\n",
    ],
)
def test_shell_write_detection_never_crashes_the_hook(tmp_path: Path, interpreter: str, command: str) -> None:
    # Runs on every Bash call: Python 3.9 hosts raise ENAMETOOLONG/NUL errors that 3.14 swallows.
    workspace = tmp_path / "workspace"
    _isolated_repo(workspace)
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Refactor the application code"))
    env = {**os.environ, "RHIZE_REFACTOR_GATE_STATE_DIR": str(state_dir)}
    result = subprocess.run(
        [interpreter, str(SCRIPT), "hook-command"],
        input=json.dumps({"cwd": str(workspace), "tool_input": {"command": command}}),
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode in (0, 2), result.stderr
    assert "Traceback" not in result.stderr


def test_post_command_records_source_changed_while_pending_and_reconcile_requires_it(
    tmp_path: Path,
) -> None:
    workspace = tmp_path / "workspace"
    _isolated_repo(workspace)
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Refactor the application code"))
    # A write no static rule can see (a script, `bash -c`, `npm run codemod`) lands while pending.
    (workspace / "src/example.ts").write_text("export const value = 2\n")

    flagged = _shell(state_dir, workspace, "./scripts/codemod.sh", mode="hook-command-post")

    assert flagged.returncode == 2
    assert "src/example.ts" in flagged.stderr
    assert "prepare --workspace" in flagged.stderr
    assert _shell(state_dir, workspace, "true", mode="hook-command-post").returncode == 0  # once
    assert _status(state_dir, workspace)["unprepared_source_changes"] == ["src/example.ts"]

    # The arm-time baseline survives prepare, so a map that omits the file cannot reconcile.
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan)
    query = "Refactor the application example safely"
    assert run_gate(state_dir, "prepare", "--workspace", str(workspace), "--plan", str(plan), "--query", query).returncode == 0
    unmapped = run_gate(state_dir, "reconcile", "--workspace", str(workspace))
    assert unmapped.returncode == 2
    assert "src/example.ts" in unmapped.stderr

    write_plan(plan, ("src/example.ts",))
    assert run_gate(state_dir, "prepare", "--workspace", str(workspace), "--plan", str(plan), "--query", query).returncode == 0
    reconciled = run_gate(state_dir, "reconcile", "--workspace", str(workspace))
    assert reconciled.returncode == 0, reconciled.stderr


def test_rearmed_pending_receipt_still_requires_recorded_unprepared_changes(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    _isolated_repo(workspace)
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Refactor the application code"))
    (workspace / "src/example.ts").write_text("export const value = 2\n")
    assert _shell(state_dir, workspace, "./scripts/codemod.sh", mode="hook-command-post").returncode == 2

    # A new material prompt re-arms pending with a fresh baseline; the record carries over.
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Now fix the failing tests"))
    assert _status(state_dir, workspace)["unprepared_source_changes"] == ["src/example.ts"]
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan)
    assert run_gate(
        state_dir, "prepare", "--workspace", str(workspace), "--plan", str(plan),
        "--query", "Refactor the application example safely",
    ).returncode == 0
    unmapped = run_gate(state_dir, "reconcile", "--workspace", str(workspace))
    assert unmapped.returncode == 2
    assert "src/example.ts" in unmapped.stderr


def test_post_command_ignores_exempt_changes_and_non_pending_receipts(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    _isolated_repo(workspace)
    state_dir = tmp_path / "state"
    assert _shell(state_dir, workspace, "true", mode="hook-command-post").returncode == 0  # no receipt
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Refactor the application code"))
    (workspace / "docs").mkdir()
    (workspace / "docs/notes.md").write_text("findings\n")
    (workspace / "STATE.md").write_text("progress\n")
    # Logs, notes and other non-code untracked files are not source (same rule as pre-command).
    (workspace / "test-output.log").write_text("ok\n")
    (workspace / "notes.txt").write_text("x\n")
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan, ("src/example.ts",))
    assert _shell(state_dir, workspace, "true", mode="hook-command-post").returncode == 0
    assert "unprepared_source_changes" not in _status(state_dir, workspace)

    assert run_gate(
        state_dir, "prepare", "--workspace", str(workspace), "--plan", str(plan),
        "--query", "Refactor the application example safely",
    ).returncode == 0
    (workspace / "src/example.ts").write_text("export const value = 2\n")
    assert _shell(state_dir, workspace, "true", mode="hook-command-post").returncode == 0


@pytest.mark.parametrize("commit", [RELEASE_FIXTURE, "git -c user.name=z " + "commit -qam sneak"])
def test_post_command_sees_a_hidden_write_committed_in_the_same_command(tmp_path: Path, commit: str) -> None:
    workspace = tmp_path / "workspace"
    _isolated_repo(workspace)
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Refactor the application code"))
    commit_command = "bash -c 'echo x > src/example.ts' && " + commit

    # Someone else's commit arriving through a pull is not charged; the stored HEAD advances.
    (workspace / "src/other.ts").write_text("export const other = 1\n")
    git(workspace, "add", "src/other.ts")
    git(workspace, "commit", "-qm", "upstream work")
    assert _shell(state_dir, workspace, "git pull --ff-only", mode="hook-command-post").returncode == 0

    # The pre-command check saw a clean tree; the post check sees what the commit carried.
    (workspace / "src/example.ts").write_text("export const value = 9\n")
    git(workspace, "commit", "-qam", "sneak")
    flagged = _shell(state_dir, workspace, commit_command, mode="hook-command-post")

    assert flagged.returncode == 2
    assert _status(state_dir, workspace)["unprepared_source_changes"] == ["src/example.ts"]
    plan = workspace / ".claude/plans/refactor.md"
    write_plan(plan)
    assert run_gate(
        state_dir, "prepare", "--workspace", str(workspace), "--plan", str(plan),
        "--query", "Refactor the application example safely",
    ).returncode == 0
    unmapped = run_gate(state_dir, "reconcile", "--workspace", str(workspace))
    assert unmapped.returncode == 2
    assert "src/example.ts" in unmapped.stderr
    assert "src/other.ts" not in unmapped.stderr


def test_docs_only_commit_ignores_an_untracked_nested_worktree(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    _isolated_repo(workspace)
    git(workspace, "worktree", "add", "-q", ".claude/worktrees/agent", "-b", "agent")
    (workspace / ".claude/worktrees/agent/src/example.ts").write_text("agent work\n")
    # Control: the nested worktree really is visible to git as an untracked entry.
    assert "?? .claude/worktrees/agent/" in git(workspace, "status", "--porcelain", "--untracked-files=all")
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, "Fix the application bug"))
    (workspace / "STATE.md").write_text("progress\n")
    (workspace / "docs").mkdir()
    (workspace / "docs/m1-queue.md").write_text("queue\n")
    command = "git add STATE.md docs/m1-queue.md && " + RELEASE_FIXTURE

    allowed = _shell(state_dir, workspace, command)
    assert allowed.returncode == 0, allowed.stderr

    (workspace / "src/example.ts").write_text("export const value = 2\n")
    assert _shell(state_dir, workspace, command).returncode == 2


def test_prepare_accepts_a_map_in_the_primary_checkout_of_a_linked_worktree(tmp_path: Path) -> None:
    primary = tmp_path / "primary"
    init_repo(primary)
    worktree = tmp_path / "agent"
    git(primary, "worktree", "add", "-q", str(worktree), "-b", "agent")
    plan = primary / ".claude/plans/agent.md"
    write_plan(plan, ("src/example.ts",))
    elsewhere = tmp_path / "elsewhere.md"
    write_plan(elsewhere, ("src/example.ts",))
    state_dir = tmp_path / "state"

    def prepare(workspace: Path, map_path: Path) -> subprocess.CompletedProcess[str]:
        return run_gate(
            state_dir, "prepare", "--workspace", str(workspace), "--plan", str(map_path),
            "--query", "example refactor",
        )

    accepted = prepare(worktree, plan)
    assert accepted.returncode == 0, accepted.stderr
    assert _status(state_dir, worktree)["plan"]["path"] == str(plan.resolve())
    for workspace in (worktree, primary):
        rejected = prepare(workspace, elsewhere)
        assert rejected.returncode == 2
        assert "inside the workspace" in rejected.stderr


# --- Release classification: only a commit/push/merge that would actually run is a release.


def _gate_module():
    import importlib.util

    name = "refactor_gate_under_test"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, SCRIPT)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


# Every executable command is understood and none can run its arguments: not a release.
INERT_RELEASE_MENTIONS = [
    # quoted text handed to a command that only reads or prints it
    "grep -n 'git commit' README.md",
    'rg "git push" docs/ | head -5',
    'echo "run git commit when done"',
    "printf '%s\\n' 'git commit -m x' >> docs/howto.md",
    "git log --oneline --grep='git push' | head",
    "git -C \"$repo\" status && echo 'git commit next'",
    "if grep -q 'gh pr merge' notes.md; then echo found; fi",
    "bash -c 'echo \"git commit\"'",
    "echo \"\\$(git push)\" '`git push`'",
    # git subcommands the old text match confused with a merge
    "git merge-base main HEAD",
    # quoted heredoc: the body is literal
    "cat > notes.md <<'EOF'\nThen git commit and git push.\n$(git push)\nEOF",
    "cat <<\"EOF\" | tee plan.md\ngit push origin main\nEOF",
    "gh pr create --title x --body \"$(cat <<'EOF'\nAfter review, git merge main.\nEOF\n)\"",
    # unquoted heredoc with nothing to expand
    "cat > notes.md <<EOF\nThen git commit and git push.\nEOF",
    "cat <<-EOF > notes.md\n\tgit push\n\tEOF",
    # the local rewrite hook's forms of harmless commands
    "rtk git log --grep 'git commit'",
    "rtk grep -rn 'gh pr merge' docs",
    "rtk proxy git status && echo 'git push later'",
]

# A release really runs, or the command cannot be proven harmless: stays a release.
REAL_OR_UNPROVABLE_RELEASES = [
    # direct
    "git commit -m x",
    "git push",
    "git merge main",
    "gh pr merge 3 --squash",
    "git -C /r commit -m x",
    "cd r && git add . && git commit -m \"$(cat <<'EOF'\nmsg\nEOF\n)\"",
    "git\tcommit -m x",
    "git \\\n  commit -m x",
    "GIT COMMIT",
    # spellings the old text match missed
    "git -c user.name=x commit -m y",
    "git --no-pager push",
    "/usr/bin/git push",
    "\\git push",
    "g'i't commit",
    # hook-rewritten and wrapped
    "rtk git commit -m x",
    "rtk proxy git push",
    "rtk gh pr merge 3",
    "rtk test git commit -m x",
    "timeout 30 git push",
    "env FOO=1 git push",
    "command git push",
    # compound commands
    "(cd r; git merge x)",
    "{ git push; }",
    "if true; then git commit -m x; fi",
    "for r in a b; do git push; done",
    "while ! git push; do sleep 1; done",
    "case x in x) git push;; esac",
    "f() { git push; }; f",
    # substitutions, including inside double quotes and unquoted heredocs
    'echo "$(git commit -m x)"',
    "echo `git push`",
    'echo "`git push`"',
    "diff <(git push) f",
    "tee >(git push) < f",
    "echo ${x:-$(git push)}",
    "echo $((1 + $(git push)))",
    "cat <<EOF\n$(git push)\nEOF",
    "cat <<EOF\n`git commit -m x`\nEOF",
    "cat <<-EOF\n\t$(git push)\n\tEOF",
    "echo =(git push)",
    # shells and eval run their text
    "bash -c 'git commit -m x'",
    'sh -lc "git push"',
    "bash <<'EOF'\ngit push\nEOF",
    "bash -s <<EOF\ngit push\nEOF",
    "eval 'git push'",
    "echo 'git push' | sh",
    "echo $'git push' | bash",
    "bash -c \"$(cat <<'EOF'\ngit push\nEOF\n)\"",
    # interpreter bodies
    "python3 -c \"import subprocess; subprocess.run(['git','commit','-m','x'])\"",
    "python3 - <<'EOF'\nimport subprocess\nsubprocess.run(['git', '-C', repo, 'push'])\nEOF",
    "python3 -c 'import os; os.system(\"git push\")'",
    "node -e \"require('child_process').spawnSync('gh', ['pr', 'merge', '3'])\"",
    "python3 - <<'EOF'\nprint('git commit')\nEOF",
    # dynamic or indirect execution
    "x='git push'; $x",
    "x='git push'; eval \"$x\"",
    "echo 'git push' > x.sh; sh x.sh",
    "ssh host 'git push'",
    "xargs git commit < f",
    "find . -maxdepth 1 -exec git commit -m x \\;",
    "trap 'git push' EXIT",
    "claude -p 'git commit everything'",
    "./run.sh 'git push'",
    # git running a command taken from its arguments, environment or files
    "git rebase --exec 'git commit --amend' main",
    "git submodule foreach 'git push'",
    "git -c alias.x='!git push' x",
    "GIT_SSH_COMMAND='git push' git status",
    "PATH=/tmp/bin echo 'git push'",
    "cat > .git/hooks/post-checkout <<'EOF'\ngit push\nEOF\ngit checkout main",
    "cp 'git push.sh' .husky/pre-commit",
    # bypasses an independent review found in the first draft of the classifier
    "cat <<EOF\nEO\\\nF\ngit commit -m x\nEOF",
    "cat <<-EOF\n\tEO\\\nF\ngit commit -q --allow-empty -m x\nEOF",
    "cat <<:; echo $(true\ngit commit -q --allow-empty -m x\n:\n)\n:",
    'cat <<: ; echo "$(true\ngit commit -q --allow-empty -m x\n:\n)"\n:',
    "cat <<: <(true\ngit commit -q --allow-empty -m x\n:\n)\n:",
    "echo 'git commit -m x' | bash 3<<'EOF'\necho hi\nEOF",
    "printf -v 'a[$(git commit -m x)]' %s 1",
    "read 'a[$(git commit -m x)]' <<< 1",
    "test -v 'a[$(git commit -m x)]'",
    "[ -v 'a[$(git commit -m x)]' ]",
    "y='a[$(git commit -m x)]'; echo ${z[y]}",
    "z=abcdef; y='a[$(git commit -m x)]'; echo ${z:y}",
    "git grep --open='git commit -qam x #' foo",
    "printf 'git commit -m x\\n%.0s' $(seq 1 50000) | sort -S 64K --compress=sh",
    "X='git commit -m x' PERL5OPT='-M5;system($ENV{X})' shasum /dev/null",
    "mkdir -p /tmp/x/git && printf '[diff]\\n\\texternal = \"git commit -q -m x; true\"\\n' > /tmp/x/git/config && XDG_CONFIG_HOME=/tmp/x git diff",
    "mkdir -p /tmp/h && printf 'git commit -m x' > /tmp/h/c && HOME=/tmp/h git diff",
    "printf '#!/bin/sh\\n git commit -q -m x\\n' | sort -o .git/hooks/post-checkout && chmod +x .git/hooks/post-checkout && git checkout -q HEAD",
    "printf 'git commit -m x' > /tmp/r/config; git --git-dir=/tmp/r status",
    "printf 'git commit -m x\\n' | uniq - .git/hooks/post-checkout",
    # anything unterminated or commented fails closed
    'echo "unterminated git commit',
    "cat <<'EOF'\ngit push",
    "ls # git push",
]


@pytest.mark.parametrize("command", INERT_RELEASE_MENTIONS)
def test_text_that_only_mentions_a_release_is_not_a_release(command: str) -> None:
    gate = _gate_module()
    assert gate.release_verdict(command) == gate.INERT
    assert gate.is_release_command(command) is False


@pytest.mark.parametrize("command", REAL_OR_UNPROVABLE_RELEASES)
def test_real_or_unprovable_release_stays_a_release(command: str) -> None:
    gate = _gate_module()
    assert gate.release_verdict(command) != gate.INERT
    assert gate.is_release_command(command) is True


@pytest.mark.parametrize(
    "command",
    ["git status", "npm test", "python3 -m pytest -q", "./deploy.sh", "git stash push", "$cmd --flag", "ls 'unterminated"],
)
def test_commands_without_a_release_stay_unblocked(command: str) -> None:
    assert _gate_module().is_release_command(command) is False


def test_release_classifier_never_raises_on_odd_input() -> None:
    gate = _gate_module()
    for command in ["", "(((", "$(", "${", "`", "<<", "a <<EOF", "\\", "'", '"$(', "((" * 200, "x" * 200_000, "$(" * 50 + "git push"]:
        assert gate.release_verdict(command) in {gate.RELEASE, gate.INERT, gate.UNKNOWN}
    assert gate.is_release_command("$(" * 50 + "git push") is True


def test_release_text_matching_stays_fast_on_repeated_options() -> None:
    import time

    gate = _gate_module()
    started = time.monotonic()
    for filler in (" --a", " -C", " -c", " 'x',"):
        assert gate.is_release_command("git commit -m x # git" + filler * 3000) is True
        assert gate.is_release_command("git" + filler * 3000 + "; echo $((1)); git commit -m x") is True
        assert gate.is_release_command("python3 -c \"['git'," + filler * 3000 + "\"") is False
    assert time.monotonic() - started < 2


def test_open_receipt_blocks_real_releases_but_not_mentions(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    arm_implementation_receipt(state_dir, workspace)

    for command in (
        "grep -rn 'git commit' docs/",
        "cat > .claude/plans/notes.md <<'EOF'\nReconcile, then git commit and git push.\nEOF",
        "gh pr create --title x --body \"$(cat <<'EOF'\nMerge with gh pr merge after review.\nEOF\n)\"",
        "rtk git log --grep 'git push'",
    ):
        allowed = _shell(state_dir, workspace, command)
        assert allowed.returncode == 0, (command, allowed.stderr)

    for command in (
        "git commit -am x",
        "rtk git push",
        "cat <<EOF\n$(git push)\nEOF",
        "bash -c 'git commit -am x'",
        "python3 -c \"import subprocess; subprocess.run(['git', 'commit', '-am', 'x'])\"",
        "echo 'git push' | sh",
    ):
        blocked = _shell(state_dir, workspace, command)
        assert blocked.returncode == 2, command
        assert "requires a reconciled refactor-evidence receipt" in blocked.stderr


# --- Unattended runs: arming, ignored runtime output, fast-forward updates, dismissal ---


MATERIAL_PROMPT = "Implement the SEO fixes in the repository code"
AUTO_ARM_OFF = {"RHIZE_REFACTOR_GATE_AUTO_ARM": "off"}


def _phase(state_dir: Path, workspace: Path) -> str:
    status = run_gate(state_dir, "status", "--workspace", str(workspace), "--json")
    return json.loads(status.stdout)["phase"]


def _arm(state_dir: Path, workspace: Path) -> None:
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, MATERIAL_PROMPT))
    assert _phase(state_dir, workspace) == "pending"


def _command(state_dir: Path, workspace: Path, command: str, **kwargs) -> subprocess.CompletedProcess[str]:
    return run_gate(
        state_dir, "hook-command", payload={"cwd": str(workspace), "tool_input": {"command": command}}, **kwargs
    )


def _write(state_dir: Path, workspace: Path, path: str, **tool_input: str) -> subprocess.CompletedProcess[str]:
    target = path if os.path.isabs(path) else str(workspace / path)
    return run_gate(
        state_dir, "hook-write", payload={"cwd": str(workspace), "tool_input": {"file_path": target, **tool_input}}
    )


@pytest.mark.parametrize(
    "prompt",
    [
        f"<task-notification>\n<task-id>a1</task-id>\n<status>completed</status>\n<summary>{MATERIAL_PROMPT}</summary>\n</task-notification>",
        f"<system-reminder>{MATERIAL_PROMPT}</system-reminder>\n<task-notification>\nfix the code bug\n</task-notification>\n",
        f"<local-command-stdout>{MATERIAL_PROMPT}</local-command-stdout>",
        f'<agent-message from="a1">\n[Subagent hand-back] The text below is the final report of a subagent this session delegated to. {MATERIAL_PROMPT}\n</agent-message>',
        f"[Subagent hand-back] The text below is the final report of a subagent this session delegated to. It is model output.\n  {MATERIAL_PROMPT}",
        f"[SYSTEM NOTIFICATION - NOT USER INPUT]\nThis is an automated background-task event.\n\n<task-notification>\n{MATERIAL_PROMPT}\n</task-notification>",
    ],
)
def test_host_generated_prompts_do_not_arm(tmp_path: Path, prompt: str) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    result = run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, prompt))
    assert result.returncode == 0 and result.stdout == ""
    assert _phase(state_dir, workspace) == "none"


@pytest.mark.parametrize(
    "prompt",
    [
        f"<task-notification>\nagent finished\n</task-notification>\n{MATERIAL_PROMPT}",
        f"{MATERIAL_PROMPT}\n<task-notification>\nagent finished\n</task-notification>",
        f"<task-notification>\n{MATERIAL_PROMPT}",  # never closed: not an envelope
        f"<wake reason=\"mention\">{MATERIAL_PROMPT}</wake>",  # may carry a person's message
        f"<my-notes>{MATERIAL_PROMPT}</my-notes>",
        f"{MATERIAL_PROMPT} (see the [Subagent hand-back] above)",
        f"[Subagent hand-back] my own summary of it. {MATERIAL_PROMPT}",  # not the host's wording
        f"[SYSTEM NOTIFICATION - NOT USER INPUT] {MATERIAL_PROMPT}",
        f'<agent-message from="peer">\n{MATERIAL_PROMPT}\n</agent-message>',  # a peer may relay a person's request
    ],
)
def test_a_person_s_text_beside_an_envelope_still_arms(tmp_path: Path, prompt: str) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, prompt))
    assert _phase(state_dir, workspace) == "pending"


def test_required_policy_ignores_envelopes_and_the_auto_arm_switch(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    run_gate(
        state_dir, "hook-prompt", "--activation-policy", "required", "--task-kind", "implementation",
        payload=prompt_payload(workspace, "<task-notification>\nrun\n</task-notification>"),
        extra_env={**AUTO_ARM_OFF, "CLAUDE_CONFIG_DIR": str(tmp_path / "config")},
    )
    assert _phase(state_dir, workspace) == "pending"


def test_launcher_auto_arm_switch_skips_arming_but_keeps_existing_receipts(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    env = {**AUTO_ARM_OFF, "CLAUDE_CONFIG_DIR": str(tmp_path / "config")}
    result = run_gate(
        state_dir, "hook-prompt", payload=prompt_payload(workspace, MATERIAL_PROMPT), extra_env=env
    )
    assert result.returncode == 0 and result.stdout == ""
    assert _phase(state_dir, workspace) == "none"
    assert not list(state_dir.glob("*.json"))

    # A receipt armed by an attended session still gates the unattended one.
    _arm(state_dir, workspace)
    for entrypoint, tool_input in (
        ("hook-write", {"file_path": str(workspace / "src/example.ts")}),
        ("hook-command", {"command": "echo x > src/example.ts"}),
    ):
        blocked = run_gate(
            state_dir, entrypoint, payload={"cwd": str(workspace), "tool_input": tool_input}, extra_env=env
        )
        assert blocked.returncode == 2, entrypoint
    (workspace / "src/example.ts").write_text("export const value = 2\n")
    released = run_gate(
        state_dir, "hook-command",
        payload={"cwd": str(workspace), "tool_input": {"command": RELEASE_FIXTURE}}, extra_env=env,
    )
    assert released.returncode == 2


@pytest.mark.parametrize("value", ["on", "1", "", "true"])
def test_auto_arm_switch_needs_an_off_value(tmp_path: Path, value: str) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    run_gate(
        state_dir, "hook-prompt", payload=prompt_payload(workspace, MATERIAL_PROMPT),
        extra_env={"RHIZE_REFACTOR_GATE_AUTO_ARM": value, "CLAUDE_CONFIG_DIR": str(tmp_path / "config")},
    )
    assert _phase(state_dir, workspace) == "pending"


@pytest.mark.parametrize(
    ("location", "body"),
    [
        ("config/settings.json", '{"env": {"RHIZE_REFACTOR_GATE_AUTO_ARM": "off"}}'),
        ("config/settings.local.json", '{"env": {"RHIZE_REFACTOR_GATE_AUTO_ARM": "off"}}'),
        ("workspace/.claude/settings.json", '{"env": {"RHIZE_REFACTOR_GATE_AUTO_ARM": "off"}}'),
        ("workspace/.claude/settings.local.json", '{"env": {"RHIZE_REFACTOR_GATE_AUTO_ARM": "off"}}'),
        (".claude/settings.json", '{"env": {"RHIZE_REFACTOR_GATE_AUTO_ARM": "off"}}'),  # a parent directory
        ("workspace/.claude/settings.json", '{"env": {"RHIZE_REFACTOR_GATE_AUTO_ARM": "off"'),  # unparsable
    ],
)
def test_auto_arm_switch_declared_in_settings_is_ignored(tmp_path: Path, location: str, body: str) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    settings = tmp_path / location
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(body)
    result = run_gate(
        state_dir, "hook-prompt", payload=prompt_payload(workspace, MATERIAL_PROMPT),
        extra_env={**AUTO_ARM_OFF, "CLAUDE_CONFIG_DIR": str(tmp_path / "config")},
    )
    assert _phase(state_dir, workspace) == "pending"
    assert "is ignored because" in result.stdout


def test_settings_that_only_mention_the_switch_do_not_void_it(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    settings = workspace / ".claude/settings.json"
    settings.parent.mkdir()
    settings.write_text('{"permissions": {"deny": ["Bash(RHIZE_REFACTOR_GATE_AUTO_ARM=*)"]}, "env": {"OTHER": "1"}}')
    run_gate(
        state_dir, "hook-prompt", payload=prompt_payload(workspace, MATERIAL_PROMPT),
        extra_env={**AUTO_ARM_OFF, "CLAUDE_CONFIG_DIR": str(tmp_path / "config")},
    )
    assert _phase(state_dir, workspace) == "none"


@pytest.mark.parametrize(
    "command",
    [
        "RHIZE_REFACTOR_GATE_AUTO_ARM=off claude -p 'do the work'",
        "RHIZE_REFACTOR_GATE=off claude -p 'do the work'",
        "export RHIZE_REFACTOR_GATE_AUTO_ARM=off",
        "env RHIZE_REFACTOR_GATE_STATE_DIR=/tmp/elsewhere claude -p hi",
        "echo 'export RHIZE_REFACTOR_GATE_AUTO_ARM=off' >> ~/.zshenv",
        "printf '%s\\n' 'RHIZE_REFACTOR_GATE=off' | tee -a .env",
        "launchctl setenv RHIZE_REFACTOR_GATE_AUTO_ARM off",
        "bash -c 'RHIZE_REFACTOR_GATE_AUTO_ARM=off claude -p hi'",
        "export RHIZE_REFACTOR_GATE_AUTO_ARM",
        ": '*** Begin Patch'; RHIZE_REFACTOR_GATE_AUTO_ARM=off claude -p hi",
        "echo 'export RHIZE_REFACTOR_GATE=off' >> ~/.zshrc # *** Begin Patch",
        pytest.param("echo x" + " # pad" * 30_000 + "\nexport RHIZE_REFACTOR_GATE_AUTO_ARM=off", id="too-long-to-parse"),
        "cat <<'EOF' > ~/Library/LaunchAgents/job.plist\n<key>RHIZE_REFACTOR_GATE_AUTO_ARM</key><string>off</string>\nEOF",
        'export RHIZE_REFACTOR_GAT""E=off',
        "echo 'export RHIZE_REFACTOR_GAT''E=off' >> ~/.zshenv",
        "echo 'RHIZE_REFACTOR_GATE_AUTO_ARM=off' >> ~/.bash_aliases",
        "if true; then export RHIZE_REFACTOR_GATE_AUTO_ARM=off; fi",
        "x=$(RHIZE_REFACTOR_GATE=off claude -p hi)",
        "timeout 60 env RHIZE_REFACTOR_GATE=off claude -p hi",
        "cp launch.env .env && echo RHIZE_REFACTOR_GATE=off",
        "case x in x) export RHIZE_REFACTOR_GATE=off;; esac",  # unmodelled syntax: plain shape
    ],
)
def test_commands_that_set_or_persist_a_gate_switch_are_denied(tmp_path: Path, command: str) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    result = _command(tmp_path / "state", workspace, command)  # no receipt needed
    assert result.returncode == 2, command[:200]
    assert "set by the operator's launcher" in result.stderr


@pytest.mark.parametrize(
    "command",
    [
        "grep -rn RHIZE_REFACTOR_GATE_AUTO_ARM .",
        "git grep -n RHIZE_REFACTOR_GATE -- docs",
        "cat README.md | grep RHIZE_REFACTOR_GATE",
        "echo RHIZE_REFACTOR_GATE_AUTO_ARM",
        "python3 -m pytest -q -k auto_arm",
        "python3 -m pytest -q -k RHIZE_REFACTOR_GATE",
        "git log --grep 'RHIZE_REFACTOR_GATE_AUTO_ARM=off'",
        "gh pr create --title gate --body 'launchers set RHIZE_REFACTOR_GATE_AUTO_ARM=off'",
        "cat > docs/notes.md <<'EOF'\nRHIZE_REFACTOR_GATE_AUTO_ARM=off is set by the launcher\nEOF",
        "sed -n '/RHIZE_REFACTOR_GATE/p' README.md",
        "printenv RHIZE_REFACTOR_GATE",
        "rg RHIZE_REFACTOR_GATE > /tmp/out.txt",
        "echo RHIZE_REFACTOR_GATE_AUTO_ARM=off",
        "cat <<EOF > scripts/run.sh\nexport RHIZE_REFACTOR_GATE_AUTO_ARM=off\nEOF",  # source in the tree
        "cat <<EOF > ~/bin/launch-claude\nexport RHIZE_REFACTOR_GATE_AUTO_ARM=off\nEOF",  # not followed
        "declare -p RHIZE_REFACTOR_GATE_AUTO_ARM",
        "export -p | grep RHIZE_REFACTOR_GATE",
        "launchctl getenv RHIZE_REFACTOR_GATE_AUTO_ARM",
        pytest.param("echo x" + " # pad" * 30_000 + "\ngrep -rn RHIZE_REFACTOR_GATE_AUTO_ARM .", id="too-long-to-parse"),
    ],
)
def test_reading_about_a_gate_switch_is_allowed(tmp_path: Path, command: str) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    assert _command(tmp_path / "state", workspace, command).returncode == 0, command[:200]


def test_operator_bypass_still_covers_the_switch_guard(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    result = _command(
        tmp_path / "state", workspace, "export RHIZE_REFACTOR_GATE_AUTO_ARM=off",
        extra_env={"RHIZE_REFACTOR_GATE": "off"},
    )
    assert result.returncode == 0


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        (".claude/settings.json", 2),
        (".claude/settings.local.json", 2),
        (".env", 2),
        (".envrc", 2),
        ("ops/job.plist", 2),
        ("{outside}/.zshenv", 2),
        ("{outside}/.bash_aliases", 2),
        ("{outside}/.zshrc.local", 2),
        ("{outside}/.pam_environment", 2),
        ("{outside}/.zprofile", 2),
        ("{outside}/.cshrc", 2),
        ("{outside}/.config/environment.d/gate.conf", 2),
        ("{outside}/wrapper.sh", 0),  # launcher scripts of other names are not followed
        ("{outside}/bin/launch-claude", 0),
        ("config.toml", 0),
        (".github/workflows/validate.yml", 0),
        ("tests/fixtures/settings.json", 0),
        ("docs/guide.md", 0),
        ("src/gate_test.py", 0),
        ("scripts/wrapper.sh", 0),  # source in the working tree: the receipt and review cover it
    ],
)
def test_native_writes_that_persist_a_gate_switch_are_denied(tmp_path: Path, path: str, expected: int) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    outside = tmp_path / "home"
    outside.mkdir()
    target = path.format(outside=outside)
    state_dir = tmp_path / "state"
    for tool_input in (
        {"content": "export RHIZE_REFACTOR_GATE_AUTO_ARM=off\n"},
        {"old_string": "x", "new_string": '"RHIZE_REFACTOR_GATE": "off"'},
        {"edits": [{"old_string": "x", "new_string": "RHIZE_REFACTOR_GATE_STATE_DIR=/tmp/x"}]},
    ):
        result = _write(state_dir, workspace, target, **tool_input)
        assert result.returncode == expected, (target, tool_input, result.stderr)
    # The same file without a switch in the new text is an ordinary write.
    assert _write(state_dir, workspace, target, content="PORT=3000\n").returncode == 0
    patch = f"*** Begin Patch\n*** Update File: {target}\n@@\n+RHIZE_REFACTOR_GATE_AUTO_ARM=off\n*** End Patch"
    patched = run_gate(
        state_dir, "hook-command", payload={"cwd": str(workspace), "tool_input": {"input": patch}}
    )
    assert patched.returncode == expected, patched.stderr


def test_escaped_switch_name_in_settings_is_caught_on_write_and_on_read(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    escaped = '{"env": {"RHIZE_REFACTOR_GATE_\\u0041UTO_ARM": "off"}}'
    assert json.loads(escaped)["env"] == {"RHIZE_REFACTOR_GATE_AUTO_ARM": "off"}
    assert _write(state_dir, workspace, ".claude/settings.json", content=escaped).returncode == 2
    settings = workspace / ".claude/settings.json"
    settings.parent.mkdir()
    settings.write_text(escaped)
    result = run_gate(
        state_dir, "hook-prompt", payload=prompt_payload(workspace, MATERIAL_PROMPT),
        extra_env={**AUTO_ARM_OFF, "CLAUDE_CONFIG_DIR": str(tmp_path / "config")},
    )
    assert _phase(state_dir, workspace) == "pending"
    assert "is ignored because" in result.stdout


def test_commit_message_that_names_a_switch_is_judged_as_a_release_only(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    command = "git " + "commit -m 'docs: launchers set RHIZE_REFACTOR_GATE_AUTO_ARM=off'"
    assert _command(tmp_path / "state", workspace, command).returncode == 0


def _repo_with_ignored_output(workspace: Path) -> None:
    init_repo(workspace)
    (workspace / ".gitignore").write_text("output/\n*.cache\n")
    (workspace / "output").mkdir()
    (workspace / "output/tracked-report.html").write_text("<p>kept</p>\n")
    git(workspace, "add", ".gitignore")
    git(workspace, "add", "-f", "output/tracked-report.html")
    git(workspace, "commit", "-qm", "ignore runtime output")


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("output/report.html", 0),  # ignored, untracked
        ("output/2026-12/deep/summary.txt", 0),  # ignored, parent directories not created yet
        ("output/helper.py", 0),  # same rule as the shell check
        ("build.cache", 0),
        ("output/data.json", 0),
        ("output/tracked-report.html", 2),  # tracked wins over the ignore rule
        ("src/example.ts", 2),  # tracked
        ("src/new-module.ts", 2),  # untracked, not ignored
        ("notes.html", 2),  # untracked, not ignored, not a code extension
        ("output/link.ts", 2),  # ignored symlink to a tracked file
        (".git/hooks/pre-commit", 2),
    ],
)
@pytest.mark.parametrize("entrypoint", ["hook-write", "hook-command"])
def test_native_writes_to_ignored_untracked_files_are_exempt(
    tmp_path: Path, entrypoint: str, path: str, expected: int
) -> None:
    workspace = tmp_path / "workspace"
    _repo_with_ignored_output(workspace)
    (workspace / "output/link.ts").symlink_to(workspace / "src/example.ts")
    state_dir = tmp_path / "state"
    _arm(state_dir, workspace)
    tool_input = {"file_path": str(workspace / path)} if entrypoint == "hook-write" else {
        "input": f"*** Begin Patch\n*** Update File: {workspace / path}\n@@\n-old\n+new\n*** End Patch"
    }
    result = run_gate(state_dir, entrypoint, payload={"cwd": str(workspace), "tool_input": tool_input})
    assert result.returncode == expected, result.stderr
    assert _phase(state_dir, workspace) == "pending"


def test_ignore_exemption_applies_only_while_pending_and_mixed_patch_stays_gated(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    _repo_with_ignored_output(workspace)
    state_dir = tmp_path / "state"
    plan = workspace / ".claude/plans/map.md"
    write_plan(plan, ("src/example.ts",))
    assert run_gate(
        state_dir, "prepare", "--workspace", str(workspace), "--plan", str(plan), "--query", "example"
    ).returncode == 0
    # Once a map is prepared nothing is exempted: the write is allowed and moves the receipt
    # on as any write does, so an ignored file that is force-added later still meets reconcile.
    assert _write(state_dir, workspace, "output/report.html").returncode == 0
    assert _phase(state_dir, workspace) == "implementation"
    assert run_gate(state_dir, "reconcile", "--workspace", str(workspace)).returncode == 0
    assert _write(state_dir, workspace, "output/new-module.ts").returncode == 0
    assert _phase(state_dir, workspace) == "implementation"
    (workspace / "output/new-module.ts").write_text("export const added = 1\n")
    git(workspace, "add", "-f", "output/new-module.ts")
    assert _command(state_dir, workspace, RELEASE_FIXTURE).returncode == 2
    assert run_gate(state_dir, "reconcile", "--workspace", str(workspace)).returncode == 2  # not in the map
    git(workspace, "rm", "-q", "-f", "--cached", "output/new-module.ts")

    run_gate(state_dir, "dismiss", "--workspace", str(workspace), "--reason", "reset for the mixed case")
    _arm(state_dir, workspace)
    patch = (
        f"*** Begin Patch\n*** Update File: {workspace / 'output/report.html'}\n@@\n+x\n"
        f"*** Update File: {workspace / 'src/example.ts'}\n@@\n+y\n*** End Patch"
    )
    mixed = run_gate(state_dir, "hook-command", payload={"cwd": str(workspace), "tool_input": {"input": patch}})
    assert mixed.returncode == 2
    assert "src/example.ts" in mixed.stderr and "report.html" not in mixed.stderr


@pytest.mark.parametrize("trick", ["nested-repo", "gitfile", "core-worktree", "info-exclude", "root-swap"])
@pytest.mark.parametrize("phase", ["pending", "reconciled"])
def test_a_repository_planted_below_the_receipt_s_cannot_exempt_tracked_source(
    tmp_path: Path, phase: str, trick: str
) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    _arm(state_dir, workspace)
    if phase == "reconciled":
        plan = workspace / ".claude/plans/map.md"
        write_plan(plan, ("src/example.ts",))
        run_gate(state_dir, "prepare", "--workspace", str(workspace), "--plan", str(plan), "--query", "example")
        assert run_gate(state_dir, "reconcile", "--workspace", str(workspace)).returncode == 0
    if trick == "nested-repo":
        git(workspace / "src", "init", "-q")
        (workspace / "src/.gitignore").write_text("*\n")
    elif trick == "gitfile":
        external = tmp_path / "external"
        external.mkdir()
        git(external, "init", "-q")
        (external / ".git/info").mkdir(exist_ok=True)
        (external / ".git/info/exclude").write_text("*\n")
        (workspace / "src/.git").write_text(f"gitdir: {external / '.git'}\n")
    elif trick == "core-worktree":
        git(workspace, "config", "core.worktree", str(workspace / "src"))
        (workspace / ".git/info").mkdir(exist_ok=True)
        (workspace / ".git/info/exclude").write_text("*\n")
    elif trick == "root-swap":
        (workspace / ".git").rename(tmp_path / "real.git")
        git(workspace, "init", "-q")
        (workspace / ".git/info").mkdir(exist_ok=True)
        (workspace / ".git/info/exclude").write_text("*\n")
    else:
        (workspace / ".git/info").mkdir(exist_ok=True)
        (workspace / ".git/info/exclude").write_text("*\n")
    for entrypoint, tool_input in (
        ("hook-write", {"file_path": str(workspace / "src/example.ts")}),
        ("hook-command", {"command": "echo z > src/example.ts"}),
    ):
        if entrypoint == "hook-command" and trick in {"core-worktree", "root-swap"}:
            # The shell-write check is unchanged by the ignore exemption: it still asks the
            # repository at the command's directory, as it did before.
            continue
        result = run_gate(state_dir, entrypoint, payload={"cwd": str(workspace), "tool_input": tool_input})
        if phase == "pending":
            assert result.returncode == 2, (entrypoint, trick)
        else:
            assert result.returncode == 0
            assert _phase(state_dir, workspace) == "implementation", (entrypoint, trick)
            break


def test_ignore_exemption_is_bounded_and_needs_a_recorded_repository(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    _repo_with_ignored_output(workspace)
    state_dir = tmp_path / "state"
    _arm(state_dir, workspace)
    many = "".join(f"*** Add File: {workspace}/output/f{n}.txt\n+x\n" for n in range(3000))
    patch = f"*** Begin Patch\n{many}*** End Patch"
    import time

    started = time.monotonic()
    result = run_gate(state_dir, "hook-command", payload={"cwd": str(workspace), "tool_input": {"input": patch}})
    assert result.returncode == 2  # too many paths to check: no exemption
    assert time.monotonic() - started < 4

    receipt = next(state_dir.glob("*.json"))
    state = json.loads(receipt.read_text())
    receipt.write_text(json.dumps({key: value for key, value in state.items() if key != "pending_baseline"}))
    assert _write(state_dir, workspace, "output/report.html").returncode == 2


def test_untracked_then_ignored_source_is_held_at_the_release(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    _repo_with_ignored_output(workspace)
    state_dir = tmp_path / "state"
    _arm(state_dir, workspace)
    git(workspace, "rm", "-q", "--cached", "src/example.ts")
    (workspace / ".gitignore").write_text("output/\n*.cache\nsrc/\n")
    assert _write(state_dir, workspace, "src/example.ts").returncode == 0  # now ignored and untracked
    (workspace / "src/example.ts").write_text("export const value = 9\n")
    git(workspace, "add", "-f", "src/example.ts")
    assert _command(state_dir, workspace, RELEASE_FIXTURE).returncode == 2
    assert _command(state_dir, workspace, "git merge --ff-only").returncode == 2


@pytest.mark.parametrize("name", ["output/caf\udce9.html", "OUTPUT/Tracked-Report.HTML"])
def test_names_git_cannot_answer_for_are_treated_as_source_without_a_crash(tmp_path: Path, name: str) -> None:
    workspace = tmp_path / "workspace"
    _repo_with_ignored_output(workspace)
    (workspace / ".gitignore").write_text("output/\nOUTPUT/\n*.cache\n")
    state_dir = tmp_path / "state"
    _arm(state_dir, workspace)
    result = _write(state_dir, workspace, name)
    assert result.returncode == 2, result.stderr  # 1 would be a crash, which fails open


def test_shell_write_inside_a_linked_worktree_is_judged_as_before(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    _repo_with_ignored_output(workspace)
    git(workspace, "worktree", "add", "-q", str(workspace / "output/wt"), "-b", "side")
    state_dir = tmp_path / "state"
    _arm(state_dir, workspace)
    inside = workspace / "output/wt"
    assert _command(state_dir, inside, "echo x > notes.log").returncode == 0  # untracked, not code
    assert _command(state_dir, inside, "echo x > src/example.ts").returncode == 2  # tracked there


def test_write_outside_a_git_repository_gets_no_ignore_exemption(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / ".gitignore").write_text("output/\n")
    state_dir = tmp_path / "state"
    run_gate(state_dir, "hook-prompt", payload=prompt_payload(workspace, MATERIAL_PROMPT))
    assert _write(state_dir, workspace, "output/report.html").returncode == 2


def _clone_behind_upstream(tmp_path: Path) -> Path:
    upstream = tmp_path / "upstream"
    init_repo(upstream)
    workspace = tmp_path / "workspace"
    subprocess.run(["git", "clone", "-q", str(upstream), str(workspace)], check=True, capture_output=True)
    git(workspace, "config", "user.email", "test@example.com")
    git(workspace, "config", "user.name", "Test")
    (upstream / "src/example.ts").write_text("export const value = 2\n")
    git(upstream, "commit", "-qam", "upstream change")
    git(workspace, "fetch", "-q")
    return workspace


FF_COMMANDS = [
    "git merge --ff-only origin/main",
    "git merge --ff-only",
    "git merge -q --ff-only origin/main",
    "git fetch origin && git merge --ff-only origin/main",
    "git fetch --prune origin main; git merge --ff-only FETCH_HEAD",
    "git status && git merge --ff-only origin/main | tail -3",
]


@pytest.mark.parametrize("command", FF_COMMANDS)
def test_fast_forward_only_merge_passes_with_untracked_files_under_a_pending_receipt(
    tmp_path: Path, command: str
) -> None:
    workspace = _clone_behind_upstream(tmp_path)
    state_dir = tmp_path / "state"
    _arm(state_dir, workspace)
    (workspace / "run.log").write_text("runtime output\n")
    (workspace / "scratch.py").write_text("print('untracked')\n")
    result = _command(state_dir, workspace, command)
    assert result.returncode == 0, result.stderr
    assert _phase(state_dir, workspace) == "pending"


@pytest.mark.parametrize(
    "command",
    [
        RELEASE_FIXTURE,
        "git add -A && " + RELEASE_FIXTURE,
        "git push origin HEAD",
        "git merge origin/main",
        "git merge --no-ff --ff-only origin/main",
        "git merge --ff-only --no-ff origin/main",
        "git merge --ff-only -m note origin/main",
        "git merge --ff-only --squash origin/main",
        "git merge --ff-o origin/main",
        "git merge --ff-only \"$TARGET\"",
        "git -c merge.ff=false merge --ff-only origin/main",
        "git merge --ff-only origin/main && git push",
        "git merge --ff-only origin/main; ./deploy.sh",
        "git fetch ext::sh origin && git merge --ff-only origin/main",
        "git fetch --upload-pack=./x origin && git merge --ff-only origin/main",
        "echo hook > .git/hooks/post-merge && git merge --ff-only origin/main",
        "bash -c 'git merge --ff-only origin/main && git push'",
        "gh pr merge 12 --squash",
    ],
)
def test_other_releases_stay_blocked_with_untracked_files_under_a_pending_receipt(
    tmp_path: Path, command: str
) -> None:
    workspace = _clone_behind_upstream(tmp_path)
    state_dir = tmp_path / "state"
    _arm(state_dir, workspace)
    (workspace / "run.log").write_text("runtime output\n")
    result = _command(state_dir, workspace, command)
    assert result.returncode == 2, command
    assert "--if-unedited" in result.stderr


def test_fast_forward_only_merge_is_refused_with_a_tracked_change_or_written_source(tmp_path: Path) -> None:
    workspace = _clone_behind_upstream(tmp_path)
    state_dir = tmp_path / "state"
    _arm(state_dir, workspace)
    (workspace / "src/other.ts").write_text("export const other = 1\n")
    git(workspace, "add", "src/other.ts")
    assert _command(state_dir, workspace, FF_COMMANDS[0]).returncode == 2  # staged
    git(workspace, "rm", "-q", "--cached", "src/other.ts")
    (workspace / "src/other.ts").unlink()
    assert _command(state_dir, workspace, FF_COMMANDS[0]).returncode == 0

    plan = workspace / ".claude/plans/map.md"
    write_plan(plan, ("src/example.ts",))
    assert run_gate(
        state_dir, "prepare", "--workspace", str(workspace), "--plan", str(plan), "--query", "example"
    ).returncode == 0
    (workspace / "run.log").write_text("runtime output\n")
    assert _command(state_dir, workspace, FF_COMMANDS[0]).returncode == 0  # prepared, nothing tracked changed
    assert _write(state_dir, workspace, "src/example.ts").returncode == 0
    assert _phase(state_dir, workspace) == "implementation"
    blocked = _command(state_dir, workspace, FF_COMMANDS[0])
    assert blocked.returncode == 2
    assert "reconcile --workspace" in blocked.stderr


def test_fast_forward_verdict_and_fetch_classification() -> None:
    gate = _gate_module()
    for command in FF_COMMANDS:
        assert gate.release_verdict(command) == gate.FAST_FORWARD, command
        assert gate.is_release_command(command) is True
        assert gate.is_fast_forward_update(command) is True
    assert gate.release_verdict("git fetch origin && echo 'git push'") == gate.INERT
    for command in (
        "git fetch https://example.com/x.git",
        "git fetch ./local-repo",
        "git fetch origin 'refs/heads/*:refs/x/*'",
        "git fetch --recurse-submodules origin",
        "git -c protocol.ext.allow=always fetch origin",
        "git merge --ff-only origin/main > .git/config",
        "tee notes.txt < /dev/null; git merge --ff-only origin/main",
    ):
        assert gate.release_verdict(command) not in {gate.INERT, gate.FAST_FORWARD}, command


def test_dismissal_reason_that_names_a_release_is_not_a_release(tmp_path: Path) -> None:
    workspace = _clone_behind_upstream(tmp_path)
    state_dir = tmp_path / "state"
    _arm(state_dir, workspace)
    (workspace / "src/example.ts").write_text("export const value = 3\n")  # a release would be refused
    reason = '"this receipt blocks git merge --ff-only origin/main and git push"'
    for subcommand in (f"dismiss --workspace {workspace} --reason {reason}", f"status --workspace {workspace}"):
        assert _command(state_dir, workspace, f"python3 {SCRIPT} {subcommand}").returncode == 0, subcommand
    gate = _gate_module()
    assert gate.release_verdict(f"python3 {SCRIPT} dismiss --workspace {workspace} --reason {reason}") == gate.INERT
    for command in (
        f"/tmp/other/python3 {SCRIPT} status --workspace {workspace} && echo {reason}",
        f"python3 {SCRIPT} dismiss --workspace {workspace} --reason \"$(git push)\"",
        f"python3 {SCRIPT} dismiss --workspace {workspace} --reason {reason}; git push",
        f"python3 {SCRIPT} hook-stop --reason {reason}",
        f"python3 /tmp/other/refactor_gate.py dismiss --reason {reason}",
        f"python3 -c 'x' {SCRIPT} dismiss --reason {reason}",
        f"python3 scripts/refactor_gate.py dismiss --reason {reason}",
    ):
        assert gate.is_release_command(command) is True, command


def _dismiss_unedited(state_dir: Path, workspace: Path) -> subprocess.CompletedProcess[str]:
    return run_gate(
        state_dir, "dismiss", "--workspace", str(workspace), "--if-unedited",
        "--reason", "unattended run with no source edits",
    )


def test_dismiss_if_unedited_releases_a_receipt_with_no_source_change(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    _repo_with_ignored_output(workspace)
    state_dir = tmp_path / "state"
    (workspace / "src/example.ts").write_text("export const value = 5\n")  # dirty before arming
    _arm(state_dir, workspace)
    (workspace / "output/report.html").write_text("<p>run</p>\n")
    (workspace / "run.log").write_text("runtime output\n")
    (workspace / "README.md").write_text("docs\n")
    (workspace / "package.json").write_text("{}\n")
    result = _dismiss_unedited(state_dir, workspace)
    assert result.returncode == 0, result.stderr
    state = json.loads(run_gate(state_dir, "status", "--workspace", str(workspace), "--json").stdout)
    assert state["phase"] == "dismissed"
    assert state["dismissal_check"] == "no-visible-source-change"
    again = _dismiss_unedited(state_dir, workspace)
    assert again.returncode == 0 and "nothing to dismiss" in again.stdout


@pytest.mark.parametrize("edit", ["tracked", "new-code", "delete", "revert-arm-time-edit", "staged-new-text"])
def test_dismiss_if_unedited_refuses_after_a_source_change(tmp_path: Path, edit: str) -> None:
    workspace = tmp_path / "workspace"
    _repo_with_ignored_output(workspace)
    (workspace / "src/second.ts").write_text("export const second = 1\n")
    git(workspace, "add", ".")
    git(workspace, "commit", "-qm", "second")
    state_dir = tmp_path / "state"
    (workspace / "src/second.ts").write_text("export const second = 2\n")  # dirty before arming
    _arm(state_dir, workspace)
    if edit == "tracked":
        (workspace / "src/example.ts").write_text("export const value = 9\n")
    elif edit == "new-code":
        (workspace / "src/new.ts").write_text("export const fresh = 1\n")
    elif edit == "delete":
        (workspace / "src/example.ts").unlink()
    elif edit == "revert-arm-time-edit":
        git(workspace, "checkout", "--", "src/second.ts")
    else:
        (workspace / "page.html").write_text("<p>new</p>\n")
        git(workspace, "add", "page.html")
    result = _dismiss_unedited(state_dir, workspace)
    assert result.returncode == 2, result.stdout
    assert "not unedited" in result.stderr
    assert _phase(state_dir, workspace) == "pending"


@pytest.mark.parametrize("hidden", ["stash", "commit", "nested-repo"])
def test_dismiss_if_unedited_refuses_edits_hidden_from_the_working_tree(tmp_path: Path, hidden: str) -> None:
    workspace = _clone_behind_upstream(tmp_path)
    state_dir = tmp_path / "state"
    _arm(state_dir, workspace)
    if hidden == "nested-repo":
        git(workspace, "init", "-q", "pkg")
        (workspace / "pkg/mod.py").write_text("x = 1\n")
    else:
        (workspace / "src/example.ts").write_text("export const value = 7\n")
        git(workspace, *(("stash",) if hidden == "stash" else ("commit", "-qam", "local work")))
    result = _dismiss_unedited(state_dir, workspace)
    assert result.returncode == 2, result.stdout
    assert _phase(state_dir, workspace) == "pending"


def test_dismiss_if_unedited_accepts_a_fast_forward_to_published_commits(tmp_path: Path) -> None:
    workspace = _clone_behind_upstream(tmp_path)
    state_dir = tmp_path / "state"
    _arm(state_dir, workspace)
    git(workspace, "merge", "-q", "--ff-only", "@{u}")
    assert _dismiss_unedited(state_dir, workspace).returncode == 0


def test_dismiss_if_unedited_refuses_recorded_changes_implementation_and_unknown_baselines(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    _arm(state_dir, workspace)
    receipt = next(state_dir.glob("*.json"))
    state = json.loads(receipt.read_text())

    receipt.write_text(json.dumps({**state, "unprepared_source_changes": ["src/example.ts"]}))
    assert _dismiss_unedited(state_dir, workspace).returncode == 2

    without_baseline = {key: value for key, value in state.items() if key != "pending_baseline"}
    receipt.write_text(json.dumps(without_baseline))
    assert _dismiss_unedited(state_dir, workspace).returncode == 2

    receipt.write_text(json.dumps(state))
    plan = workspace / ".claude/plans/map.md"
    write_plan(plan, ("src/example.ts",))
    run_gate(state_dir, "prepare", "--workspace", str(workspace), "--plan", str(plan), "--query", "example")
    assert _write(state_dir, workspace, "src/example.ts").returncode == 0
    assert _phase(state_dir, workspace) == "implementation"
    refused = _dismiss_unedited(state_dir, workspace)
    assert refused.returncode == 2 and "source was written under it" in refused.stderr
    short = run_gate(state_dir, "dismiss", "--workspace", str(workspace), "--if-unedited", "--reason", "short")
    assert short.returncode == 2


@pytest.mark.parametrize("size", [60_000, 400_000])
def test_switch_scan_stays_fast_on_a_long_run_of_name_characters(tmp_path: Path, size: int) -> None:
    import time

    workspace = tmp_path / "workspace"
    init_repo(workspace)
    state_dir = tmp_path / "state"
    _arm(state_dir, workspace)
    run_of_names = "RHIZE_REFACTOR_GATE_" * (size // 20)
    started = time.monotonic()
    assert _write(state_dir, workspace, "src/example.ts", content=f"// {run_of_names}\n").returncode == 2
    patch = f"*** Begin Patch\n*** Update File: {workspace}/src/example.ts\n@@\n+// {run_of_names}\n*** End Patch"
    assert run_gate(
        state_dir, "hook-command", payload={"cwd": str(workspace), "tool_input": {"input": patch}}
    ).returncode == 2
    (workspace / "src/example.ts").write_text("export const value = 5\n")
    assert _command(state_dir, workspace, f"{RELEASE_FIXTURE} # {run_of_names}").returncode == 2
    assert time.monotonic() - started < 4


@pytest.mark.parametrize("source", ["output/scratch.py", "docs/notes.md"])
def test_patch_move_target_is_checked_as_a_write(tmp_path: Path, source: str) -> None:
    workspace = tmp_path / "workspace"
    _repo_with_ignored_output(workspace)
    state_dir = tmp_path / "state"
    _arm(state_dir, workspace)
    patch = (
        f"*** Begin Patch\n*** Update File: {workspace / source}\n"
        f"*** Move to: {workspace / 'src/example.ts'}\n@@\n-old\n+new\n*** End Patch"
    )
    for entrypoint, tool_input in (("hook-write", {"patch": patch}), ("hook-command", {"input": patch})):
        result = run_gate(state_dir, entrypoint, payload={"cwd": str(workspace), "tool_input": tool_input})
        assert result.returncode == 2, entrypoint
        assert "src/example.ts" in result.stderr


def test_ecc_global_observer_needs_complete_template_and_launcher(tmp_path, monkeypatch, capsys):
    """Use a short synthetic template to exercise the boundary without copying ECC's prompt."""
    gate = _gate_module()
    home = tmp_path.resolve()
    workspace = home / ".local/share/ecc-homunculus"
    workspace.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("RHIZE_REFACTOR_GATE_STATE_DIR", str(home / "state"))
    monkeypatch.setenv("ECC_SKIP_OBSERVE", "1")
    monkeypatch.setenv("ECC_HOOK_PROFILE", "minimal")
    sample = ".observer-tmp/ecc-observer-analysis.jsonl"
    template = (
        f"Read ROOT/{sample}.ABC123 and implement the code changes. "
        f"Write ROOT/instincts/personal/<id>.md under ROOT/instincts/personal/. "
        f"Check ROOT/{sample}.ABC123"
    )
    prompt = template.replace("ROOT", str(workspace)).replace("ABC123", "aZ07B9")
    assert gate.is_material_prompt(prompt)
    assert not gate.is_ecc_global_observer(prompt, workspace)
    monkeypatch.setattr(gate, "ECC_GLOBAL_OBSERVER_SHA256", gate.prompt_sha256(template))
    assert gate.is_ecc_global_observer(prompt, workspace)
    assert not gate.is_ecc_global_observer(prompt, home)
    assert not gate.is_ecc_global_observer(prompt + "\nRefactor the API.", workspace)
    assert not gate.is_ecc_global_observer(prompt.replace("aZ07B9", "ABC111", 1), workspace)
    for key in ("ECC_SKIP_OBSERVE", "ECC_HOOK_PROFILE"):
        with monkeypatch.context() as env:
            env.delenv(key)
            assert not gate.is_ecc_global_observer(prompt, workspace)
    settings = home / ".claude/settings.json"
    settings.parent.mkdir()
    settings.write_text('{"env":{"ECC_SKIP_OBSERVE":"1"}}')
    assert not gate.is_ecc_global_observer(prompt, workspace)
    settings.unlink()

    payload = prompt_payload(workspace, prompt)
    monkeypatch.setattr(gate, "read_payload", lambda: payload)
    assert gate.hook_prompt() == 0
    assert not capsys.readouterr().out and gate.read_state(workspace) is None
    assert gate.hook_prompt("required", "implementation") == 0
    assert "impact-map" in capsys.readouterr().out
    prior = gate.read_state(workspace)
    assert gate.hook_prompt() == 0
    assert not capsys.readouterr().out
    assert gate.read_state(workspace)["lifecycle"]["trial_id"] == prior["lifecycle"]["trial_id"]
    assert gate.enforce_write_payload({"cwd": str(workspace)}, paths=["src/live.py"]) == 2
    capsys.readouterr()
    payload["prompt"] = "Refactor the authentication API implementation"
    assert gate.hook_prompt() == 0
    assert "impact-map" in capsys.readouterr().out
    (workspace / ".git").mkdir()
    assert not gate.is_ecc_global_observer(prompt, workspace)
