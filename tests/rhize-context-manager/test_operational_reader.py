import hashlib
import json
from pathlib import Path
import sys

import pytest

EVAL = Path(__file__).resolve().parents[2] / "evals/typed-decision"
sys.path.insert(0, str(EVAL))
import receipt_snapshot as reader
import skill_filter_comparison as study
from typed_decision_testkit import INC, make_label, make_record
from decision_pilot import inventory


def test_real_inventory_boundaries_and_independent_oracle(tmp_path):
    import pilot_cycle as cycle
    reader.research_sources(EVAL.parents[1])
    root = tmp_path / "receipts"
    root.mkdir()
    for i in reversed(range(9999)):
        (root / f"{i:064x}.json").write_text(json.dumps({"i": i}))
    for i in (9999, 10000, 10001, 10807):
        start = len(list(root.iterdir()))
        for j in range(start, i):
            (root / f"{j:064x}.json").write_text(json.dumps({"i": j}))
        members = reader.scan(root)
        rows = reader.scan(root, members)
        assert list(members) == sorted(members)
        assert members == {p.stem: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir()}
        if i <= 10000:
            assert rows == inventory(root)
            assert reader.research_fingerprint(cycle, tmp_path / "pilot", root, members) == cycle.bound_input_fingerprint(tmp_path / "pilot", root)
        else:
            assert rows == [(f"{j:064x}", {"i": j}) for j in range(i)]


def test_manifest_integrity_arrival_mutation_and_refusals(tmp_path, monkeypatch):
    root = tmp_path / "receipts"
    root.mkdir()
    p = root / ("a" * 64 + ".json")
    q = root / ("b" * 64 + ".json")
    p.write_text("{}")
    out = tmp_path / "manifest"
    digest = reader.seal(root, out)
    members = reader.open_manifest(out, digest, root)
    q.write_text("{}")
    assert reader.scan(root, members) == [(p.stem, {})]
    assert q.stem in reader.scan(root)
    with pytest.raises(FileExistsError):
        reader.seal(root, out)
    p.write_text('{"updated":1}')
    with pytest.raises(ValueError, match="changed"):
        reader.scan(root, members)
    p.unlink()
    with pytest.raises(FileNotFoundError):
        reader.scan(root, members)
    p.symlink_to(q)
    with pytest.raises(OSError):
        reader.scan(root)
    p.unlink()
    with pytest.raises(ValueError, match="digest mismatch"):
        reader.open_manifest(out, "0" * 64, root)
    monkeypatch.setattr(reader, "LIMIT", 1)
    assert len(reader.scan(root)) == 1
    p.write_text("{}")
    with pytest.raises(ValueError, match="resource limit"):
        reader.scan(root)


def test_prospective_frame_and_deferred_decision():
    ts = "2026-11-28T12:00:00Z"
    rows = [make_record(j, ts=ts, laya_revision=study.KEY[2]) for j in range(6)]
    for row in rows:
        row.update(
            policySha256=study.KEY[0],
            instrumentSha256=study.KEY[1],
            host="claude",
            routerSourceSha256=study.ROUTER,
            indexSha256=study.INDEX,
        )
    prior = dict(rows[0], ts="2026-11-25T12:00:00Z")
    rows[2]["host"] = "codex"
    rows[3]["basis"] = "backfill"
    labels = [dict(make_label(r, acceptable=[INC], labeled_at=ts), basis="ai_model_reviewed") for r in rows]
    excluded = {rows[1]["occurrenceKey"]}
    data = study.compare([prior, *rows], labels, excluded, study.END)
    assert data["capturedEligible"] == data["reviewed"] == 2
    assert data["policies"]["incumbent"]["rawHits"] == 2
    assert data["result"] == "inconclusive" and not data["qualifyingCandidates"]
    assert study.compare(rows, labels, set(), study.START)["result"] == "collecting"


def test_retention_and_noise_gates_use_paired_cases_and_unknowns():
    ts = "2026-11-28T12:00:00Z"
    rows, labels = [], []
    for i in range(120):
        good = i < 70
        rec = make_record(
            i, score=5 if good else 2, choice=INC if good else "none", ts=ts, laya_revision=study.KEY[2]
        )
        rec.update(
            policySha256=study.KEY[0],
            instrumentSha256=study.KEY[1],
            host="claude",
            routerSourceSha256=study.ROUTER,
            indexSha256=study.INDEX,
        )
        rows.append(rec)
        labels.append(
            dict(make_label(rec, acceptable=[INC] if good else [], labeled_at=ts), basis="ai_model_reviewed")
        )
    result = study.compare(rows, labels, set(), study.END)
    assert result["result"] == "review_rules_only"
    assert result["policies"]["floor@3"]["retentionLower95"] == 1
    # Unknown outcomes on suppressed suggestions can erase the apparent advantage.
    assert study.compare(rows, labels[:-1], set(), study.END)["result"] == "inconclusive"


def test_rollout_requires_two_distinct_launches_same_release(tmp_path):
    from operational_rollout import Rollout, digest, publish

    cfg = {
        "release": "pinned",
        "releaseRoot": str(EVAL.parents[1]),
        "readerSha256": digest(EVAL / "receipt_snapshot.py"),
        "auditRoot": str(tmp_path),
        "pins": [],
    }
    rollout = Rollout(cfg)
    assert not rollout.active()
    mark = {"release": cfg["release"], "readerSha256": cfg["readerSha256"], "launch": "a"}
    for name in ("a", "duplicate"):
        publish(tmp_path / ("qualified-" + name + ".json"), mark)
    assert not rollout.active()
    publish(tmp_path / "qualified-other.json", dict(mark, release="old", launch="b"))
    assert not rollout.active()
    publish(tmp_path / "qualified-b.json", dict(mark, launch="b"))
    assert rollout.active()
    with pytest.raises(ValueError, match="unreviewed"):
        rollout.command(EVAL / "pilot_cycle.py", ["--shadow-only"])


def test_observer_refuses_replaced_file_and_research_scope_abbreviations(tmp_path):
    import os
    from operational_rollout import oracle_digest

    path = tmp_path / "receipt"
    path.write_bytes(b"{}")
    assert oracle_digest(path, 2) == (2, hashlib.sha256(b"{}").hexdigest())
    with pytest.raises(ValueError):
        oracle_digest(path, 1)
    path.unlink()
    os.mkfifo(path)
    with pytest.raises(ValueError, match="invalid manifest"):
        reader.open_manifest(path, "0" * 64, tmp_path)
    with pytest.raises(ValueError):
        oracle_digest(path, 128)
    with pytest.raises(ValueError, match="consumer root override refused"):
        reader.dispatch(tmp_path, tmp_path, {}, "pilot_cycle", ["--shadow-only", "--rece", "/other"])


def test_research_dispatch_uses_sealed_fingerprint_past_old_limit(tmp_path, monkeypatch):
    import decision_pilot
    import pilot_cycle

    assert hashlib.sha256(Path(pilot_cycle.__file__).read_bytes()).hexdigest() == (
        '669b5496264bac9d3d23a66138f56b9dbcb63d4fa54447fa347a1f7dde765e21')
    root = tmp_path / 'receipts'
    root.mkdir()
    for i in range(10001):
        (root / f'{i:064x}.json').write_text('{}')
    members = reader.scan(root)
    with pytest.raises(ValueError, match='input_inventory_ceiling'):
        pilot_cycle.bound_input_fingerprint(tmp_path / 'pilot', root)
    monkeypatch.setattr(decision_pilot, 'DEFAULT_ROOT', tmp_path)
    original = pilot_cycle.bound_input_fingerprint
    # Exercise real dispatch and imported coordinator; never run cycle or inference.
    monkeypatch.setattr(pilot_cycle, 'main', lambda: pilot_cycle.bound_input_fingerprint(tmp_path / 'pilot', root))
    monkeypatch.setattr(decision_pilot, 'inventory', decision_pilot.inventory)
    monkeypatch.setattr(sys, 'path', list(sys.path))
    monkeypatch.setattr(sys, 'argv', list(sys.argv))
    value = reader.dispatch(EVAL.parents[1], root, members, 'pilot_cycle', ['--shadow-only'])
    assert isinstance(value, str) and len(value) == 64
    assert pilot_cycle.bound_input_fingerprint is original


def test_fingerprint_parity_all_inputs_and_snapshot_growth(tmp_path, monkeypatch):
    import pilot_cycle as cycle

    reader.research_sources(EVAL.parents[1])
    root, receipts = tmp_path / 'pilot', tmp_path / 'receipts'
    directories = [receipts, tmp_path / 'task-context', tmp_path / 'request-snapshots',
                   tmp_path / 'task-context-holds', tmp_path / 'consultations',
                   *[root / 'v2' / n for n in ('observations', 'results', 'outcomes')]]
    for index, directory in enumerate(directories):
        directory.mkdir(parents=True)
        (directory / f'{index:064x}.json').write_text('{"original":true}')
    # Includes every original directory and uses the unchanged hash-verified function as oracle.
    members = reader.scan(receipts)
    old = cycle.bound_input_fingerprint(root, receipts)
    assert reader.research_fingerprint(cycle, root, receipts, members) == old
    for directory in directories[1:]:
        p = directory / 'extra.json'
        p.write_text('{}')
        assert reader.research_fingerprint(cycle, root, receipts, members) == cycle.bound_input_fingerprint(root, receipts)
        assert reader.research_fingerprint(cycle, root, receipts, members) != old
        p.unlink()
    # Same sealed cohort despite later arrival; live-directory oracle intentionally differs.
    (receipts / ('f' * 64 + '.json')).write_text('{}')
    assert reader.research_fingerprint(cycle, root, receipts, members) == old
    assert cycle.bound_input_fingerprint(root, receipts) != old
    assert len(reader.scan(receipts, members)) == 1
    snapshots = directories[2]
    for i in range(10001):
        (snapshots / f'{i:064x}.json').write_text('{}')
    with pytest.raises(ValueError, match='input_inventory_ceiling'):
        cycle.bound_input_fingerprint(root, receipts)
    assert len(reader.research_fingerprint(cycle, root, receipts, members)) == 64
    monkeypatch.setattr(reader, 'LIMIT', 10000)
    with pytest.raises(ValueError, match='fingerprint_inventory_limit'):
        reader.research_fingerprint(cycle, root, receipts, members)


def test_fingerprint_filesystem_states_and_budgets(tmp_path, monkeypatch):
    import os
    import pilot_cycle as cycle

    root, receipts, context = tmp_path / 'pilot', tmp_path / 'receipts', tmp_path / 'task-context'
    receipts.mkdir()
    context.mkdir()
    p = context / 'file.json'
    p.write_bytes(b'{}')
    (context / 'directory.json').mkdir()
    (context / 'dangling.json').symlink_to(tmp_path / 'absent')
    (tmp_path / 'consultations').symlink_to(context)
    assert reader.research_fingerprint(cycle, root, receipts, {}) == cycle.bound_input_fingerprint(root, receipts)
    import io
    original_io = io.open
    original = os.open
    def deny_original(path, *args, **kwargs):
        if path == p:
            raise PermissionError()
        return original_io(path, *args, **kwargs)
    def deny_file(path, flags, *args, **kwargs):
        if str(path) == 'file.json' or path == p:
            raise PermissionError()
        return original(path, flags, *args, **kwargs)
    with monkeypatch.context() as patch:
        patch.setattr(os, 'open', deny_file)
        patch.setattr(io, 'open', deny_original)
        value = reader.research_fingerprint(cycle, root, receipts, {})
        assert value == cycle.bound_input_fingerprint(root, receipts)
    with monkeypatch.context() as patch:
        patch.setattr(reader, 'BYTE_LIMIT', 1)
        with pytest.raises(ValueError, match='fingerprint_byte_limit'):
            reader.research_fingerprint(cycle, root, receipts, {})
    with monkeypatch.context() as patch:
        patch.setattr(reader, 'FINGERPRINT_FILE_LIMIT', 1)
        with pytest.raises(ValueError, match='input_fingerprint_too_large'):
            reader.research_fingerprint(cycle, root, receipts, {})
    os.mkfifo(context / 'pipe.json')
    with pytest.raises(ValueError, match='fingerprint_special_file'):
        reader.research_fingerprint(cycle, root, receipts, {})


def test_research_fingerprint_rechecks_sealed_members(tmp_path, monkeypatch):
    import pilot_cycle as cycle

    receipts = tmp_path / 'receipts'
    receipts.mkdir()
    p = receipts / ('a' * 64 + '.json')
    p.write_text('{}')
    members = reader.scan(receipts)
    p.write_text('{"new":1}')
    with pytest.raises(ValueError, match='sealed receipt changed'):
        reader.research_fingerprint(cycle, tmp_path / 'pilot', receipts, members)
    p.unlink()
    with pytest.raises(FileNotFoundError):
        reader.research_fingerprint(cycle, tmp_path / 'pilot', receipts, members)
    target = tmp_path / 'target'
    target.write_text('{}')
    p.symlink_to(target)
    with pytest.raises(OSError):
        reader.research_fingerprint(cycle, tmp_path / 'pilot', receipts, members)
    p.unlink()
    p.write_text('{}')
    alias = tmp_path / 'alias'
    alias.symlink_to(receipts)
    with pytest.raises(OSError):
        reader.research_fingerprint(cycle, tmp_path / 'pilot', alias, members)
    with monkeypatch.context() as patch:
        patch.setattr(reader, 'BYTE_LIMIT', 1)
        with pytest.raises(ValueError, match='receipt inventory byte limit'):
            reader.research_fingerprint(cycle, tmp_path / 'pilot', receipts, members)
    ticks = iter([0, 31])
    monkeypatch.setattr(reader.time, 'monotonic', lambda: next(ticks))
    with pytest.raises(ValueError, match='deadline'):
        reader.research_fingerprint(cycle, tmp_path / 'pilot', receipts, members)


def test_duplicate_manifest_keys_and_research_source_gate(tmp_path, capsys):
    import pilot_cycle

    p = tmp_path / 'manifest'
    key = 'a' * 64
    raw = json.dumps({'schema':reader.SCHEMA, 'receipts':str(tmp_path.absolute())})[:-1] + ',"members":{"' + key + '":"' + key + '","' + key + '":"' + key + '"}}'
    p.write_text(raw)
    with pytest.raises(ValueError, match='duplicate_manifest_key'):
        reader.open_manifest(p, hashlib.sha256(raw.encode()).hexdigest(), tmp_path)
    p.write_text(json.dumps({'schema':reader.SCHEMA,'receipts':str(tmp_path.absolute()),'members':{key:key,key.upper():key}}))
    with pytest.raises(ValueError, match='invalid manifest members'):
        reader.open_manifest(p, hashlib.sha256(p.read_bytes()).hexdigest(), tmp_path)
    original = pilot_cycle.bound_input_fingerprint
    assert reader.dispatch(tmp_path, tmp_path, {}, 'pilot_cycle', ['--shadow-only']) == 1
    assert json.loads(capsys.readouterr().out)['reason'] == 'research_source_mismatch'
    assert pilot_cycle.bound_input_fingerprint is original


def test_dispatch_scope_refusal_and_failure_json(tmp_path, monkeypatch, capsys):
    import decision_pilot
    import pilot_cycle

    receipts = tmp_path / 'receipts'
    receipts.mkdir()
    monkeypatch.setattr(decision_pilot, 'DEFAULT_ROOT', tmp_path)
    monkeypatch.setattr(decision_pilot, 'inventory', decision_pilot.inventory)
    monkeypatch.setattr(sys, 'path', list(sys.path))
    monkeypatch.setattr(sys, 'argv', list(sys.argv))
    original = pilot_cycle.bound_input_fingerprint
    other = tmp_path / 'other'
    monkeypatch.setattr(pilot_cycle, 'main', lambda: pilot_cycle.bound_input_fingerprint(tmp_path / 'pilot', other))
    assert reader.dispatch(EVAL.parents[1], receipts, {}, 'pilot_cycle', ['--shadow-only']) == 1
    assert json.loads(capsys.readouterr().out)['reason'] == 'sealed_receipts_root_mismatch'
    assert pilot_cycle.bound_input_fingerprint is original
    monkeypatch.setattr(decision_pilot, 'main', lambda: pilot_cycle.bound_input_fingerprint is original)
    assert reader.dispatch(EVAL.parents[1], receipts, {}, 'decision_pilot', ['report']) is True
    context = tmp_path / 'task-context'
    context.mkdir()
    (context / 'file.json').write_text('{}')
    monkeypatch.setattr(reader, 'BYTE_LIMIT', 1)
    monkeypatch.setattr(pilot_cycle, 'main', lambda: pilot_cycle.bound_input_fingerprint(tmp_path / 'pilot', receipts))
    assert reader.dispatch(EVAL.parents[1], receipts, {}, 'pilot_cycle', ['--shadow-only']) == 1
    assert json.loads(capsys.readouterr().out) == {'status':'unavailable','stage':'fingerprint','reason':'fingerprint_byte_limit'}
    assert pilot_cycle.bound_input_fingerprint is original


def test_fingerprint_unreadable_directory_fails_closed(tmp_path, monkeypatch):
    import os
    import pilot_cycle

    receipts = tmp_path / 'receipts'
    receipts.mkdir()
    context = tmp_path / 'task-context'
    context.mkdir()
    original = os.open
    def denied(path, *args, **kwargs):
        if path == context:
            raise PermissionError()
        return original(path, *args, **kwargs)
    monkeypatch.setattr(os, 'open', denied)
    with pytest.raises(PermissionError):
        reader.research_fingerprint(pilot_cycle, tmp_path / 'pilot', receipts, {})


def test_pinned_coordinator_call_contract():
    import ast
    import pilot_cycle

    reader.research_sources(EVAL.parents[1])
    tree = ast.parse(Path(pilot_cycle.__file__).read_text())
    refs = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == 'bound_input_fingerprint']
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and n.func in refs]
    assert len(refs) == len(calls) == 1
    assert [n.id for n in calls[0].args] == ['root', 'receipts'] and not calls[0].keywords
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    options = [n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
               and n.func.attr == 'add_argument' and n.args and isinstance(n.args[0], ast.Constant)
               and n.args[0].value in ('--root', '--receipts')]
    invokes = [n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'cycle']
    assert len(invokes) == 1
    assert [ast.unparse(n) for n in invokes[0].args[:2]] == ['args.root', 'args.receipts']
    assert len(options) == 2
    assert all(any(k.arg == 'type' and isinstance(k.value, ast.Name) and k.value.id == 'Path'
                   for k in n.keywords) for n in options)


def test_fingerprint_code_survives_coordinator_catch(tmp_path, monkeypatch, capsys):
    import decision_pilot
    import pilot_cycle

    receipts = tmp_path / 'receipts'
    receipts.mkdir()
    context = tmp_path / 'task-context'
    context.mkdir()
    (context / 'file.json').write_text('{}')
    monkeypatch.setattr(decision_pilot, 'DEFAULT_ROOT', tmp_path)
    monkeypatch.setattr(decision_pilot, 'inventory', decision_pilot.inventory)
    monkeypatch.setattr(sys, 'path', list(sys.path))
    monkeypatch.setattr(sys, 'argv', list(sys.argv))
    monkeypatch.setattr(reader, 'BYTE_LIMIT', 1)
    def catches_error():
        try:
            pilot_cycle.bound_input_fingerprint(tmp_path / 'pilot', receipts)
        except ValueError:
            print('{"reason":"coordinator_contract_failure"}')
            return 1
    monkeypatch.setattr(pilot_cycle, 'main', catches_error)
    assert reader.dispatch(EVAL.parents[1], receipts, {}, 'pilot_cycle', ['--shadow-only']) == 1
    assert json.loads(capsys.readouterr().out) == {'status':'unavailable','stage':'fingerprint','reason':'fingerprint_byte_limit'}


@pytest.mark.parametrize('flag', ['--rece', '--roo=/x', '--r'])
def test_labeler_root_abbreviations_refused(tmp_path, flag):
    with pytest.raises(ValueError, match='root override refused'):
        reader.dispatch(tmp_path, tmp_path, {}, 'pilot_autolabel', ['run', flag])


@pytest.mark.parametrize('relative', list(reader.RESEARCH_SOURCES))
@pytest.mark.parametrize('kind', ['changed', 'symlink'])
def test_present_source_mismatch_refuses_consumer(tmp_path, capsys, relative, kind):
    import shutil
    import pilot_cycle

    for name in reader.RESEARCH_SOURCES:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(EVAL.parents[1] / name, target)
    target = tmp_path / relative
    if kind == 'changed':
        target.write_text(target.read_text() + '\n')
    else:
        target.unlink()
        target.symlink_to(EVAL.parents[1] / relative)
    original = pilot_cycle.bound_input_fingerprint
    assert reader.dispatch(tmp_path, tmp_path, {}, 'pilot_cycle', ['--shadow-only']) == 1
    assert json.loads(capsys.readouterr().out)['reason'] == 'research_source_mismatch'
    assert pilot_cycle.bound_input_fingerprint is original


def test_imported_module_path_mismatch_is_not_patched(tmp_path, monkeypatch, capsys):
    import decision_pilot
    import pilot_cycle

    receipts = tmp_path / 'receipts'
    receipts.mkdir()
    monkeypatch.setattr(decision_pilot, 'DEFAULT_ROOT', tmp_path)
    monkeypatch.setattr(decision_pilot, 'inventory', decision_pilot.inventory)
    monkeypatch.setattr(sys, 'path', list(sys.path))
    monkeypatch.setattr(pilot_cycle, '__file__', str(tmp_path / 'other.py'))
    original = pilot_cycle.bound_input_fingerprint
    assert reader.dispatch(EVAL.parents[1], receipts, {}, 'pilot_cycle', ['--shadow-only']) == 1
    assert json.loads(capsys.readouterr().out)['reason'] == 'research_source_mismatch'
    assert pilot_cycle.bound_input_fingerprint is original


def test_post_import_source_change_is_not_patched(tmp_path, monkeypatch, capsys):
    import decision_pilot
    import pilot_cycle

    receipts = tmp_path / 'receipts'
    receipts.mkdir()
    monkeypatch.setattr(decision_pilot, 'DEFAULT_ROOT', tmp_path)
    monkeypatch.setattr(decision_pilot, 'inventory', decision_pilot.inventory)
    monkeypatch.setattr(sys, 'path', list(sys.path))
    checks = []
    def sources(runtime):
        checks.append(runtime)
        if len(checks) == 2:
            raise OSError('private path must not escape')
    monkeypatch.setattr(reader, 'research_sources', sources)
    original = pilot_cycle.bound_input_fingerprint
    assert reader.dispatch(EVAL.parents[1], receipts, {}, 'pilot_cycle', ['--shadow-only']) == 1
    assert len(checks) == 2
    assert json.loads(capsys.readouterr().out) == {
        'status': 'unavailable', 'stage': 'consumer', 'reason': 'research_source_mismatch'}
    assert pilot_cycle.bound_input_fingerprint is original


def test_socket_sibling_fails_closed(tmp_path, monkeypatch):
    import socket
    import pilot_cycle

    receipts = tmp_path / 'receipts'
    receipts.mkdir()
    context = tmp_path / 'task-context'
    context.mkdir()
    monkeypatch.chdir(context)
    with socket.socket(socket.AF_UNIX) as sock:
        sock.bind('socket.json')
        with pytest.raises(ValueError, match='fingerprint_special_file'):
            reader.research_fingerprint(pilot_cycle, tmp_path / 'pilot', receipts, {})
