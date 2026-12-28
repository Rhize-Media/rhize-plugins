"""Scheduled and native request provenance through the shared recorder."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / 'rhize-context-manager/scripts'
sys.path.insert(0, str(SCRIPTS))
import workflow_selection as workflow
import workflow_context_packet as packet
from workflow_task_context import load_context, receipt_for
from decision_pilot import enqueue_v2

CONFIG = {'schemaVersion': 1, 'enabled': True,
          'decisionPilot': {'enabled': True, 'mode': 'shadow', 'cohort': 'v2'}}


def submit(root, turn, *, direct=False, session='one', host='codex'):
    data = {'prompt': 'Review scheduled work\npassword: private-fixture-value',
            'session_id': session, 'turn_id': turn}
    if direct:
        return workflow.opportunity(data, host, root, CONFIG)[0]['opportunityId']
    config = root.parent / 'config.json'
    config.write_text(json.dumps(CONFIG))
    result = cli(root, 'hook', '--host', host, '--config', str(config), data=data)
    assert 'private-fixture-value' not in result.stdout
    return workflow.digest(f'{host}:{session}:{turn}')


def cli(root, *args, data=None, ok=True):
    result = subprocess.run([sys.executable, str(SCRIPTS / 'workflow_selection.py'), '--root', str(root), *args],
                            input=json.dumps(data), text=True, capture_output=True, timeout=10)
    assert result.returncode == (0 if ok else 1), result.stderr
    return result


def record(root, identity, *links, kind='status', ok=True):
    return cli(root, 'context', '--id', identity, '--event-kind', kind, '--action', 'review',
               '--domain', 'operations', *(v for link in links for v in ('--context-id', link)), ok=ok)


def test_direct_scheduled_reference_never_becomes_native_text(tmp_path):
    root = tmp_path / 'receipts'
    prior = submit(root, 'scheduled', direct=True)
    path = tmp_path / 'request-context/submissions' / (prior + '.json')
    original = path.read_bytes()
    assert b'private-fixture-value' not in original and path.stat().st_mode & 0o777 == 0o600
    assert packet.load_request_snapshot(root, prior) is None
    record(root, prior, kind='scheduled')
    assert submit(root, 'scheduled', direct=True) == submit(root, 'scheduled') == prior
    assert path.read_bytes() == original and packet.load_request_snapshot(root, prior) is None
    current = submit(root, 'followup')
    record(root, current, prior)
    assert load_context(root, current)['eventKind'] == 'status'
    assert (tmp_path / 'pilot/v2/observations' / (current + '.json')).exists()
    with pytest.raises(ValueError, match='non_native'):
        packet.load_request_context(root, current)


def test_missing_enum_preserves_current_and_stops_cascade(tmp_path):
    root = tmp_path / 'receipts'
    earlier = submit(root, 'earlier')
    current = submit(root, 'current')
    result = record(root, current, earlier, kind='changed_intent')
    assert json.loads(result.stdout)['requestContextStatus'] == 'incomplete'
    assert 'layaAdvice' not in result.stdout and earlier not in result.stderr
    assert not (tmp_path / 'pilot/v2/observations' / (current + '.json')).exists()
    context = load_context(root, current)
    assert context['eventKind'] == 'changed_intent'
    from decision_pilot_v2 import joined
    row = next(row for row in joined(tmp_path / 'pilot', root) if row['id'] == current)
    assert row['bucket'] == 'held' and row['reason'] == 'request_context_incomplete'
    with pytest.raises(ValueError, match='incomplete'):
        packet.load_request_context(root, current)
    with pytest.raises(ValueError, match='incomplete'):
        enqueue_v2(context, receipt_for(root, current), tmp_path / 'pilot', spawn=False, receipts=root)
    record(root, current, kind='changed_intent', ok=False)
    record(root, earlier)
    assert 'incomplete' in record(root, current, earlier, kind='changed_intent').stdout
    following = submit(root, 'following')
    record(root, following, current)
    assert packet.load_request_context(root, following)['preceding'][0]['opportunityId'] == current


def test_prior_legacy_absence_and_crash_between_link_and_enum(tmp_path):
    root = tmp_path / 'receipts'
    old, _ = workflow.opportunity({'prompt': 'old', 'session_id': 'one', 'turn_id': 'old'}, 'codex', root, {})
    old.update(decisionPilot='shadow-v2', selectorDigest=workflow.digest('previous release'))
    prior = old['opportunityId']
    (root / (prior + '.json')).write_text(json.dumps(old))
    record(root, prior, kind='scheduled')
    earlier = submit(root, 'other')
    record(root, earlier)
    current = submit(root, 'current')
    packet.capture_request_context(root, current, [prior, earlier])
    assert load_context(root, current) is None
    record(root, current, ok=False)
    record(root, current, earlier, ok=False)
    assert load_context(root, current) is None
    assert 'incomplete' in record(root, current, prior, earlier).stdout
    (tmp_path / 'request-context').mkdir(exist_ok=True)
    (tmp_path / 'request-context' / (current + '.json')).write_text('{}')
    record(root, current, prior, earlier, ok=False)


@pytest.mark.parametrize('damage', ['delete', 'tamper', 'strip', 'downgrade', 'legacy_state', 'other_host',
                                    'other_session', 'future', 'hold', 'non_scheduled', 'deleted_enum'])
def test_invalid_prior_never_degrades_to_missing(tmp_path, damage):
    root = tmp_path / 'receipts'
    missing = submit(root, 'missing')
    prior = submit(root, 'prior', direct=True, host='claude' if damage == 'other_host' else 'codex',
                   session='two' if damage == 'other_session' else 'one')
    record(root, prior, kind='status' if damage == 'non_scheduled' else 'scheduled')
    current = submit(root, 'current')
    path = tmp_path / packet.SUBMISSIONS / (prior + '.json')
    if damage == 'delete':
        path.unlink()
    if damage == 'tamper':
        path.write_text(path.read_text().replace('Review scheduled', 'Wrong'))
    if damage == 'deleted_enum':
        (tmp_path / 'task-context' / (prior + '.json')).unlink()
    if damage == 'hold':
        from workflow_task_context import hold_context
        hold_context(root, prior, 'duplicate_context', workflow.digest('fixture'))
    if damage in ('strip', 'downgrade', 'legacy_state', 'future'):
        receipt = receipt_for(root, prior)
        if damage in ('strip', 'downgrade'):
            del receipt['requestCapture']
        if damage in ('downgrade', 'legacy_state'):
            receipt['schemaVersion'] = workflow.SCHEMA
        if damage == 'future':
            receipt['observedAt'] = '2099-01-01T00:00:00+00:00'
        (root / (prior + '.json')).write_text(json.dumps(receipt))
    result = record(root, current, missing, prior, ok=False)
    assert result.stderr.strip() == 'ERROR: request_context_unavailable'
    assert 'requestLinks' not in receipt_for(root, current)
    assert load_context(root, current) is None


def test_failed_capture_is_terminal_and_non_native_orphans_are_inert(tmp_path, monkeypatch, capsys):
    root = tmp_path / 'receipts'
    import pilot_redaction
    def fail(*args):
        raise ValueError('private-fixture-value')
    with monkeypatch.context() as m:
        m.setattr(pilot_redaction, 'sanitize', fail)
        prior = submit(root, 'failed', direct=True)
    assert capsys.readouterr().err.strip() == 'request_capture_unavailable'
    assert receipt_for(root, prior)['requestCapture'] == {'kind': 'capture_failed'}
    record(root, prior, kind='scheduled')
    current = submit(root, 'current')
    (tmp_path / 'request-snapshots' / (prior + '.json')).write_text('{}')
    assert submit(root, 'failed', direct=True) == prior
    assert packet.load_request_snapshot(root, prior) is None
    assert 'incomplete' in record(root, current, prior).stdout
    assert submit(root, 'current', direct=True) == current
    directory = tmp_path / packet.SUBMISSIONS
    directory.mkdir(parents=True, exist_ok=True)
    (directory / (current + '.json')).write_text('{}')
    assert packet.load_request_snapshot(root, current)['captureOrigin'] == 'native_hook'


def test_concurrent_context_writers_freeze_only_one_set(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    root = tmp_path / 'receipts'
    ids = [submit(root, turn) for turn in ('one', 'two')]
    current = submit(root, 'current')
    def attempt(prior):
        try:
            packet.capture_request_context(root, current, [prior])
        except (BlockingIOError, ValueError):
            return None
        return prior
    with ThreadPoolExecutor(2) as pool:
        winners = [identity for identity in pool.map(attempt, ids) if identity]
    assert len(winners) == 1
    assert receipt_for(root, current)['requestLinks']['links'][0]['opportunityId'] == winners[0]


def test_racing_hook_and_direct_never_share_a_slot(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    root = tmp_path / 'receipts'
    data = {'prompt': 'Run checks', 'session_id': 'one', 'turn_id': 'same'}
    def attempt(native):
        try:
            return workflow.opportunity(data, 'codex', root, CONFIG, native_hook=native)[1]
        except BlockingIOError:
            return False
    with ThreadPoolExecutor(2) as pool:
        assert sum(pool.map(attempt, [True, False])) == 1
    identity = workflow.digest('codex:one:same')
    kind = packet.capture_kind(receipt_for(root, identity))
    assert kind in ('native_hook', 'direct_submission')
    assert bool(packet.load_request_snapshot(root, identity)) == (kind == 'native_hook')
    assert (tmp_path / packet.SUBMISSIONS / (identity + '.json')).exists() == (kind == 'direct_submission')
