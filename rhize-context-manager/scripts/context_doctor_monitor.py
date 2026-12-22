"""Optional completion signals: a Sentry cron check-in and a signed n8n heartbeat.

Python 3.9+, standard library only. No report/source content leaves the host. Results hold
fixed reason codes and the intake's outcome word only: never a secret, response text or
exception text.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import http.client
import json
from pathlib import Path
import re
import socket
import subprocess
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit, urljoin
import uuid
from zoneinfo import ZoneInfo

SENTRY_KEYS = frozenset({'organization', 'monitor_slug', 'environment', 'keychain_service'})
HEARTBEAT_MODES = ('advisory', 'required')
STATUSES = ('in_progress', 'ok', 'error')

# Heartbeat identity is fixed in code, not config.
HEARTBEAT_URL = 'https://n8n.rhize.dev/webhook/monitor-heartbeat'
HEARTBEAT_PRODUCER = 'rhize-routines'
HEARTBEAT_MONITOR = 'weekly-context-doctor'
HEARTBEAT_SERVICE = 'claude-code:MONITOR_HEARTBEAT_SECRET'
HEARTBEAT_EVENTS = {'in_progress': 'start', 'ok': 'ok', 'error': 'error'}
HEARTBEAT_OUTCOMES = ('recorded', 'duplicate', 'stale')
SCHEDULE_ZONE = 'America/New_York'
SCHEDULE_WEEKDAY = 3  # Thursday
SCHEDULE_HOUR = 8
EARLY_WINDOW = timedelta(minutes=30)
CATCH_UP_LIMIT = timedelta(hours=168)  # the intake refuses an occurrence at or before now - 168 h
MAX_RESPONSE = 4096
RETRY_DELAY_SECONDS = 2
REQUEST_TIMEOUT_SECONDS = 5
# Skipped, not failed: the run is outside a deliverable occurrence. Visible, never exit 2.
NOT_DELIVERABLE = ('heartbeat_early_run', 'heartbeat_catchup_expired')

# run id -> (scheduledAt or None, reason or None), decided once at the start call.
_SCHEDULES = {}


# Low byte of the OSStatus that `security` returns: 44 item not found, 36 interaction not
# allowed (locked), 51 authorization failed, 128 user cancelled. Any other code stays generic.
CREDENTIAL_REASONS = {44:'monitor_credential_missing', 36:'monitor_credential_interaction_not_allowed',
                      51:'monitor_credential_denied', 128:'monitor_credential_denied'}


class _RefuseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, 'redirect_refused', headers, fp)


_OPENER = urllib.request.build_opener(_RefuseRedirect)


class _Retryable(Exception):
    def __init__(self, reason):
        Exception.__init__(self, reason)
        self.reason = reason


def _utc_now():
    return datetime.now(timezone.utc)


def _unix_now():
    return int(time.time())


def _sleep(seconds):
    time.sleep(seconds)


def _keychain(service):
    """Return the secret bytes, or None when Keychain refuses the lookup in this context."""
    result = subprocess.run(['/usr/bin/security', 'find-generic-password', '-s', service, '-w'],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=3)
    return None if result.returncode else result.stdout


def _keychain_status(service):
    """Return (exit status, stdout) of the lookup, for a reason per exit; a timeout raises."""
    result = subprocess.run(['/usr/bin/security', 'find-generic-password', '-s', service, '-w'],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=3)
    return result.returncode, result.stdout


def load_config(config_path):
    config = json.loads(Path(config_path).read_text())
    if not isinstance(config, dict) or not config:
        raise ValueError('invalid_monitor_config')
    keys = set(config)
    sentry = keys & SENTRY_KEYS
    if keys - SENTRY_KEYS - {'heartbeat'} or (sentry and sentry != SENTRY_KEYS):
        raise ValueError('invalid_monitor_config')
    if sentry:
        for field in ('organization', 'monitor_slug', 'environment'):
            if not isinstance(config[field], str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}', config[field]):
                raise ValueError('invalid_monitor_identity')
        if not isinstance(config['keychain_service'], str) or not config['keychain_service']:
            raise ValueError('invalid_monitor_config')
    if 'heartbeat' in config:
        heartbeat = config['heartbeat']
        if not isinstance(heartbeat, dict) or set(heartbeat) != {'mode'} or heartbeat['mode'] not in HEARTBEAT_MODES:
            raise ValueError('invalid_monitor_config')
    return config


def _sentry(config, run_id, status):
    try:
        service = config['keychain_service']
        try:
            code, credential = _keychain_status(service)
        except subprocess.TimeoutExpired:
            return {'status':'failed', 'reason':'monitor_credential_timeout', 'service':service}
        if code:
            reason = CREDENTIAL_REASONS.get(code, 'monitor_credential_unavailable')
            return {'status':'failed', 'reason':reason, 'service':service}
        dsn = credential.decode().strip()
        parsed = urlsplit(dsn)
        if parsed.scheme != 'https' or not parsed.hostname or not parsed.hostname.endswith('.sentry.io') or not parsed.username or parsed.password or not parsed.path.strip('/').isdigit() or parsed.query or parsed.fragment:
            raise ValueError('invalid_dsn')
        check_id = uuid.UUID(run_id).hex
        url = urljoin('https://' + parsed.hostname, 'api/' + parsed.path.strip('/') + '/envelope/')
        payload = json.dumps({'check_in_id':check_id, 'monitor_slug':config['monitor_slug'],
                              'status':status, 'environment':config['environment']}).encode()
        envelope = (json.dumps({'dsn':dsn}).encode() + b'\n' +
                    json.dumps({'type':'check_in','length':len(payload)}).encode() + b'\n' + payload + b'\n')
        request = urllib.request.Request(url, data=envelope,
                   headers={'Content-Type':'application/x-sentry-envelope'}, method='POST')
        with urllib.request.urlopen(request, timeout=5) as response:
            if response.status not in (200,201,202):
                raise ValueError('checkin_rejected')
        return {'status':'accepted'}
    except (OSError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired, urllib.error.URLError):
        return {'status':'failed','reason':'monitor_delivery_failed'}


def scheduled_occurrence(now):
    """Return (scheduledAt, None) or (None, reason) for an aware UTC `now`.

    The occurrence is the latest Thursday 08:00 America/New_York at or before `now`. All
    arithmetic is done in UTC: aware datetimes that share one tzinfo compare by wall time.
    """
    zone = ZoneInfo(SCHEDULE_ZONE)
    now = now.astimezone(timezone.utc)
    local = now.astimezone(zone)
    day = local.date() - timedelta(days=(local.weekday() - SCHEDULE_WEEKDAY) % 7)

    def occurrence(date):
        return datetime(date.year, date.month, date.day, SCHEDULE_HOUR, tzinfo=zone).astimezone(timezone.utc)

    due = occurrence(day)
    if due > now:
        day -= timedelta(days=7)
        due = occurrence(day)
    if occurrence(day + timedelta(days=7)) - now <= EARLY_WINDOW:
        return None, 'heartbeat_early_run'
    if now - due >= CATCH_UP_LIMIT:
        return None, 'heartbeat_catchup_expired'
    return due.strftime('%Y-%m-%dT%H:%M:%SZ'), None


def heartbeat_signature(secret, producer, unix_time, body):
    message = producer.encode('utf-8') + b'.' + str(unix_time).encode('ascii') + b'.' + body
    return 'v1=' + hmac.new(secret.encode('utf-8'), message, hashlib.sha256).hexdigest()


def heartbeat_body(run_id, status, scheduled_at):
    return json.dumps({'monitor':HEARTBEAT_MONITOR, 'runId':run_id, 'status':HEARTBEAT_EVENTS[status],
                       'scheduledAt':scheduled_at}, separators=(',', ':')).encode('utf-8')


def _post_once(secret, body):
    unix_time = _unix_now()
    request = urllib.request.Request(HEARTBEAT_URL, data=body, method='POST', headers={
        'Content-Type':'application/json', 'X-Monitor-Producer':HEARTBEAT_PRODUCER,
        'X-Monitor-Timestamp':str(unix_time),
        'X-Monitor-Signature':heartbeat_signature(secret, HEARTBEAT_PRODUCER, unix_time, body)})
    try:
        response = _OPENER.open(request, timeout=REQUEST_TIMEOUT_SECONDS)
    except urllib.error.HTTPError as error:
        code = error.code
        error.close()
        if code == 503:
            raise _Retryable('heartbeat_unavailable')
        if code == 400:
            return {'status':'failed', 'reason':'heartbeat_rejected_400'}
        if code == 401:
            return {'status':'failed', 'reason':'heartbeat_unauthorized'}
        if 300 <= code < 400:
            return {'status':'failed', 'reason':'heartbeat_redirect_refused'}
        return {'status':'failed', 'reason':'heartbeat_bad_response'}
    except (urllib.error.URLError, http.client.HTTPException, socket.timeout, OSError):
        raise _Retryable('heartbeat_delivery_failed')
    try:
        with response:
            code = response.status
            raw = response.read(MAX_RESPONSE + 1)
    except (http.client.HTTPException, socket.timeout, OSError):
        raise _Retryable('heartbeat_delivery_failed')
    if code != 202 or len(raw) > MAX_RESPONSE:
        return {'status':'failed', 'reason':'heartbeat_bad_response'}
    try:
        answer = json.loads(raw.decode('utf-8'))
    except ValueError:
        return {'status':'failed', 'reason':'heartbeat_bad_response'}
    if (not isinstance(answer, dict) or answer.get('ok') is not True
            or not isinstance(answer.get('outcome'), str) or answer['outcome'] not in HEARTBEAT_OUTCOMES):
        return {'status':'failed', 'reason':'heartbeat_bad_response'}
    return {'status':'accepted', 'outcome':answer['outcome']}


def _heartbeat(mode, run_id, status, now):
    entry = {'mode':mode}
    if not isinstance(run_id, str) or not re.fullmatch(r'[A-Za-z0-9._:-]{1,128}', run_id):
        entry.update(status='failed', reason='heartbeat_delivery_failed')
        return entry
    if status == 'in_progress':
        if run_id not in _SCHEDULES:
            _SCHEDULES[run_id] = scheduled_occurrence(now or _utc_now())
    elif run_id not in _SCHEDULES:
        entry.update(status='failed', reason='heartbeat_no_start')
        return entry
    scheduled_at, reason = _SCHEDULES[run_id]
    if reason:
        entry.update(status='skipped', reason=reason)
        return entry
    try:
        raw = _keychain(HEARTBEAT_SERVICE)
    except (OSError, subprocess.TimeoutExpired):
        raw = None
    if raw is None:
        entry.update(status='failed', reason='heartbeat_credential_unavailable')
        return entry
    try:
        secret = raw.decode('ascii')
    except UnicodeDecodeError:
        secret = ''
    if secret.endswith('\n'):
        secret = secret[:-1]
    if not re.fullmatch(r'[0-9a-f]{64}', secret):
        entry.update(status='failed', reason='heartbeat_credential_invalid')
        return entry
    body = heartbeat_body(run_id, status, scheduled_at)
    try:
        result = _post_once(secret, body)
    except _Retryable:
        _sleep(RETRY_DELAY_SECONDS)
        try:
            result = _post_once(secret, body)
        except _Retryable as failure:
            result = {'status':'failed', 'reason':failure.reason}
    entry.update(result)
    return entry


def check_in(config_path, run_id, status, now=None):
    """Attempt both configured sinks independently.

    Returns {'status': 'disabled'} without a config path. Otherwise top-level status is
    `failed` (Sentry failed, or a required heartbeat failed), `degraded` (a configured sink did
    not deliver without counting as failed: an advisory heartbeat failure, or a heartbeat
    skipped as an early run or an expired catch-up) or `accepted`. Each sink entry has status
    `accepted`, `failed`, `skipped` or `disabled`, and optionally `reason` / `outcome`.
    """
    if not config_path:
        return {'status':'disabled'}
    try:
        config = load_config(config_path)
        if status not in STATUSES:
            raise ValueError('invalid_status')
    except (OSError, ValueError, TypeError, KeyError):
        return {'status':'failed', 'reason':'monitor_delivery_failed'}
    sinks = {'sentry':{'status':'disabled'}, 'heartbeat':{'status':'disabled'}}
    if 'organization' in config:
        try:
            sinks['sentry'] = _sentry(config, run_id, status)
        except Exception:  # one sink never prevents the other
            sinks['sentry'] = {'status':'failed', 'reason':'monitor_delivery_failed'}
    if 'heartbeat' in config:
        mode = config['heartbeat']['mode']
        try:
            sinks['heartbeat'] = _heartbeat(mode, run_id, status, now)
        except Exception:
            sinks['heartbeat'] = {'mode':mode, 'status':'failed', 'reason':'heartbeat_delivery_failed'}
    sentry, heartbeat = sinks['sentry'], sinks['heartbeat']
    counted = [entry for entry in (sentry,) if entry['status'] == 'failed']
    if heartbeat.get('mode') == 'required' and heartbeat['status'] == 'failed':
        counted.append(heartbeat)
    if counted:
        failed = {'status':'failed', 'reason':counted[0]['reason'], 'sinks':sinks}
        if counted[0].get('service'):  # a Sentry Keychain failure names its configured service
            failed['service'] = counted[0]['service']
        return failed
    if heartbeat['status'] in ('failed', 'skipped'):
        return {'status':'degraded', 'reason':heartbeat['reason'], 'sinks':sinks}
    return {'status':'accepted', 'sinks':sinks}
