#!/usr/bin/env python3
"""Bounded workflow opportunity/decision capture shared by Claude and Codex.

No model, registry execution or Stop continuation. Receipts are
observations; a suggestion never establishes selection, execution or correctness.
"""
from __future__ import annotations
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import shlex
import tempfile
import time
from datetime import datetime, timezone

SCHEMA = 'rhize-workflow-selection-v1'
CAPTURE_SCHEMA = 'rhize-workflow-selection-v2'
MAX_INPUT = 65536
MAX_RECEIPT = 131072
DEFAULT_ROOT = Path(os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local/share'))) / 'rhize/workflow-selection'


class NativeBindingChanged(ValueError):
    def __init__(self, identity):
        super().__init__('native_binding_changed')
        self.identity = identity


def digest(value):
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


def binding(variant):
    return {'local-draft': 'content-engine-local', 'cms-draft': 'content-engine'}.get(variant)


def read_json(path, maximum=MAX_RECEIPT):
    if path.stat().st_size > maximum:
        raise ValueError('oversized JSON')
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise ValueError('expected object')
    return value


PROCEDURE_QUESTION = 'Which stored procedure, if any, best fits this request?'
# Dynamic shortlist: the policy describes how candidates are built, never their ids.
PROCEDURE_POLICY = {'shortlist': 'procedural-memory-recall-top5+none', 'version': 1}
ADVICE_NOTE = ('Advisory recommendation from the local decision model. Consult the family you judge correct; '
               'your consult record is the decision.')


def _advice():
    import typed_advice
    return typed_advice


def advice_mode():
    """Cheap registry read for the hook text; any failure reads as shadow."""
    try:
        import decision_pilot_v2 as pilot
        advice = _advice()
        return advice.effective_mode('workflow-fit', advice.policy_sha256(
            'workflow-fit', pilot.ADVICE_QUESTION, pilot.ADVICE_POLICY))
    except Exception:  # noqa: BLE001 - the hook never depends on advice
        return 'shadow'


def laya_advice(decision_type, result, field, note):
    """The agent-facing `layaAdvice` object for an earned recommendation (None otherwise)."""
    rec = result['recommendation']
    return rec and {'decisionType': decision_type, 'decisionId': result['decisionId'], field: rec['id'],
                    'confidence': rec['confidence'], 'calibrated': False, 'holdback': False,
                    'basis': 'laya-advise', 'note': note}


def _advice_snapshot(root, identity):
    from workflow_context_packet import link_status, load_request_snapshot
    from workflow_task_context import receipt_for
    if link_status(root, receipt_for(root, identity)) != 'incomplete':
        return load_request_snapshot(root, identity)


def workflow_advice(root, identity):
    """Advisory workflow-fit recommendation for a frozen context, or None. Never raises."""
    try:
        import decision_pilot_v2 as pilot
        snapshot = _advice_snapshot(root, identity)
        if not isinstance(snapshot, dict) or not isinstance(snapshot.get('originalRequest'), str):
            return None
        result = _advice().advise('workflow-fit', snapshot['originalRequest'], pilot.ADVICE_CANDIDATES, identity,
                                  critical_if_wrong=False, question=pilot.ADVICE_QUESTION,
                                  policy=pilot.ADVICE_POLICY, budget_ms=3000)
        return laya_advice('workflow-fit', result, 'recommendedFamily', ADVICE_NOTE)
    except Exception:  # noqa: BLE001
        return None


def record_advice_outcome(decision, key, chosen):
    """Best-effort outcome for an advised decision; a missing record or conflicting duplicate is ignored."""
    try:
        advice = _advice()
        advice.record_outcome(decision, advice.sha256(decision + ':' + key)[:32], chosen)
    except Exception:  # noqa: BLE001
        pass


def recommend_procedure(root, identity, hits):
    """Advisory procedure-pick over procedural-memory recall hits; returns the CLI output dict."""
    from workflow_task_context import receipt_for
    advice = _advice()
    receipt_for(root, identity)
    candidates = []
    for hit in hits if isinstance(hits, list) else ():
        hit_id = hit.get('id') if isinstance(hit, dict) else None
        if (not isinstance(hit_id, str) or not advice._CANDIDATE.fullmatch(hit_id) or hit_id == 'none'
                or any(c['id'] == hit_id for c in candidates)):
            continue
        title, summary = hit.get('title'), hit.get('summary')
        text = ' '.join(((title if isinstance(title, str) and title.strip() else hit_id) + (
            ': ' + summary if isinstance(summary, str) and summary.strip() else '')).split())[:160]
        candidates.append({'id': hit_id, 'criterion': text})
        if len(candidates) == 5:
            break
    if not candidates:
        raise ValueError('recommend-procedure needs at least one valid hit')
    try:
        snapshot = _advice_snapshot(root, identity)
    except (OSError, ValueError, KeyError, TypeError):
        snapshot = None
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get('originalRequest'), str):
        return {'layaAdvice': None, 'reason': 'request_snapshot_missing'}
    candidates.append({'id': 'none', 'criterion': 'none of these procedures fits; work without one'})
    key = identity + ':' + advice.sha256(sorted(c['id'] for c in candidates))[:16]
    result = advice.advise('procedure-pick', snapshot['originalRequest'], candidates, key, critical_if_wrong=False,
                           question=PROCEDURE_QUESTION, policy=PROCEDURE_POLICY, budget_ms=3000)
    pointer = Path(root).parent / 'procedure-advice'
    if result['mode'] != 'off':
        try:  # decide finds the advised decision through this per-opportunity pointer (latest call wins)
            pointer.mkdir(parents=True, exist_ok=True, mode=0o700)
            handle, temporary = tempfile.mkstemp(prefix='.tmp-', dir=str(pointer))
            with os.fdopen(handle, 'w') as stream:
                json.dump({'decisionId': result['decisionId']}, stream)
            os.replace(temporary, pointer / (identity + '.json'))
        except OSError:
            pass
    return {'decisionId': result['decisionId'], 'mode': result['mode'],
            'layaAdvice': laya_advice('procedure-pick', result, 'recommendedProcedure',
                                      ADVICE_NOTE.replace('family', 'procedure'))}


def record_procedure_outcome(root, args):
    """decide reuse/adapt records the chosen procedure (no_match -> none) against the advised decision."""
    try:
        chosen = {'no_match': 'none'}.get(args.decision) or (
            (getattr(args, 'procedure', None) or args.workflow) if args.decision in {'reuse', 'adapt'} else None)
        if not chosen:
            return
        advice = _advice()
        pointer = json.loads((Path(root).parent / 'procedure-advice' / (args.id + '.json')).read_text())
        advice.record_outcome('procedure-pick', pointer['decisionId'], chosen)
    except Exception:  # noqa: BLE001 - no advice was requested, or the outcome is not a candidate
        pass


def locked_update(root, identity, update):
    if not re.fullmatch(r'[0-9a-f]{64}', identity):
        raise ValueError('invalid opportunity id')
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    if root.is_symlink():
        raise ValueError('receipt root cannot be a symlink')
    path = root / (identity + '.json')
    flags = os.O_CREAT | os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0)
    fd = os.open(root / (identity + '.lock'), flags, 0o600)
    with os.fdopen(fd, 'r+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if path.is_symlink():
            raise ValueError('receipt cannot be a symlink')
        old = read_json(path) if path.exists() else None
        value, changed = update(old)
        if changed:
            data = json.dumps(value, sort_keys=True, indent=2) + '\n'
            if len(data.encode()) > MAX_RECEIPT:
                raise ValueError('receipt size budget exceeded')
            handle, temporary = tempfile.mkstemp(prefix='.receipt-', dir=root)
            try:
                with os.fdopen(handle, 'w') as stream:
                    stream.write(data); stream.flush(); os.fsync(stream.fileno())
                os.replace(temporary, path)
            finally:
                if os.path.exists(temporary): os.unlink(temporary)
        return value, changed


def opportunity(payload, host, root, config, *, native_hook=False):
    prompt = payload.get('prompt')
    session = payload.get('session_id') or payload.get('thread_id')
    if not isinstance(prompt, str) or not isinstance(session, str) or not prompt or len(prompt) > 16384:
        return None, False
    native_turn = payload.get('turn_id') or payload.get('turnId') or payload.get('prompt_id') or payload.get('event_id')
    task = str(native_turn or digest(prompt))
    identity = digest(host + ':' + session + ':' + task)
    if not native_turn:
        base = identity
        def slot(index):
            if index is None:
                return {'current': base, 'sequence': 0}, True
            previous = root / (index['current'] + '.json')
            if previous.exists() and read_json(previous).get('terminalStatus') is not None:
                sequence = index['sequence'] + 1
                return {'current': digest(base + ':' + str(sequence)), 'sequence': sequence}, True
            return index, False
        index, _ = locked_update(root / 'identities', base, slot)
        identity = index['current']
    def replay(old):
        if old.get('decisionPilot') == 'shadow-v2':
            from workflow_context_packet import capture_kind
            capture_kind(old)
        if native_turn and old.get('decisionPilot') == 'shadow-v2' and any(
                old.get(key) != expected for key, expected in {
                    'opportunityId': identity, 'host': host,
                    'promptHash': digest(prompt), 'sessionHash': digest(session),
                    'taskHash': digest(task), 'identityMode': 'native-turn'}.items()):
            raise NativeBindingChanged(identity)
        return old, False
    if (root / (identity + '.json')).exists():
        return locked_update(root, identity, replay)
    classification = {'eligible': None, 'workflow': None, 'variant': None, 'reason': 'awaiting_agent_scope_decision'}
    started = time.monotonic()
    result = {'schemaVersion': SCHEMA, 'opportunityId': identity, 'host': host,
              'sessionHash': digest(session), 'taskHash': digest(task), 'identityMode': 'native-turn' if native_turn else 'prompt-fallback', 'promptHash': digest(prompt),
              'observedAt': datetime.now(timezone.utc).isoformat(), 'variant': 'B-agent-decision-v1',
              'classification': classification, 'recommendation': None, 'selection': None,
              'events': [], 'terminalStatus': None, 'capabilityStatus': 'not_requested',
              'selectorDigest': digest(Path(__file__).read_bytes())}
    if config.get('decisionPilot') == {'enabled': True, 'mode': 'shadow'}:
        result['decisionPilot'] = 'shadow-v1'
    elif config.get('decisionPilot') == {'enabled': True, 'mode': 'shadow', 'cohort': 'v2'}:
        result['decisionPilot'] = 'shadow-v2'
    # Present the canonical entrypoint, not a guessed task classification.
    # The current task agent has the conversation/authorization context.
    result['catalog'] = {'content': 'procedural-memory:rhize-content-engine',
                         'general': 'procedural-memory:procedural-memory'}
    result['recommendation'] = 'consult_catalog_before_substantial_work'
    result['capabilityStatus'] = 'lookup_not_requested'
    result['lookupDurationMs'] = round((time.monotonic() - started) * 1000, 3)
    def create(old):
        if old is not None:
            return replay(old)
        if result.get('decisionPilot') == 'shadow-v2':
            result['schemaVersion'] = CAPTURE_SCHEMA
            try:
                from workflow_context_packet import capture_fresh
                result['requestCapture'] = capture_fresh(root, result, payload, native_hook)
            except Exception:
                # Publish a durable gap even when private storage is unavailable.
                result['requestCapture'] = {'kind': 'capture_failed'}
        return result, True
    receipt, fresh = locked_update(root, identity, create)
    if fresh and not native_hook and receipt.get('requestCapture', {}).get('kind') == 'capture_failed':
        print('request_capture_unavailable', file=sys.stderr)
        try:
            from workflow_task_context import diagnostic_context
            diagnostic_context(root, identity, 'request_capture_unavailable', digest('capture_failed'))
        except Exception:
            print('request_capture_diagnostic_unavailable', file=sys.stderr)
    return receipt, fresh


def detect_host(payload, env, explicit='unknown'):
    if explicit in {'claude', 'codex'}:
        return explicit
    def present(value):
        return isinstance(value, str) and bool(value.strip())
    # Session variables can survive a cross-host child process. They are not
    # sufficient host evidence; contradictory native signals remain unknown.
    codex = present(payload.get('thread_id')) or present(env.get('PLUGIN_ROOT'))
    claude = present(env.get('CLAUDE_CODE_ENTRYPOINT'))
    if codex == claude:
        return 'unknown'
    return 'codex' if codex else 'claude'


def shadow_workflow_selection(prompt, receipt, root, base_url, call=None):
    """Assess the fixed catalog without classifying or changing the agent decision."""
    from context_experiments.typed_candidates import assess, write_receipt
    from context_experiments.typed_relevance import local_call

    allowed = {"article", "resource", "documentation", "software", "planning",
               "workflow", "publish", "research", "review", "project", "simple"}
    signals = sorted({word for word in re.findall(r"[a-z]+", prompt.lower()) if word in allowed})[:8]
    catalog = receipt["catalog"]
    state = {"schema": "rhize-typed-candidates-v1", "capability": "skill_workflow",
             "sourceSha256": digest(json.dumps(catalog, sort_keys=True)), "taskSignals": signals,
             "candidates": [
                 {"id": "content", "hints": ["resource", "article", "content-engine"], "protected": False},
                 {"id": "general", "hints": ["repeatable", "workflow", "procedural-memory"], "protected": False},
                 {"id": "none", "hints": ["simple", "no-match"], "protected": False},
             ], "incumbentIds": []}
    try:
        scoring_call = call or (lambda url, request: local_call(url, request, timeout=1.2))
        result = assess(state, "typed-decisions", base_url, scoring_call)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result = {"status": "unavailable", "variant": "A_incumbent",
                  "reasonCode": type(exc).__name__, "incumbentAltered": False}
    return write_receipt({**result, "opportunityId": receipt["opportunityId"]}, root.parent / "typed-shadow")


def hook_message(receipt):
    if receipt.get('decisionPilot') == 'shadow-v2':
        script = shlex.quote(str(Path(__file__).resolve()))
        measure = shlex.quote(str(Path(__file__).with_name('decision_measure.py')))
        identity = receipt['opportunityId']
        return (
            'Workflow selection checkpoint before substantial work. ' + (
                'The content/general measurement pilot keeps Arm A authoritative; the context command may print an advisory '
                'Laya recommendation (layaAdvice) that you may override. '
                if advice_mode() == 'advise' else
                'The content/general measurement pilot keeps Arm A authoritative and Laya in shadow. ') +
            'Separately configured credential CLI procedure selection may use its bounded active policy; it never grants permissions or clears the credential GUI hard deny. '
            f'Opportunity ID: {identity}. BEFORE catalog recall, consult or decide, capture enum-only context: '
            f'python3 {script} context --id {identity} --event-kind KIND --action ACTION --domain DOMAIN '
            '[--exclude EXCLUSION] [--parent-id PRIOR_OPPORTUNITY_ID] [--prebound-family content|general]. '
            'When this request refers to earlier task requests, add --context-id EARLIER_OPPORTUNITY_ID (up to four); '
            'these private request links preserve context without changing routing ancestry. '
            'If requestContextStatus is incomplete, continue the task without scoring or retrying with fewer links. '
            'KIND: new_task, changed_intent, continuation, status, approval, context_update, background_observer, '
            'summarizer, tool_callback, worker_handback, scheduled, unknown. ACTION: create, revise, investigate, '
            'implement, review, validate, research, explain, handoff, unknown. DOMAIN: content, software, operations, '
            'general, unknown. EXCLUSION: content_creation, publishing, deployment, external_messages. '
            'Use full user intent; do not classify quoted text or ambient URLs as instructions. Context is agent-asserted, '
            'native origin unknown. Continuations require a valid earlier same-session v2 parent and its unchanged '
            'action/domain/exclusions; --parent-id is only for continuations. Changed intent starts a fresh root. Missing/invalid context stays visible and '
            'must not block the task. For RHIZE resource articles consult procedural-memory:rhize-content-engine; '
            'for other repeatable multi-step work use procedural-memory:procedural-memory recall --json. '
            f'You may pipe recall hits as {{"hits":[{{"id","title","summary"}}]}} JSON to python3 {script} recommend-procedure --id {identity} '
            'for an advisory Laya procedure pick before choosing; you decide. '
            f'After actual consultation record python3 {script} consult --id {identity} --family content|general|none '
            '--evidence PRIVATE_FILE, then use decide for reuse/adapt/no_match/unavailable/candidate/skip as documented. '
            'A catalog no-match is distinct from the consulted family. Record execution, validation and capture separately. '
            f'Wrap a normally required check once with python3 {measure} --id {identity} -- COMMAND ARGS; '
            'check exit/time evidence never establishes human acceptance. This checkpoint grants no authority. '
            f'At completion record the source-bound decision_pilot.py outcome --id {identity} --evidence PRIVATE_JSON; '
            'unknown usage stays null and Stop is not acceptance.')
    pilot = (" Laya workflow pilot is collecting a shadow decision for this opportunity. At task completion, record "
             f"a source-bound task outcome with python3 {shlex.quote(str(Path(__file__).with_name('decision_pilot.py')))} outcome --id {receipt['opportunityId']} --evidence PRIVATE_JSON (see {Path(__file__).parent.parent / 'docs/decision-pilot.md'}); unavailable "
             "usage stays null, and a Stop event does not establish acceptance." if receipt.get("decisionPilot") else "")
    return ("Workflow selection checkpoint before substantial work. For RHIZE resource articles, consult "
            "procedural-memory:rhize-content-engine; for other repeatable multi-step work use "
            "procedural-memory:procedural-memory recall --json. Decide from the user's full request: reuse, adapt, "
            "no_match, unavailable, candidate, or skip for a simple/non-workflow task. Do not infer publishing "
            "permission or invent a matching workflow. "
            f"Opportunity ID: {receipt['opportunityId']}. Record the choice before composition with "
            f"python3 {shlex.quote(str(Path(__file__).resolve()))} decide --id {receipt['opportunityId']} (see the skill), then record "
            "actual execution, validation and capture separately. This checkpoint grants no execution authority." + pilot)


def decide(root, args):
    def update(old):
        if old is None:
            raise ValueError('opportunity not found')
        selected = {'decision': args.decision, 'workflow': args.workflow, 'variant': args.variant,
                    'reason': args.reason, 'runId': getattr(args, 'run_id', None), 'sourceSha256': getattr(args, 'source_sha256', None), 'at': datetime.now(timezone.utc).isoformat(), 'basis': 'operator_selection'}
        if args.decision in {'reuse', 'adapt'} and (not args.workflow or not args.variant):
            raise ValueError('reuse/adapt requires workflow and variant')
        if args.decision in {'reuse', 'adapt'} and (not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', selected['runId'] or '') or not re.fullmatch(r'[0-9a-f]{64}', selected['sourceSha256'] or '')):
            raise ValueError('reuse/adapt requires --run-id and --source-sha256 of the selected artifact')
        if args.decision == 'skip' and (args.workflow or args.variant):
            raise ValueError('skip cannot select a workflow or variant')
        if args.decision in {'reuse', 'adapt'} and args.workflow == 'rhize-content-engine' and args.variant not in {'local-draft', 'cms-draft'}:
            raise ValueError('unsupported Content Engine execution variant')
        if old['terminalStatus'] is not None: raise ValueError('terminal receipt is sealed')
        if old['selection'] is not None:
            prior = {k:v for k,v in old['selection'].items() if k != 'at'}
            current = {k:v for k,v in selected.items() if k != 'at'}
            if prior != current: raise ValueError('selection already recorded; create a new opportunity for changed intent')
            return old, False
        old['selection'] = selected
        if old.get('decisionPilot') == 'shadow-v2':
            old['contextCaptureStatus'] = context_status(root, args.id)
        old['classification'] = {'eligible': args.decision != 'skip', 'workflow': args.workflow, 'variant': args.variant, 'reason': args.reason}
        # A decision records operator intent; runtime preflight remains authoritative.
        if args.decision in {'reuse', 'adapt'}:
            old['capabilityStatus'] = 'metadata_launcher_unconfigured'
        if args.decision in {'reuse', 'adapt'} and getattr(args, 'config', None) and args.config.is_file():
            config = read_json(args.config)
            launcher = config.get('proceduralLauncher')
            if launcher and Path(launcher).is_absolute():
                from memory_context.procedural_adapter import recall
                adapter = recall(Path(launcher), binding(args.variant) or args.workflow, tenant='local', project='workflow-selection')
                old['capabilityStatus'] = adapter['status']
                old['references'] = adapter['candidates']
            else:
                old['capabilityStatus'] = 'metadata_launcher_unconfigured'
        return old, True
    return locked_update(root, args.id, update)[0]


def record(root, args):
    evidence = Path(args.evidence)
    if evidence.stat().st_size > 16 * 1024 * 1024: raise ValueError('evidence too large')
    with evidence.open('rb') as stream: raw = stream.read(16 * 1024 * 1024 + 1)
    if len(raw) > 16 * 1024 * 1024: raise ValueError('evidence too large')
    if args.event == 'capture' and args.status == 'passed':
        receipt = json.loads(raw)
        if not isinstance(receipt, dict) or receipt.get('schemaVersion') not in {1, 2}:
            raise ValueError('capture requires the canonical benchmark writer receipt')
        if receipt.get('afterCount', 0) != receipt.get('beforeCount', 0) + 1 or not re.fullmatch(r'[0-9a-f]{64}', receipt.get('rowSha256', '')) or not receipt.get('capturedAt'):
            raise ValueError('invalid benchmark append receipt')
    event = {'event': args.event, 'status': args.status, 'evidenceSha256': digest(raw),
             'at': datetime.now(timezone.utc).isoformat(), 'basis': 'operator_reported_with_file_digest'}
    def update(old):
        if old is None or old['selection'] is None: raise ValueError('selection must precede execution events')
        if old['terminalStatus'] is not None: raise ValueError('terminal receipt is sealed')
        selected = old['selection']
        if selected['decision'] not in {'reuse', 'adapt'}:
            raise ValueError('execution stages require a selected workflow')
        if getattr(args, 'run_id', None) != selected['runId'] or getattr(args, 'source_sha256', None) != selected['sourceSha256']:
            raise ValueError('stage evidence must match the selected run and source digest')
        event.update({k: selected[k] for k in ('workflow', 'variant', 'runId', 'sourceSha256')})
        if old.get('decisionPilot') == 'shadow-v2':
            event['contextCaptureStatus'] = context_status(root, args.id)
        latest = next((e for e in reversed(old['events']) if e['event'] == event['event']), None)
        if latest and all(latest.get(k) == event[k] for k in ('event','status','evidenceSha256')):
            return old, False
        old['events'].append(event)
        return old, True
    return locked_update(root, args.id, update)[0]


def context_status(root, identity):
    from workflow_task_context import load_context
    try:
        return 'captured' if load_context(root, identity) is not None else 'missing'
    except (ValueError, OSError, KeyError, TypeError):
        return 'held'


def finish(root, args):
    evidence_hash = None
    if args.status in {'failed', 'partial', 'unavailable'}:
        if not getattr(args, 'evidence', None) or not getattr(args, 'reason', None):
            raise ValueError('failed/partial/unavailable outcomes require reason and actual evidence')
        evidence = Path(args.evidence)
        if evidence.stat().st_size > 16 * 1024 * 1024: raise ValueError('evidence too large')
        evidence_hash = digest(evidence.read_bytes())
    def update(old):
        if old is None: raise ValueError('opportunity not found')
        if args.status == 'skipped' and (not old['selection'] or old['selection']['decision'] not in {'skip', 'no_match', 'candidate'}):
            raise ValueError('skipped requires an explicit skip/no_match/candidate decision')
        if args.status == 'completed':
            if not old['selection'] or old['selection']['decision'] not in {'reuse', 'adapt'}:
                raise ValueError('completed requires a selected workflow')
            latest = {e['event']: e['status'] for e in old['events']}
            stages = {stage for stage, status in latest.items() if status == 'passed'}
            if not {'execution', 'validation', 'capture'} <= stages:
                raise ValueError('completed requires execution, validation and capture evidence')
        if old['terminalStatus']:
            if old['terminalStatus'] != args.status: raise ValueError('terminal status is immutable')
            return old, False
        old['terminalStatus'] = args.status
        old['outcomeReason'] = getattr(args, 'reason', None)
        old['outcomeEvidenceSha256'] = evidence_hash
        old['finishedAt'] = datetime.now(timezone.utc).isoformat()
        return old, True
    return locked_update(root, args.id, update)[0]


def report(root):
    """Whole-opportunity denominator, including unmatched/unfinished cases."""
    counts = {'opportunities': 0, 'eligible': 0, 'recommended': 0, 'selected': 0,
              'decided': 0, 'executed': 0, 'validated': 0, 'captured': 0, 'unfinished': 0, 'invalid': 0, 'fallbackIdentity': 0, 'unclassified': 0}
    by_host = {}
    stages = {stage: {status: 0 for status in ('passed', 'failed', 'partial', 'unavailable', 'skipped', 'missing')}
              for stage in ('execution', 'validation', 'capture')}
    terminal = {status: 0 for status in ('completed', 'failed', 'partial', 'unavailable', 'skipped', 'unfinished')}
    reasons = {reason: 0 for reason in ('gate_failed', 'transport_failed', 'capability_missing', 'operator_stopped', 'no_suitable_workflow', 'not_recorded', 'unknown')}
    by_decision = {k: 0 for k in ('reuse', 'adapt', 'no_match', 'unavailable', 'candidate', 'skip')}
    paths = sorted(root.glob('*.json'))
    for path in paths[:10000]:
        try:
            value = read_json(path)
            if value.get('schemaVersion') not in (SCHEMA, CAPTURE_SCHEMA): raise ValueError('unknown receipt')
            if value.get('decisionPilot') == 'shadow-v2':
                from workflow_context_packet import capture_kind
                capture_kind(value)
            host = value['host']
            eligible = value['classification']['eligible']
            selection = value['selection']
            if host not in ('claude', 'codex', 'unknown') or eligible is not None and type(eligible) is not bool:
                raise ValueError('unknown host/classification')
            if selection is not None and (selection['decision'] not in by_decision or any(selection[k] is not None and not isinstance(selection[k], str) for k in ('workflow', 'variant'))):
                raise ValueError('unknown selection')
            if not isinstance(value['events'], list):
                raise ValueError('invalid event list')
            latest = {}
            for event in value['events']:
                stage, status = event['event'], event['status']
                if not isinstance(stage, str) or stage not in stages or not isinstance(status, str) or status not in stages[stage]:
                    raise ValueError('unknown stage/status')
                latest[stage] = status
            terminal_status = 'unfinished' if value['terminalStatus'] is None else value['terminalStatus']
            if not isinstance(terminal_status, str) or terminal_status not in terminal:
                raise ValueError('unknown terminal status')
            # Validate the complete counted row before changing any denominator.
            counts['opportunities'] += 1
            counts['fallbackIdentity'] += value.get('identityMode') == 'prompt-fallback'
            counts['unclassified'] += value['classification']['eligible'] is None
            counts['eligible'] += value['classification']['eligible'] is True
            counts['recommended'] += bool(value.get('references'))
            counts['decided'] += selection is not None
            if selection is not None:
                by_decision[selection['decision']] += 1
                counts['selected'] += selection['decision'] in {'reuse', 'adapt'} and bool(selection['workflow'] and selection['variant'])
            for stage in stages:
                stages[stage][latest.get(stage, 'missing')] += 1
            terminal[terminal_status] += 1
            if terminal_status in ('failed', 'partial', 'unavailable'):
                reason = value.get('outcomeReason')
                reasons[reason if isinstance(reason, str) and reason in reasons else 'not_recorded' if reason is None else 'unknown'] += 1
            passed = {stage for stage,status in latest.items() if status == 'passed'}
            for stage, key in [('execution','executed'), ('validation','validated'), ('capture','captured')]:
                counts[key] += stage in passed
            counts['unfinished'] += value['terminalStatus'] is None
            by_host[host] = by_host.get(host, 0) + 1
        except (ValueError, KeyError, TypeError, OSError):
            counts['invalid'] += 1
    return {'schemaVersion': SCHEMA, 'status': 'available' if root.is_dir() else 'unavailable', 'reason': 'receipt_inventory' if root.is_dir() else 'receipt_root_missing', 'counts': counts if root.is_dir() else None, 'opportunitiesByHost': by_host, 'decisions': by_decision,
            'latestStageStatuses': stages if root.is_dir() else None, 'terminalStatuses': terminal if root.is_dir() else None, 'terminalReasons': reasons if root.is_dir() else None,
            'truncated': len(paths) > 10000, 'claimScope': 'observations and operator-reported evidence; no causal benefit'}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', type=Path, default=DEFAULT_ROOT / 'receipts')
    sub = ap.add_subparsers(dest='command', required=True)
    hp = sub.add_parser('hook'); hp.add_argument('--host', choices=['claude','codex','unknown'], default='unknown')
    hp.add_argument('--router-bridge', action='store_true')
    hp.add_argument('--config', type=Path, default=DEFAULT_ROOT / 'config.json')
    sub.add_parser('report')
    begin = sub.add_parser('begin', help='Explicit opportunity for hosts without native turn IDs')
    begin.add_argument('--host', choices=['claude','codex'], required=True)
    begin.add_argument('--session', required=True); begin.add_argument('--turn', required=True)
    begin.add_argument('--prompt', required=True)
    dp = sub.add_parser('decide'); dp.add_argument('--id', required=True)
    dp.add_argument('--decision', choices=['reuse','adapt','no_match','unavailable','candidate','skip'], required=True)
    dp.add_argument('--workflow'); dp.add_argument('--variant'); dp.add_argument('--reason', choices=['existing_workflow','scope_mismatch','capability_missing','no_suitable_workflow','repeatable_steps_observed','simple_or_nonworkflow_task'], required=True)
    dp.add_argument('--run-id'); dp.add_argument('--source-sha256')
    dp.add_argument('--procedure', help='Procedure id chosen from recommend-procedure hits (defaults to --workflow)')
    dp.add_argument('--config', type=Path, default=DEFAULT_ROOT / 'config.json')
    from workflow_task_context import EVENT_KINDS, ACTIONS, DOMAINS, EXCLUSIONS
    cp = sub.add_parser('context', help='Freeze bounded v2 context before consultation and decision')
    cp.add_argument('--id', required=True); cp.add_argument('--evidence', type=Path)
    cp.add_argument('--event-kind', choices=sorted(EVENT_KINDS)); cp.add_argument('--action', choices=sorted(ACTIONS))
    cp.add_argument('--domain', choices=sorted(DOMAINS)); cp.add_argument('--exclude', action='append', choices=sorted(EXCLUSIONS), default=[])
    cp.add_argument('--parent-id'); cp.add_argument('--prebound-family', choices=['content', 'general'])
    cp.add_argument('--context-id', action='append', default=[], help='Earlier same-session request snapshot (up to four); freezes private context before routing')
    consult = sub.add_parser('consult'); consult.add_argument('--id', required=True)
    consult.add_argument('--family', choices=['content', 'general', 'none'], required=True)
    consult.add_argument('--evidence', type=Path, required=True)
    rp = sub.add_parser('record'); rp.add_argument('--id', required=True); rp.add_argument('--event', choices=['execution','validation','capture'], required=True)
    rp.add_argument('--status', choices=['passed','failed','partial','unavailable'], required=True); rp.add_argument('--evidence', required=True)
    rp.add_argument('--run-id', required=True); rp.add_argument('--source-sha256', required=True)
    fp = sub.add_parser('finish'); fp.add_argument('--id', required=True); fp.add_argument('--status', choices=['completed','failed','partial','skipped','unavailable'], required=True)
    fp.add_argument('--reason', choices=['gate_failed','transport_failed','capability_missing','operator_stopped','no_suitable_workflow'])
    fp.add_argument('--evidence')
    rec = sub.add_parser('recommend-procedure', help='Advisory Laya procedure pick over recall hits JSON on stdin')
    rec.add_argument('--id', required=True)
    sp = sub.add_parser('status'); sp.add_argument('--id', required=True)
    args = ap.parse_args()
    try:
        if args.command == 'hook':
            if not args.config.is_file(): return 0
            config = read_json(args.config)
            if config.get('schemaVersion') != 1 or config.get('enabled') is not True: return 0
            raw = sys.stdin.buffer.read(MAX_INPUT + 1)
            if len(raw) > MAX_INPUT: raise ValueError('hook input budget exceeded')
            payload = json.loads(raw)
            if not isinstance(payload, dict): raise ValueError('invalid hook input')
            host = detect_host(payload, os.environ, args.host)
            receipt, fresh = opportunity(payload, host, args.root, config, native_hook=True)
            operational = False
            warning = ('request_capture_unavailable' if receipt and not fresh and
                       receipt.get('requestCapture', {}).get('kind') in ('direct_submission', 'capture_failed') else None)
            if receipt and fresh and receipt.get('decisionPilot') == 'shadow-v2':
                try:
                    from workflow_context_packet import load_request_snapshot
                    snapshot = load_request_snapshot(args.root, receipt['opportunityId'])
                    if snapshot is None:
                        raise ValueError('request_capture_unavailable')
                    verified_observer = snapshot['operationalKind'] == 'background_observer'
                    if not verified_observer and os.environ.get('ECC_SKIP_OBSERVE') == '1' and os.environ.get('ECC_HOOK_PROFILE') == 'minimal':
                        from workflow_task_context import diagnostic_context
                        diagnostic_context(args.root, receipt['opportunityId'], 'observer_source_unverified', digest('observer_source_unverified'))
                    if verified_observer:
                        from workflow_task_context import SCHEMA as CONTEXT_SCHEMA, capture_context
                        from decision_pilot import enqueue_v2
                        context = {'schemaVersion': CONTEXT_SCHEMA, 'opportunityId': receipt['opportunityId'],
                                   'promptHash': receipt['promptHash'], 'sessionHash': receipt['sessionHash'],
                                   'eventKind': 'background_observer', 'action': 'unknown', 'domain': 'operations',
                                   'exclusions': [], 'parentOpportunityId': None, 'preboundFamily': None}
                        capture_context(args.root, receipt['opportunityId'], context,
                                        seal=lambda c, r: enqueue_v2(c, r, args.root.parent / 'pilot', receipts=args.root))
                        operational = True
                except Exception as exc:
                    # Telemetry must not suppress Arm A; retain only bounded codes and hashes.
                    warning = 'request_capture_unavailable'
                    try:
                        from workflow_task_context import diagnostic_context
                        diagnostic_context(args.root, receipt['opportunityId'], warning, digest(type(exc).__name__))
                    except Exception:
                        warning = 'request_capture_diagnostic_unavailable'
            if receipt and receipt.get('decisionPilot') == 'shadow-v1' and config.get('decisionPilot') == {'enabled': True, 'mode': 'shadow'}:
                try:
                    from decision_pilot import enqueue
                    enqueue(payload['prompt'], receipt, args.root.parent / 'pilot')
                except (OSError, ValueError):
                    pass  # Missing observation is counted against the opportunity denominator.
            elif receipt and not receipt.get('decisionPilot') and fresh and os.environ.get('RHIZE_LAYA_WORKFLOW_SHADOW') == '1':
                try:
                    shadow_workflow_selection(payload['prompt'], receipt, args.root,
                                              os.environ.get('RHIZE_LAYA_BASE_URL', 'http://127.0.0.1:8000'))
                except (OSError, ValueError):
                    pass  # Model and receipt availability cannot suppress the incumbent checkpoint.
            message = hook_message(receipt) if receipt and fresh and not operational else None
            output = {'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit', 'additionalContext': message}} if message else None
            if warning:
                output = output or {}
                output['systemMessage'] = 'Rhize private request capture gap: ' + warning + '; continue the task.'
            if args.router_bridge:
                print(json.dumps({'handled': bool(receipt), 'hookOutput': output}))
            elif output:
                print(json.dumps(output))
        elif args.command == 'begin':
            value, _ = opportunity({'prompt': args.prompt, 'session_id': args.session, 'turn_id': args.turn}, args.host, args.root, {})
            print(json.dumps(value))
        elif args.command == 'report': print(json.dumps(report(args.root)))
        elif args.command == 'context':
            from workflow_task_context import SCHEMA as CONTEXT_SCHEMA, capture_context, receipt_for, read_context_evidence
            receipt = receipt_for(args.root, args.id)
            if args.evidence:
                if any((args.event_kind, args.action, args.domain, args.exclude, args.parent_id, args.prebound_family)):
                    raise ValueError('context accepts evidence or enum flags, not both')
                value = read_context_evidence(args.root, args.id, args.evidence)
            else:
                value = {'schemaVersion': CONTEXT_SCHEMA, 'opportunityId': args.id,
                         'promptHash': receipt['promptHash'], 'sessionHash': receipt['sessionHash'],
                         'eventKind': args.event_kind or 'unknown', 'action': args.action or 'unknown',
                         'domain': args.domain or 'unknown', 'exclusions': args.exclude,
                         'parentOpportunityId': args.parent_id, 'preboundFamily': args.prebound_family}
            from decision_pilot import enqueue_v2
            if args.context_id:
                from workflow_context_packet import capture_request_context
                from workflow_task_context import canonical_context, diagnostic_context
                try:
                    canonical_context(value, receipt)
                    capture_request_context(args.root, args.id, args.context_id)
                except Exception as exc:
                    diagnostic_context(args.root, args.id, 'request_context_unavailable', digest(type(exc).__name__))
                    raise ValueError('request_context_unavailable') from exc
            context = capture_context(args.root, args.id, value, context_ids=args.context_id,
                      seal=lambda c, r: enqueue_v2(c, r, args.root.parent / 'pilot', receipts=args.root))
            if args.context_id:
                from workflow_context_packet import link_status
                status = link_status(args.root, receipt_for(args.root, args.id))
                if status:
                    context = {**context, 'requestContextStatus': status}
            advice = workflow_advice(args.root, args.id)
            print(json.dumps({**context, 'layaAdvice': advice} if advice else context))
        elif args.command == 'consult':
            from workflow_task_context import capture_consultation
            value = capture_consultation(args.root, args.id, args.family, args.evidence)
            record_advice_outcome('workflow-fit', args.id, args.family)
            print(json.dumps(value))
        elif args.command == 'recommend-procedure':
            raw = sys.stdin.buffer.read(MAX_INPUT + 1)
            if len(raw) > MAX_INPUT: raise ValueError('recommend-procedure input budget exceeded')
            document = json.loads(raw)
            print(json.dumps(recommend_procedure(args.root, args.id, document.get('hits') if isinstance(document, dict) else None)))
        elif args.command == 'decide':
            value = decide(args.root, args)
            record_procedure_outcome(args.root, args)
            if value.get('decisionPilot') == 'shadow-v2' and value.get('contextCaptureStatus') != 'captured':
                try:
                    from workflow_task_context import diagnostic_context
                    diagnostic_context(args.root, args.id, 'context_missing_before_decision', digest(value['contextCaptureStatus']))
                except Exception:
                    print('Rhize context diagnostic unavailable; decision remains recorded.', file=sys.stderr)
            print(json.dumps(value))
        elif args.command == 'record': print(json.dumps(record(args.root, args)))
        elif args.command == 'finish': print(json.dumps(finish(args.root, args)))
        else:
            if not re.fullmatch(r'[0-9a-f]{64}', args.id): raise ValueError('invalid id')
            print(json.dumps(read_json(args.root / (args.id + '.json'))))
        return 0
    except Exception as exc:
        if args.command == 'hook':
            if isinstance(exc, NativeBindingChanged):
                try:
                    from workflow_task_context import diagnostic_context
                    diagnostic_context(args.root, exc.identity, 'native_binding_changed', digest(payload['prompt']))
                except Exception:
                    pass
                print(json.dumps({'systemMessage': 'Rhize workflow capture gap: native_binding_changed; continue the task.'}))
                return 0
            print(json.dumps({'systemMessage': 'Rhize workflow discovery/capture is unavailable; continue the task and record the gap.'}))
            return 0
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
