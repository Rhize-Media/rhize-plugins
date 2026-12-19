"""Read-only doctor probes. Return aggregate facts, never raw output or credentials."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import urllib.error
import urllib.request
from urllib.parse import urlsplit


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def command(argv):
    result = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            timeout=5, check=False)
    return result.returncode, result.stdout


def cli(home, name, args, cwd=None, executable=None):
    # Node-based tools must use their explicit shim; never ambient npm/npx/node.
    candidates = [home / '.local/share/mise/shims' / name]
    if name == 'rtk':
        candidates += [home / '.local/bin/rtk']
        if executable:
            candidates.insert(0, Path(executable))
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            shims = str(home / '.local/share/mise/shims')
            environment = dict(os.environ, PATH=shims + ':/usr/bin:/bin')
            result = subprocess.run([str(path)] + args, stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL, timeout=8, env=environment, cwd=cwd)
            return result.returncode, result.stdout
    raise FileNotFoundError(name)


def epoch(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError('invalid_epoch')
    return value / 1000


def credential_expiry(home, execute=command):
    code, raw = execute(['/usr/bin/security', 'find-generic-password', '-s', 'Claude Code-credentials', '-w'])
    if code:
        return 'NOT_RUN', 'blocked_credential', {}
    oauth = json.loads(raw).get('claudeAiOauth', {})
    now = datetime.now(timezone.utc).timestamp()
    facts = {}
    for key in ('expiresAt', 'refreshTokenExpiresAt'):
        if oauth.get(key) is not None:
            value = epoch(oauth[key])
            facts[key] = datetime.fromtimestamp(value, timezone.utc).isoformat()
            facts[key + '_hours_remaining'] = round((value - now) / 3600, 3)
    # An access-token expiry is not the lifetime of a refreshable login.
    # The provider fixes the sign-in lifetime, so nearing its end is a notice; only an ended one is a fault.
    if oauth.get('refreshTokenExpiresAt') is not None:
        remaining = epoch(oauth['refreshTokenExpiresAt']) - now
        if remaining <= 0:
            return 'PROBLEM', 'refresh_credential_expired', facts
        return 'OK', 'refresh_expiry_soon' if remaining <= 8 * 86400 else 'refresh_expiry_measured', facts
    if not oauth.get('refreshToken') and oauth.get('expiresAt') is not None:
        remaining = epoch(oauth['expiresAt']) - now
        if remaining <= 0:
            return 'PROBLEM', 'credential_expired', facts
        return 'OK', 'expiry_soon' if remaining <= 8 * 86400 else 'expiry_measured', facts
    return 'NOT_RUN', 'refresh_expiry_unknown', facts


def capture(home, window_start, maximum_age_hours=24):
    directory = home / '.claude-mem'
    health_path = directory / 'observer-health.json'
    health = json.loads(health_path.read_text())
    now = datetime.now(timezone.utc).timestamp()
    window = datetime.fromisoformat(window_start.replace('Z', '+00:00')).timestamp()
    failures = health.get('consecutiveFailures')
    if type(failures) is not int or failures < 0:
        raise ValueError('invalid_failures')
    facts = {'consecutive_failures':failures, 'health_file_age_hours':round((now - health_path.stat().st_mtime) / 3600, 3)}
    for key in ('lastSuccessAt', 'lastErrorAt', 'failingSinceAt'):
        value = health.get(key)
        facts[key] = None if value is None else datetime.fromtimestamp(epoch(value), timezone.utc).isoformat()
        if value is not None and epoch(value) > now:
            raise ValueError('future_source_time')
    # Only fixed codes leave observer health. Never copy provider messages, URLs,
    # actions or request identifiers into a doctor report.
    active_error = (failures > 0 and health.get('lastErrorAt') is not None and
                    epoch(health['lastErrorAt']) >= epoch(health.get('lastSuccessAt') or 0))
    if active_error and health.get('lastErrorKind') == 'auth_invalid':
        facts.update(capture_blocker='auth_invalid', recovery='reauthenticate_claude_code')
    cooldown = health.get('quotaCooldown')
    if isinstance(cooldown, dict) and cooldown.get('active') is True:
        try:
            armed, until = epoch(cooldown.get('armedAt')), epoch(cooldown.get('until'))
        except ValueError:
            facts['quota_cooldown_state'] = 'invalid'
        else:
            if armed <= now < until:
                facts['quota_cooldown_state'] = 'active'
                if 'capture_blocker' not in facts:
                    facts.update(capture_blocker='quota_paused', recovery='wait_for_quota_recovery')
            elif armed <= until <= now:
                facts['quota_cooldown_state'] = 'expired'
            else:
                facts['quota_cooldown_state'] = 'invalid'
    # A preventive guard has a short retry timer and a separate allowance reset.
    # A generic exhausted quota or authentication error keeps its original severity.
    reset = None
    if active_error and health.get('lastErrorKind') == 'quota_guard':
        reason = cooldown.get('reason') if isinstance(cooldown, dict) else None
        if (not isinstance(reason, dict) or reason.get('kind') != 'limit_guard'
                or facts.get('quota_cooldown_state') not in ('active', 'expired')):
            return 'NOT_RUN', 'capture_guard_unconfirmed', facts
        if reason.get('resetsAt') is None:
            return 'NOT_RUN', 'capture_guard_unconfirmed', facts
        reset = epoch(reason['resetsAt'])
        if reset <= epoch(health['lastErrorAt']):
            return 'NOT_RUN', 'capture_guard_unconfirmed', facts
        facts['guard_reset_at'] = datetime.fromtimestamp(reset, timezone.utc).isoformat()
    database = (directory / 'claude-mem.db').resolve()
    with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True, timeout=2) as conn:
        conn.execute('PRAGMA query_only=ON')
        # No content columns or user prompt text are selected.
        observations, latest = conn.execute('SELECT count(*), max(created_at_epoch) FROM observations WHERE created_at_epoch >= ?', (window * 1000,)).fetchone()
        sessions = conn.execute('SELECT count(*) FROM sdk_sessions WHERE started_at_epoch >= ?', (window * 1000,)).fetchone()[0]
        active_recently = conn.execute('SELECT count(*) FROM sdk_sessions WHERE started_at_epoch >= ?', ((now - maximum_age_hours * 3600) * 1000,)).fetchone()[0]
        if reset is not None:
            since = max(reset, window)
            first = conn.execute('SELECT min(started_at_epoch) FROM sdk_sessions WHERE started_at_epoch >= ?',
                                 (since * 1000,)).fetchone()[0]
    facts.update(observations_in_window=observations, sessions_in_window=sessions,
                 recent_sessions=active_recently, window_start=window_start,
                 latest_observation_at=None if latest is None else datetime.fromtimestamp(epoch(latest), timezone.utc).isoformat())
    if latest is not None and epoch(latest) > now:
        raise ValueError('future_observation')
    if facts.get('capture_blocker') == 'auth_invalid':
        return 'PROBLEM', 'capture_auth_invalid', facts
    if reset is not None:
        if now < reset:
            facts.update(capture_blocker='quota_guard', recovery='wait_for_quota_recovery')
            return 'WARNING', 'capture_quota_guard', facts
        facts.pop('capture_blocker', None)
        facts.pop('recovery', None)
        if first is None or epoch(first) > now:
            return 'NOT_RUN', 'capture_awaiting_activity', facts
        if latest is None or latest < first:
            if now - epoch(first) < maximum_age_hours * 3600:
                return 'NOT_RUN', 'capture_recovery_pending', facts
            return 'PROBLEM', 'capture_missing_after_reset', facts
        # New persistence supersedes the guard error, subject to freshness below.
    if not sessions:
        return 'NOT_RUN', 'no_sessions_in_window', facts
    if facts.get('capture_blocker') == 'quota_paused':
        return 'PROBLEM', 'capture_quota_paused', facts
    if facts.get('quota_cooldown_state') == 'invalid':
        return 'NOT_RUN', 'capture_cooldown_invalid', facts
    if not observations:
        return 'PROBLEM', 'no_capture_despite_sessions', facts
    if active_recently and now - epoch(latest) > maximum_age_hours * 3600:
        return 'PROBLEM', 'capture_evidence_stale', facts
    last_event = max([epoch(health[k]) for k in ('lastSuccessAt','lastErrorAt') if health.get(k) is not None] or [0])
    if active_recently and now - last_event > maximum_age_hours * 3600:
        return 'PROBLEM', 'capture_telemetry_stale', facts
    if failures and reset is None:
        return 'PROBLEM', 'capture_errors_recorded', facts
    return 'OK', 'capture_persisted', facts


def headroom_command(home, args, payload=b''):
    # Exercise the installed wrappers and their own Python environment offline.
    executable = home / '.local/bin' / args[0]
    result = subprocess.run([str(executable), *args[1:]], input=payload,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=8,
                            env=dict(os.environ, HOME=str(home), HEADROOM_OFFLINE='1',
                                     PYTHONDONTWRITEBYTECODE='1'))
    return result.returncode, result.stdout


def headroom_table(home):
    rows = [{'record_number': i, 'sample_name': 'sample', 'sample_category': 'test',
             'sample_status': 'active'} for i in range(260)]
    payload = json.dumps(rows).encode()
    code, output = headroom_command(home, ['headroom-table'], payload)
    header = '[260]{record_number:int,sample_category:string,sample_name:string,sample_status:string}'
    expected = [header] + [f'{i},test,sample,active' for i in range(len(rows))]
    if code or len(output) >= len(payload) or output.decode().splitlines() != expected:
        return 'PROBLEM', 'lossless_table_failed', {}
    return 'OK', 'lossless_table_verified', {'rows': len(rows)}


def headroom_mcp(home):
    # Only negotiate and enumerate tools. Never submit a document or call a tool.
    messages = [
        {'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2024-11-05',
         'capabilities': {}, 'clientInfo': {'name': 'doctor', 'version': '1'}}},
        {'method': 'notifications/initialized'},
        {'id': 2, 'method': 'tools/list', 'params': {}},
    ]
    payload = ''.join(json.dumps(dict(message, jsonrpc='2.0')) + '\n' for message in messages)
    code, output = headroom_command(home, ['headroom', 'mcp', 'serve'], payload.encode())
    if code:
        return 'PROBLEM', 'mcp_launch_failed', {}
    replies = [json.loads(line) for line in output.splitlines()]
    results = [r['result'] for r in replies if isinstance(r, dict) and 'id' in r
               and r.get('jsonrpc') == '2.0' and 'error' not in r and 'result' in r]
    if ([r.get('id') for r in replies if isinstance(r, dict) and 'id' in r] != [1, 2]
            or len(results) != 2 or results[0]['serverInfo']['name'] != 'headroom'):
        return 'PROBLEM', 'mcp_handshake_failed', {}
    names = {tool['name'] for tool in results[1]['tools']}
    if not {'headroom_compress', 'headroom_retrieve'} <= names:
        return 'PROBLEM', 'mcp_tools_missing', {}
    return 'OK', 'mcp_tools_available', {}


def headroom_routing(home, repo):
    def retired(value):
        if not isinstance(value, str):
            raise ValueError('invalid_route')
        parsed = urlsplit(value)
        return parsed.hostname in {'localhost', '127.0.0.1', '::1'} and parsed.port == 8787

    if retired(os.environ.get('ANTHROPIC_BASE_URL', '')):
        return 'PROBLEM', 'proxy_environment_detected', {}
    roots = {home, repo}
    # Include sibling projects and clients without traversing trees or reading .env files.
    for folder in (repo.parent, repo.parent / 'clients'):
        if folder.is_dir() and folder.is_relative_to(home):
            roots.update(p for p in folder.iterdir() if not p.is_symlink() and p.is_dir())
    checked = 0
    for root in sorted(roots):
        for name in ('settings.json', 'settings.local.json'):
            path = root / '.claude' / name
            if path.is_file() and not path.is_symlink():
                settings = json.loads(path.read_text())
                if not isinstance(settings, dict) or not isinstance(settings.get('env', {}), dict):
                    raise ValueError('invalid_settings')
                if retired(settings.get('env', {}).get('ANTHROPIC_BASE_URL', '')):
                    return 'PROBLEM', 'proxy_settings_detected', {}
                checked += 1
    if not checked:
        return 'NOT_RUN', 'routing_settings_unavailable', {}
    return 'OK', 'no_retired_route_detected', {'settings_checked': checked}


def headroom_harvest(home):
    eastern = ZoneInfo('America/New_York')
    now = datetime.now(eastern)
    slot = now.replace(hour=18, minute=0, second=0, microsecond=0)
    if now < slot:
        slot -= timedelta(days=1)
    while slot.weekday() >= 5:
        slot -= timedelta(days=1)
    facts = {'expected_slot': slot.isoformat()}
    directory = home / '.rhize/procedural-memory/routine-state'
    prefix = 'daily-learn-harvest-codex-'
    candidates = []
    for path in directory.glob(prefix + '*.json'):
        if '.' in path.stem or path.is_symlink() or path.stat().st_mtime < slot.timestamp():
            continue
        state = json.loads(path.read_text())
        started = epoch(state['startedAtEpochMs'])
        if (state['routineId'] != 'daily-learn-harvest-codex'
                or path.stem != prefix + state['schedulerRunId'] or started > now.timestamp()):
            raise ValueError('invalid_harvest_state')
        if started >= slot.timestamp():
            candidates.append((started, path, state))
    if not candidates:
        return 'NOT_RUN', 'harvest_evidence_missing', facts
    _, path, state = max(candidates)
    steps = [s for s in state['steps'] if s['stepId'] == 'headroom']
    if len(steps) != 1:
        return 'NOT_RUN', 'harvest_phase_missing', facts
    if steps[0]['status'] == 'failed':
        return 'PROBLEM', 'harvest_failed', facts
    if state['appendCompleted'] is not True:
        return 'NOT_RUN', 'harvest_unconfirmed', facts
    observation = json.loads((path.with_suffix('.harvest') / 'headroom-observation.json').read_text())
    for field in ('failures', 'held'):
        if type(observation[field]) is not int or observation[field] < 0:
            raise ValueError('invalid_harvest_counts')
        facts[field] = observation[field]
    if facts['failures']:
        return 'PROBLEM', 'harvest_failed', facts
    if steps[0]['status'] not in {'completed', 'partial'}:
        return 'NOT_RUN', 'harvest_unconfirmed', facts
    if facts['held']:
        return 'WARNING', 'harvest_partial', facts
    if steps[0]['status'] == 'partial':
        return 'NOT_RUN', 'harvest_partial_unexplained', facts
    return 'OK', 'harvest_completed', facts


def probe(spec, context):
    home, repo, kind = Path(context['home']), Path(context['repo']), spec['kind']
    try:
        if kind == 'headroom':
            code, version = headroom_command(home, ['headroom', '--version'])
            if code or not re.fullmatch(rb'headroom, version [0-9]+[.][0-9]+[.][0-9]+[^ ]*', version.strip()):
                return 'PROBLEM', 'headroom_cli_failed', {}
            return 'OK', 'headroom_cli_available', {}
        if kind == 'headroom_table':
            return headroom_table(home)
        if kind == 'headroom_mcp':
            return headroom_mcp(home)
        if kind == 'headroom_routing':
            return headroom_routing(home, repo)
        if kind == 'headroom_harvest':
            return headroom_harvest(home)
        if kind == 'http':
            url = spec['params']['url']
            parsed = urlsplit(url)
            if parsed.scheme != 'http' or parsed.hostname not in {'127.0.0.1','localhost'} or parsed.username or parsed.password or not parsed.port:
                return 'NOT_RUN', 'nonlocal_probe_refused', {}
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
            with opener.open(url, timeout=4) as response:
                status = response.status
            return ('OK' if status == 200 else 'PROBLEM'), 'http_measured', {'http_status':status}
        if kind == 'rtk':
            code, raw = cli(home, 'rtk', ['--version'], executable=context.get('rtk_bin'))
            match = re.search(rb'\b\d+\.\d+\.\d+\b', raw[:2048])
            if code or not match:
                return 'NOT_RUN', 'invalid_cli_measurement', {'exit_code':code}
            return 'OK', 'cli_available', {'version':match.group().decode(), 'compression_effectiveness':'not_measured'}
        if kind == 'claude_mem':
            return capture(home, context['window_start'], spec['params'].get('maximum_age_hours', 24))
        if kind == 'credentials':
            return credential_expiry(home)
        if kind == 'codegraph':
            if not (repo / '.codegraph').is_dir():
                return 'NOT_RUN', 'index_not_configured', {}
            # Current status is measured from the opted-in repository, never an inferred version.
            code, raw = cli(home, 'codegraph', ['status'], cwd=repo)
            if code:
                return 'NOT_RUN', 'codegraph_status_failed', {'exit_code':code}
            if b'Index is up to date' not in raw:
                return 'PROBLEM', 'index_not_current', {}
            return 'OK', 'index_current', {}
        if kind == 'openwolf':
            return 'NOT_RUN', 'health_contract_unavailable' if (repo / '.wolf').exists() else 'not_configured', {}
        if kind == 'adapters':
            return 'NOT_RUN', 'supported_read_contract_unavailable', {'episodic':'unavailable', 'procedural':'unavailable'}
        if kind == 'harness':
            return 'NOT_RUN', 'host_skill_not_exercised', {}
        return 'NOT_RUN', 'unsupported_probe', {}
    except FileNotFoundError:
        return 'NOT_RUN', 'missing_executable_or_source', {}
    except PermissionError:
        return 'NOT_RUN', 'permission_denied', {}
    except subprocess.TimeoutExpired:
        return 'NOT_RUN', 'timeout', {}
    except urllib.error.HTTPError as error:
        return 'PROBLEM', 'http_error', {'http_status':error.code}
    except urllib.error.URLError as error:
        if isinstance(error.reason, PermissionError):
            return 'NOT_RUN', 'permission_denied', {}
        if isinstance(error.reason, TimeoutError):
            return 'NOT_RUN', 'timeout', {}
        return 'PROBLEM', 'endpoint_unreachable', {}
    except (ValueError, TypeError, KeyError, sqlite3.Error):
        return 'NOT_RUN', 'malformed_source', {}
    except OSError:
        return 'NOT_RUN', 'source_unavailable', {}
