"""Private, redacted native requests; never model scoring input or authority."""
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import uuid

from workflow_selection import CAPTURE_SCHEMA, SCHEMA as LEGACY_SCHEMA, digest, locked_update
from workflow_task_context import load_context, read_evidence, receipt_for, source_binding

SCHEMA = 'rhize-workflow-request-snapshot-v1'
LINK_SCHEMA = 'rhize-workflow-request-context-v1'
SUBMISSION_SCHEMA = 'rhize-workflow-direct-submission-v1'
SUBMISSIONS = 'request-context/submissions'
BOUND_LINK_SCHEMA = 'rhize-workflow-request-context-v2'
MAX_PACKET = 131072
SNAPSHOT_FIELDS = {'schemaVersion', 'opportunityId', 'sourceBindingSha256', 'sessionHash',
                   'promptHash', 'selectorDigest', 'receiptObservedAt', 'capturedAt',
                   'originalRequest', 'requestTruncated', 'sanitizedRequestSha256',
                   'transcriptPath', 'captureOrigin', 'operationalKind', 'snapshotSha256'}


def _sha(value, field):
    return digest(json.dumps({k: v for k, v in value.items() if k != field},
                            sort_keys=True, separators=(',', ':')))


def _read(path):
    _safe_parent(path.parent)
    value = json.loads(read_evidence(path, MAX_PACKET))
    if not isinstance(value, dict):
        raise ValueError('request_snapshot_invalid')
    return value


def _safe_parent(path):
    if path.resolve() != path.absolute():
        raise ValueError('request_snapshot_source_invalid')


def _time(value):
    if not isinstance(value, str):
        raise ValueError('request_snapshot_time_invalid')
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError('request_snapshot_time_invalid')
    return stamp.timestamp()


def _before_context(receipts, identity, captured_at):
    for directory, field in (('task-context', 'recordedAt'), ('pilot/v2/observations', 'createdAt')):
        path = Path(receipts).parent / directory / (identity + '.json')
        if path.exists():
            recorded = _read(path)[field]
            stamp = _time(recorded) if field == 'recordedAt' else recorded
            if type(stamp) not in (int, float) or not math.isfinite(stamp) or captured_at > stamp:
                raise ValueError('request_snapshot_post_decision')


def capture_kind(receipt):
    if (receipt['schemaVersion'] == LEGACY_SCHEMA and 'requestCapture' not in receipt
            and receipt['selectorDigest'] != digest(Path(__file__).with_name('workflow_selection.py').read_bytes())):
        return 'legacy'
    state = receipt.get('requestCapture')
    if receipt['schemaVersion'] == CAPTURE_SCHEMA and isinstance(state, dict):
        if state == {'kind': 'capture_failed'}:
            return 'capture_failed'
        if (set(state) == {'kind', 'sha256'} and state['kind'] in ('native_hook', 'direct_submission')
                and re.fullmatch('[0-9a-f]{64}', state['sha256'])):
            return state['kind']
    raise ValueError('request_snapshot_binding_mismatch')


def load_request_snapshot(receipts, identity):
    return _load_capture(receipts, identity, direct=False)


def _load_capture(receipts, identity, *, direct):
    from pilot_redaction import PROMPT_LIMIT
    receipt = receipt_for(receipts, identity)
    kind = capture_kind(receipt)
    expected = 'direct_submission' if direct else 'native_hook'
    if kind != expected and (direct or kind != 'legacy'):
        return None
    path = Path(receipts).parent / (SUBMISSIONS if direct else 'request-snapshots') / (identity + '.json')
    _safe_parent(path.parent)
    if kind == 'legacy' and not path.exists() and not path.is_symlink():
        return None
    value = _read(path)
    field = 'submittedText' if direct else 'originalRequest'
    if (set(value) != (SNAPSHOT_FIELDS - {'originalRequest'}) | {field} or
            value['schemaVersion'] != (SUBMISSION_SCHEMA if direct else SCHEMA) or
            value['snapshotSha256'] != _sha(value, 'snapshotSha256') or
            value['opportunityId'] != identity or value['sourceBindingSha256'] != source_binding(receipt) or
            any(value[k] != receipt[k] for k in ('sessionHash', 'promptHash', 'selectorDigest')) or
            value['receiptObservedAt'] != receipt['observedAt'] or
            value['captureOrigin'] != expected or
            (direct and (value['transcriptPath'] is not None or value['operationalKind'] is not None)) or
            value['operationalKind'] not in (None, 'background_observer') or
            not isinstance(value[field], str) or
            len(value[field]) > PROMPT_LIMIT + len('\n[TRUNCATED: more source context exists]') or
            type(value['requestTruncated']) is not bool or
            value['sanitizedRequestSha256'] != digest(value[field]) or
            (value['transcriptPath'] is not None and
             (not isinstance(value['transcriptPath'], str) or len(value['transcriptPath']) > 4096))):
        raise ValueError('request_snapshot_binding_mismatch')
    captured = _time(value['capturedAt'])
    if captured < _time(receipt['observedAt']):
        raise ValueError('request_snapshot_time_invalid')
    _before_context(receipts, identity, captured)
    if kind != 'legacy' and value['snapshotSha256'] != receipt['requestCapture']['sha256']:
        raise ValueError('request_snapshot_binding_mismatch')
    return value


def native_observer(payload, host, env=None):
    """Require the existing ECC launcher contract AND its dedicated native source."""
    env = os.environ if env is None else env
    if host != 'claude' or env.get('ECC_SKIP_OBSERVE') != '1' or env.get('ECC_HOOK_PROFILE') != 'minimal':
        return False
    home = Path.home()
    observer_root = home / '.local/share/ecc-homunculus'
    session = payload.get('session_id')
    try:
        cwd = Path(payload['cwd'])
        allowed_cwd = cwd == observer_root or (cwd.parent == observer_root / 'projects' and
                                              re.fullmatch(r'[0-9a-f]{12}', cwd.name))
        if str(uuid.UUID(session)) != session or not allowed_cwd or not cwd.is_dir() or cwd.resolve() != cwd:
            return False
        transcript = Path(payload['transcript_path'])
        project = home / '.claude/projects' / re.sub(r'[^a-zA-Z0-9]', '-', str(cwd))
        if transcript != project / (session + '.jsonl') or transcript.resolve() != transcript:
            return False
        raw = read_evidence(transcript, 1024 * 1024)
        for line in raw.splitlines():
            row = json.loads(line)
            content = row.get('message', {}).get('content')
            if isinstance(content, list):
                content = '\n'.join(b['text'] for b in content if isinstance(b, dict) and b.get('type') == 'text')
            if (row.get('type') == 'user' and row.get('isSidechain') is False and row.get('isMeta') is not True and
                    row.get('sessionId') == session and row.get('cwd') == str(cwd) and
                    isinstance(content, str) and digest(content) == digest(payload['prompt'])):
                return True
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False
    return False


def _capture_value(receipt, payload, native):
    from pilot_redaction import sanitize, PROMPT_LIMIT
    identity = receipt['opportunityId']
    if (digest(payload['prompt']) != receipt['promptHash'] or
            digest(payload.get('session_id') or payload.get('thread_id')) != receipt['sessionHash']):
        raise ValueError('request_snapshot_binding_mismatch')
    text, truncated = sanitize(payload['prompt'], PROMPT_LIMIT)
    transcript = payload.get('transcript_path') if native else None
    if transcript is not None and (not isinstance(transcript, str) or len(transcript) > 4096):
        raise ValueError('request_snapshot_source_invalid')
    value = {'schemaVersion': SCHEMA if native else SUBMISSION_SCHEMA, 'opportunityId': identity,
             'sourceBindingSha256': source_binding(receipt),
             **{k: receipt[k] for k in ('sessionHash', 'promptHash', 'selectorDigest')},
             'receiptObservedAt': receipt['observedAt'], 'capturedAt': datetime.now(timezone.utc).isoformat(),
             ('originalRequest' if native else 'submittedText'): text, 'requestTruncated': truncated,
             'sanitizedRequestSha256': digest(text), 'transcriptPath': transcript,
             'captureOrigin': 'native_hook' if native else 'direct_submission',
             'operationalKind': 'background_observer' if native and native_observer(payload, receipt['host']) else None}
    value['snapshotSha256'] = _sha(value, 'snapshotSha256')
    return value


def capture_fresh(receipts, receipt, payload, native):
    """Under the receipt lock. An orphan after interruption can never be adopted."""
    identity = receipt['opportunityId']
    directory = Path(receipts).parent / ('request-snapshots' if native else SUBMISSIONS)
    _safe_parent(directory)
    if not native:
        directory.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    value = _capture_value(receipt, payload, native)
    def create(old):
        if old is not None or _started(receipts, receipt):
            raise ValueError('request_snapshot_conflict')
        return value, True
    locked_update(directory, identity, create)
    return {'kind': value['captureOrigin'], 'sha256': value['snapshotSha256']}


def _started(receipts, receipt):
    return (receipt.get('selection') is not None or receipt.get('terminalStatus') is not None or
            any(os.path.lexists(Path(receipts).parent / d / (receipt['opportunityId'] + '.json'))
                for d in ('task-context', 'consultations', 'pilot/v2/observations', 'task-context-holds')))


def capture_request_snapshot(receipts, receipt, payload):
    """Compatibility for callers sealing pre-versioned native receipts."""
    identity = receipt['opportunityId']
    _safe_parent(Path(receipts).parent / 'request-snapshots')
    value = _capture_value(receipt, payload, True)
    result = None
    def seal(current):
        nonlocal result
        prior = load_request_snapshot(receipts, identity)
        if prior is not None:
            if any(prior[k] != value[k] for k in SNAPSHOT_FIELDS - {'capturedAt', 'snapshotSha256'}):
                raise ValueError('request_snapshot_conflict')
            result = prior
            return current, False
        if _started(receipts, current) or capture_kind(current) != 'legacy':
            raise ValueError('request_snapshot_post_decision')
        if current != receipt:
            raise ValueError('request_snapshot_binding_mismatch')
        result = locked_update(Path(receipts).parent / 'request-snapshots', identity,
                               lambda old: (old, False) if old is not None else (value, True))[0]
        return current, False
    locked_update(Path(receipts), identity, seal)
    return result


def _linked_snapshot(receipts, receipt, identity, *, allow_gap=False):
    earlier = receipt_for(receipts, identity)
    if (earlier['sessionHash'] != receipt['sessionHash'] or earlier['host'] != receipt['host'] or
            _time(earlier['observedAt']) >= _time(receipt['observedAt'])):
        raise ValueError('request_context_binding_mismatch')
    for directory in ('task-context', 'task-context-holds'):
        path = Path(receipts).parent / directory / (identity + '.json')
        _safe_parent(path.parent)
        if path.is_symlink():
            raise ValueError('request_context_binding_mismatch')
    context = load_context(receipts, identity)
    kind = capture_kind(earlier)
    linked = load_request_snapshot(receipts, identity)
    if context and linked:
        return linked
    if not allow_gap:
        raise ValueError('request_context_binding_mismatch')
    reason = 'missing_snapshot'
    if context is None:
        if kind == 'direct_submission':
            path = Path(receipts).parent / SUBMISSIONS / (identity + '.json')
            _safe_parent(path.parent)
            if path.is_symlink() or not path.is_file():
                raise ValueError('request_context_binding_mismatch')
        if (earlier.get('contextCaptureStatus') == 'captured' or
                any(os.path.lexists(Path(receipts).parent / d / (identity + '.json'))
                    for d in ('consultations', 'pilot/v2/observations'))):
            raise ValueError('request_context_binding_mismatch')
        reason = 'missing_enum'
    elif kind == 'direct_submission':
        if context['eventKind'] != 'scheduled':
            raise ValueError('request_context_binding_mismatch')
        _load_capture(receipts, identity, direct=True)
        reason = 'scheduled_submission'
    # Depth one only. Never copy caller-supplied text or the prior's own links.
    return {'opportunityId': identity, 'sourceBindingSha256': source_binding(earlier),
            'receiptObservedAt': earlier['observedAt'], 'reason': reason,
            'snapshotSha256': linked['snapshotSha256'] if linked else earlier.get('requestCapture', {}).get('sha256')}


def link_status(receipts, receipt, context_ids=None):
    """Check the authoritative exceptional link record, including on direct API retries."""
    if 'requestLinks' not in receipt:
        return None
    value = receipt['requestLinks']
    identity = receipt['opportunityId']
    path = Path(receipts).parent / 'request-context' / (identity + '.json')
    _safe_parent(path.parent)
    current = load_request_snapshot(receipts, identity)
    if (os.path.lexists(path) or not current or not isinstance(value, dict) or
            set(value) != {'schemaVersion', 'opportunityId', 'snapshotSha256', 'links', 'capturedAt', 'contextSha256'} or
            value['schemaVersion'] != BOUND_LINK_SCHEMA or value['opportunityId'] != identity or
            value['contextSha256'] != _sha(value, 'contextSha256') or
            value['snapshotSha256'] != current['snapshotSha256'] or not isinstance(value['links'], list)):
        raise ValueError('request_context_binding_mismatch')
    captured = _time(value['capturedAt'])
    if captured < _time(current['capturedAt']):
        raise ValueError('request_snapshot_time_invalid')
    _before_context(receipts, identity, captured)
    links = value['links']
    ids = [link['opportunityId'] for link in links]
    if not 1 <= len(ids) <= 4 or len(set(ids)) != len(ids) or (context_ids is not None and ids != list(context_ids)):
        raise ValueError('request_context_conflict')
    incomplete = False
    for link in links:
        prior = _linked_snapshot(receipts, receipt, link['opportunityId'], allow_gap=True)
        if link.get('reason') in ('missing_enum', 'missing_snapshot'):
            # Late evidence can never upgrade a frozen gap.
            incomplete = True
            if (prior['sourceBindingSha256'] != link['sourceBindingSha256'] or
                    (link['snapshotSha256'] and prior['snapshotSha256'] != link['snapshotSha256'])):
                raise ValueError('request_context_binding_mismatch')
        elif link != _link(prior):
            raise ValueError('request_context_binding_mismatch')
    return 'incomplete' if incomplete else 'scheduled_submission'


def _link(snapshot):
    return {k: snapshot[k] for k in ('opportunityId', 'snapshotSha256', 'sourceBindingSha256', 'reason')
            if k in snapshot}


def capture_request_context(receipts, identity, context_ids):
    if not context_ids:
        return
    if len(context_ids) > 4 or len(set(context_ids)) != len(context_ids):
        raise ValueError('request_context_invalid_links')
    _safe_parent(Path(receipts).parent / 'request-context')
    def seal(receipt):
        if link_status(receipts, receipt, context_ids):
            return receipt, False
        current = load_request_snapshot(receipts, identity)
        if current is None:
            raise ValueError('request_snapshot_missing')
        preceding = [_linked_snapshot(receipts, receipt, i, allow_gap=True) for i in context_ids]
        exceptional = any('reason' in v for v in preceding)
        if not exceptional:
            preceding.sort(key=lambda v: v['receiptObservedAt'])
        links = [_link(v) for v in preceding]
        path = Path(receipts).parent / 'request-context' / (identity + '.json')
        if path.exists() or path.is_symlink():
            prior = load_request_context(receipts, identity)
            if [v['opportunityId'] for v in prior['preceding']] != [v['opportunityId'] for v in preceding]:
                raise ValueError('request_context_conflict')
            return receipt, False
        if _started(receipts, receipt):
            raise ValueError('request_snapshot_post_decision')
        value = {'schemaVersion': BOUND_LINK_SCHEMA if exceptional else LINK_SCHEMA,
                 'opportunityId': identity,
                 'snapshotSha256': current['snapshotSha256'], 'links': links,
                 'capturedAt': datetime.now(timezone.utc).isoformat()}
        value['contextSha256'] = _sha(value, 'contextSha256')
        if exceptional:
            return {**receipt, 'requestLinks': value}, True
        locked_update(path.parent, identity, lambda old: (old, False) if old else (value, True))
        return receipt, False
    locked_update(Path(receipts), identity, seal)


def load_request_context(receipts, identity):
    receipt = receipt_for(receipts, identity)
    status = link_status(receipts, receipt)
    if status or capture_kind(receipt) in ('direct_submission', 'capture_failed'):
        raise ValueError('request_context_incomplete' if status == 'incomplete' else 'request_context_non_native')
    current = load_request_snapshot(receipts, identity)
    path = Path(receipts).parent / 'request-context' / (identity + '.json')
    if not path.exists() and not path.is_symlink():
        return {'current': current, 'preceding': [], 'contextSha256': None}
    value = _read(path)
    if (current is None or set(value) != {'schemaVersion', 'opportunityId', 'snapshotSha256', 'links', 'capturedAt', 'contextSha256'} or
            value['schemaVersion'] != LINK_SCHEMA or value['opportunityId'] != identity or
            value['snapshotSha256'] != current['snapshotSha256'] or
            value['contextSha256'] != _sha(value, 'contextSha256') or
            not isinstance(value['links'], list) or not 1 <= len(value['links']) <= 4):
        raise ValueError('request_context_binding_mismatch')
    captured = _time(value['capturedAt'])
    if captured < _time(current['capturedAt']):
        raise ValueError('request_snapshot_time_invalid')
    _before_context(receipts, identity, captured)
    preceding = []
    for link in value['links']:
        if not isinstance(link, dict) or set(link) != {'opportunityId', 'snapshotSha256', 'sourceBindingSha256'}:
            raise ValueError('request_context_binding_mismatch')
        linked = _linked_snapshot(receipts, receipt, link['opportunityId'])
        if any(link[k] != linked[k] for k in link):
            raise ValueError('request_context_binding_mismatch')
        preceding.append(linked)
    if len({v['opportunityId'] for v in preceding}) != len(preceding):
        raise ValueError('request_context_invalid_links')
    return {'current': current, 'preceding': preceding, 'contextSha256': value['contextSha256']}
