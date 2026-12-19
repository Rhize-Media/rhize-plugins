"""Contract tests use isolated processes/files; no live credentials or services."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import unittest
import tempfile
from datetime import timedelta
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[2] / 'rhize-context-manager/scripts'
sys.path.insert(0, str(SCRIPTS))
import context_doctor as doctor
import context_doctor_monitor as monitor


class DoctorContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.spec = {'id': 'test', 'kind': 'http', 'required': True,
                     'timeout_seconds': 0.2, 'params': {'url': 'http://127.0.0.1:9/health'}}
        self.context = {'run_id': '00000000-0000-4000-8000-000000000001',
                        'config_digest': 'a' * 64, 'repo': str(self.root),
                        'home': str(self.root), 'window_start': doctor.utc_now()}

    def tearDown(self):
        self.tmp.cleanup()

    def worker(self, body):
        path = self.root / 'worker.py'
        path.write_text('import json,sys,time,os\nr=json.load(sys.stdin)\n' + body)
        return [sys.executable, str(path)]

    def collect(self, body, timeout=5.0):
        # A fresh interpreter can take longer than a fraction of a second to start
        # under load; only the timeout test needs a short deadline.
        return doctor.collect_probe(dict(self.spec, timeout_seconds=timeout), self.context, self.worker(body))

    def test_offline_headroom_contract(self):
        from context_doctor_probes import probe
        settings = self.root / '.claude/settings.json'
        settings.parent.mkdir()
        settings.write_text('{}')
        def run(kind):
            return probe({'kind': kind}, self.context)[:2]
        with patch.dict(os.environ, ANTHROPIC_BASE_URL=''):
            self.assertEqual(run('headroom_routing')[0], 'OK')
            settings.write_text('{"env":{"ANTHROPIC_BASE_URL":"http://localhost:8787/v1"}}')
            self.assertEqual(run('headroom_routing')[0], 'PROBLEM')
        with patch.dict(os.environ, ANTHROPIC_BASE_URL='http://127.0.0.1:8787'):
            self.assertEqual(run('headroom_routing')[1], 'proxy_environment_detected')
        with patch('context_doctor_probes.headroom_command') as execute:
            execute.return_value = 0, b'headroom, version 0.40.0'
            self.assertEqual(run('headroom')[0], 'OK')
            execute.return_value = 1, b'private error'
            self.assertEqual(run('headroom')[0], 'PROBLEM')
            header = '[260]{record_number:int,sample_category:string,sample_name:string,sample_status:string}'
            rows = [header] + [f'{i},test,sample,active' for i in range(260)]
            execute.return_value = 0, '\n'.join(rows).encode()
            self.assertEqual(run('headroom_table')[0], 'OK')
            rows[100] = rows[101]
            execute.return_value = 0, '\n'.join(rows).encode()
            self.assertEqual(run('headroom_table')[0], 'PROBLEM')
            init = {'serverInfo': {'name': 'headroom'}}
            tools = [{'name': 'headroom_compress'}, {'name': 'headroom_retrieve'}]
            for expected in ('OK', 'PROBLEM'):
                execute.return_value = 0, '\n'.join(
                    json.dumps({'jsonrpc': '2.0', 'id': i, 'result': result})
                    for i, result in enumerate([init, {'tools': tools}], 1)).encode()
                self.assertEqual(run('headroom_mcp')[0], expected)
                self.assertNotIn(b'tools/call', execute.call_args.args[2])
                tools.pop()

    def test_weekday_harvest_uses_latest_bound_phase(self):
        from context_doctor_probes import headroom_harvest
        from datetime import datetime, timezone
        directory = self.root / '.rhize/procedural-memory/routine-state'
        directory.mkdir(parents=True)
        state = directory / 'daily-learn-harvest-codex-test.json'
        phase = {'stepId': 'headroom', 'status': 'completed'}
        record = {'startedAtEpochMs': 0, 'routineId': 'daily-learn-harvest-codex',
                  'schedulerRunId': 'test', 'steps': [phase], 'appendCompleted': True}
        observation = state.with_suffix('.harvest') / 'headroom-observation.json'
        observation.parent.mkdir()
        def assess():
            state.write_text(json.dumps(record))
            os.utime(state, (monday.timestamp(), monday.timestamp()))
            return headroom_harvest(self.root)
        with patch('context_doctor_probes.datetime') as clock:
            monday = datetime(2026, 12, 14, 17, tzinfo=timezone.utc)
            clock.now.side_effect = lambda tz: monday.astimezone(tz)
            self.assertEqual(assess()[1], 'harvest_evidence_missing')
            self.assertEqual(assess()[2]['expected_slot'], '2026-12-11T18:00:00-05:00')
            record['startedAtEpochMs'] = int((monday - timedelta(hours=65)).timestamp()*1000)
            observation.write_text('{"failures":0,"held":0}')
            self.assertEqual(assess()[0], 'OK')
            phase['status'] = 'partial'
            self.assertEqual(assess()[0], 'NOT_RUN')
            observation.write_text('{"failures":0,"held":3}')
            self.assertEqual(assess()[0], 'WARNING')
            observation.write_text('{"failures":1,"held":0}')
            self.assertEqual(assess()[0], 'PROBLEM')
            record['appendCompleted'] = False
            self.assertEqual(assess()[0], 'NOT_RUN')
            phase['status'] = 'failed'
            self.assertEqual(assess()[0], 'PROBLEM')

    def test_preventive_quota_guard_and_recovery(self):
        import sqlite3
        from context_doctor_probes import capture
        directory = self.root / '.claude-mem'
        directory.mkdir()
        now = doctor.timestamp(doctor.utc_now())
        ms = int(now.timestamp() * 1000)
        hour = 3600000
        reason = {'kind': 'limit_guard', 'resetsAt': ms + hour}
        cooldown = {'active': True, 'armedAt': ms - 48*hour, 'until': ms - 47*hour, 'reason': reason}
        health = {'consecutiveFailures': 1, 'lastErrorKind': 'quota_guard',
                  'lastErrorAt': ms - 48*hour, 'quotaCooldown': cooldown}
        database = directory / 'claude-mem.db'
        def assess():
            (directory / 'observer-health.json').write_text(json.dumps(health))
            return capture(self.root, (now - timedelta(days=7)).isoformat())[:2]
        with sqlite3.connect(database) as conn:
            conn.execute('CREATE TABLE observations (created_at_epoch INTEGER)')
            conn.execute('CREATE TABLE sdk_sessions (started_at_epoch INTEGER)')
            self.assertEqual(assess(), ('WARNING', 'capture_quota_guard'))
            summary = doctor.summarize([{'required': True, 'outcome': 'WARNING'}])
            self.assertEqual(summary['problems'], 0)
            self.assertIn('warning', summary['headline'])
            del reason['resetsAt']
            self.assertEqual(assess(), ('NOT_RUN', 'capture_guard_unconfirmed'))
            reason['resetsAt'] = ms - 36*hour
            self.assertEqual(assess(), ('NOT_RUN', 'capture_awaiting_activity'))
            conn.execute('INSERT INTO sdk_sessions VALUES (?)', (ms-hour,))
            conn.commit()
            self.assertEqual(assess(), ('NOT_RUN', 'capture_recovery_pending'))
            conn.execute('INSERT INTO sdk_sessions VALUES (?)', (ms-30*hour,))
            conn.commit()
            self.assertEqual(assess(), ('PROBLEM', 'capture_missing_after_reset'))
            conn.execute('INSERT INTO observations VALUES (?)', (ms-1000,))
            conn.commit()
            health.update(consecutiveFailures=0, lastSuccessAt=ms)
            self.assertEqual(assess(), ('OK', 'capture_persisted'))

    def test_guard_warning_is_persisted_without_error_checkin(self):
        import sqlite3
        from types import SimpleNamespace
        from contextlib import redirect_stdout
        import io
        directory = self.root / '.claude-mem'
        directory.mkdir()
        ms = int(time.time() * 1000)
        (directory / 'observer-health.json').write_text(json.dumps({
            'lastErrorKind': 'quota_guard', 'lastErrorAt': ms, 'consecutiveFailures': 1,
            'quotaCooldown': {'active': True, 'armedAt': ms, 'until': ms+300000,
                              'reason': {'kind': 'limit_guard', 'resetsAt': ms+3600000}}}))
        with sqlite3.connect(directory / 'claude-mem.db') as conn:
            conn.execute('CREATE TABLE observations (created_at_epoch INTEGER)')
            conn.execute('CREATE TABLE sdk_sessions (started_at_epoch INTEGER)')
        config = self.root / 'config.json'
        config.write_text(json.dumps({'schema_version': 1, 'probes': [
            dict(self.spec, kind='claude_mem', id='claude_mem', timeout_seconds=5,
                 params={'maximum_age_hours': 24})]}))
        args = SimpleNamespace(home=self.root, state_dir=self.root/'state', repo=self.root,
                               rtk_bin=None, monitor_config='fixture', config=config)
        with patch('context_doctor_monitor.check_in', return_value={'status': 'accepted'}) as monitor:
            with redirect_stdout(io.StringIO()):
                self.assertEqual(doctor.run(args), 0)
            self.assertEqual([call.args[2] for call in monitor.call_args_list], ['in_progress', 'ok'])
        report = doctor.validate_report(json.loads(next(args.state_dir.glob('*/report.json')).read_text()))
        self.assertEqual(report['probes'][0]['outcome'], 'WARNING')

    def test_missing_executable_is_not_run(self):
        row = doctor.collect_probe(self.spec, self.context, [str(self.root / 'missing')])
        self.assertEqual((row['outcome'], row['reason']), ('NOT_RUN', 'missing_executable'))

    def test_timeout_is_not_run(self):
        row = self.collect('time.sleep(20)\n', timeout=0.2)
        self.assertEqual((row['outcome'], row['reason']), ('NOT_RUN', 'timeout'))

    def test_malformed_and_nonzero_never_pass(self):
        for body, reason in [("print('not json')\n", 'malformed_output'),
                             ("print('secret-token');sys.exit(7)\n", 'nonzero_exit')]:
            row = self.collect(body)
            self.assertEqual((row['outcome'], row['reason']), ('NOT_RUN', reason))
            self.assertNotIn('secret-token', json.dumps(row))

    def test_replayed_identity_and_future_measurement_are_rejected(self):
        base = "p=r['context'];o={'run_id':p['run_id'],'probe_id':r['spec']['id'],'config_digest':p['config_digest'],'observed_at':r['requested_at'],'outcome':'OK','reason':'measured','facts':{}}\n"
        for mutation in ["o['run_id']='old-run'", "o['config_digest']='old-config'",
                         "o['probe_id']='wrong'", "o['observed_at']='2099-01-01T00:00:00+00:00'",
                         "o['observed_at']='2000-01-01T00:00:00+00:00'",
                         "o['extra']='secret-token'", "o['outcome']='healthy'"]:
            row = self.collect(base + mutation + '\nprint(json.dumps(o))\n')
            self.assertEqual(row['outcome'], 'NOT_RUN', mutation)
        self.assertEqual(self.collect(base + 'print(json.dumps(o))\n')['outcome'], 'OK')

    def test_problems_and_incomplete_coverage_coexist(self):
        rows = [{'probe_id':'a','required':True,'outcome':'PROBLEM','reason':'stale'},
                {'probe_id':'b','required':True,'outcome':'NOT_RUN','reason':'blocked_credential'}]
        self.assertEqual(doctor.summarize(rows)['headline'], 'Problems detected; coverage incomplete')
        rows[0]['outcome'] = 'OK'
        self.assertEqual(doctor.summarize(rows)['headline'], 'Coverage incomplete')

    def test_optional_omission_is_visible(self):
        rows = [{'probe_id':'a','required':True,'outcome':'OK','reason':'measured'},
                {'probe_id':'b','required':False,'outcome':'NOT_RUN','reason':'unsupported'}]
        summary = doctor.summarize(rows)
        self.assertEqual(summary['headline'], 'Required checks passed; optional coverage incomplete')
        self.assertEqual(summary['optional_not_run'], 1)

    def test_private_atomic_write(self):
        path = self.root / 'private' / 'result.json'
        doctor.atomic_json(path, {'ok':True})
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
        self.assertEqual(json.loads(path.read_text()), {'ok':True})

    def test_watchdog_sees_killed_attempt_without_completion(self):
        state = self.root / 'state'
        doctor.atomic_json(state / self.context['run_id'] / 'started.json',
                           {'schema_version':1, 'run_id':self.context['run_id'],
                            'started_at':'2000-01-01T00:00:00+00:00'})
        result = doctor.watch(state, max_age_hours=192, max_runtime_seconds=2)
        self.assertEqual(result['outcome'], 'PROBLEM')
        self.assertIn('unfinished_run', result['reasons'])
        self.assertIn('missing_completion', result['reasons'])

    def test_auth_failure_is_structured_and_secret_free(self):
        from context_doctor_probes import credential_expiry
        row = credential_expiry(self.root, lambda argv: (1, b'secret-token'))
        self.assertEqual(row[0:2], ('NOT_RUN', 'blocked_credential'))
        self.assertNotIn('secret-token', json.dumps(row))

    def test_explicit_rtk_input_wins_without_ambient_path(self):
        from context_doctor_probes import cli
        binary=self.root/'rtk'; binary.write_text('#!/bin/sh\necho fixture-rtk\n'); binary.chmod(0o700)
        with patch.dict(os.environ,{'PATH':'/nonexistent'}):
            self.assertEqual(cli(self.root,'rtk',['--version'],executable=str(binary)),(0,b'fixture-rtk\n'))
            with self.assertRaises(FileNotFoundError):cli(self.root,'rtk',['--version'])

    def valid_report(self):
        body = "p=r['context'];print(json.dumps({'run_id':p['run_id'],'probe_id':r['spec']['id'],'config_digest':p['config_digest'],'observed_at':r['requested_at'],'outcome':'OK','reason':'measured','facts':{}}))\n"
        config = {'schema_version':1, 'probes':[self.spec]}
        self.context['config_digest'] = doctor.digest(config)
        start = doctor.utc_now()
        row = self.collect(body)
        return {'schema_version':1, 'run_id':self.context['run_id'], 'status':'completed',
                'started_at':start, 'completed_at':doctor.utc_now(), 'repo':str(self.root),
                'config':config, 'config_digest':doctor.digest(config), 'source_digest':'b'*64,
                'probes':[row], 'summary':doctor.summarize([row]),
                'delta':{'baseline_run_id':None, 'baseline_digest':None, 'status':'no_compatible_baseline','changes':[]},
                'procedure_run_id':None, 'monitor':{'status':'disabled'}}

    def test_report_rejects_missing_duplicate_mandatory_and_forged_headline(self):
        report = self.valid_report()
        doctor.validate_report(report)
        mutations = [lambda r:r.update(probes=[]), lambda r:r['probes'].append(r['probes'][0]),
                     lambda r:r['probes'][0].update(required=False),
                     lambda r:r['summary'].update(headline='All healthy'),
                     lambda r:r['probes'][0].update(exit_code=7),
                     lambda r:r.update(schema_version=True)]
        for mutate in mutations:
            modified = copy.deepcopy(report)
            mutate(modified)
            with self.assertRaises(ValueError):
                doctor.validate_report(modified)

    def test_prior_report_cannot_cross_config_scope_or_revision(self):
        report = self.valid_report()
        state = self.root / 'state'
        doctor.atomic_json(state / report['run_id'] / 'report.json', report)
        for config, revision, repo in [('x','b'*64,str(self.root)),
                                       (report['config_digest'],'x',str(self.root)),
                                       (report['config_digest'],'b'*64,'another-repo')]:
            self.assertIsNone(doctor.prior_report(state, config, revision, repo, doctor.utc_now()))
        self.assertIsNotNone(doctor.prior_report(state, report['config_digest'], 'b'*64, str(self.root), doctor.utc_now()))

    def test_fresh_failed_assessment_counts_as_completion(self):
        report = self.valid_report()
        report['probes'][0].update(outcome='PROBLEM', reason='capture_stale')
        report['summary'] = doctor.summarize(report['probes'])
        state = self.root / 'state'
        doctor.atomic_json(state / report['run_id'] / 'started.json',
                           {k:report[k] for k in ('schema_version','run_id','started_at')})
        doctor.atomic_json(state / report['run_id'] / 'report.json', report)
        self.assertEqual(doctor.watch(state, 192, 600)['outcome'], 'OK')

    def test_expired_optional_and_empty_mandatory_config_refuse(self):
        spec = copy.deepcopy(self.spec)
        spec.update(required=False, owner='test', review_by='2000-01-01T00:00:00Z')
        with self.assertRaises(ValueError):
            doctor.validate_config({'schema_version':1,'probes':[spec]})
        with self.assertRaises(ValueError):
            doctor.validate_config({'schema_version':1,'probes':[]})

    def test_default_optional_reviews_cover_october_maintenance(self):
        config=json.loads((SCRIPTS/'context-doctor.config.json').read_text())
        with patch.object(doctor,'utc_now',return_value='2026-10-15T00:00:00Z'):
            self.assertEqual(doctor.validate_config(config),config)
        self.assertEqual({p['id'] for p in config['probes'] if p['required']},
                         {'headroom', 'headroom_table', 'headroom_routing', 'headroom_mcp',
                          'headroom_harvest', 'rtk', 'claude_mem', 'codegraph', 'credential_expiry'})

    def test_default_optional_reviews_cover_november_run_and_still_expire(self):
        config=json.loads((SCRIPTS/'context-doctor.config.json').read_text())
        with patch.object(doctor,'utc_now',return_value='2026-11-19T13:00:00Z'):
            self.assertEqual(doctor.validate_config(config),config)
        with patch.object(doctor,'utc_now',return_value='2027-02-15T00:00:00Z'):
            with self.assertRaises(ValueError):
                doctor.validate_config(config)

    def test_login_near_expiry_is_a_notice_and_ended_login_is_a_problem(self):
        import time
        from context_doctor_probes import credential_expiry
        now=time.time()*1000
        def run(oauth):
            oauth=dict(oauth,accessToken='secret-token')
            row=credential_expiry(self.root,lambda argv:(0,json.dumps({'claudeAiOauth':oauth}).encode()))
            self.assertNotIn('secret-token',json.dumps(row))
            return row[:2]
        day=86400000
        for field,soon,ended,measured in (('refreshTokenExpiresAt','refresh_expiry_soon','refresh_credential_expired','refresh_expiry_measured'),
                                          ('expiresAt','expiry_soon','credential_expired','expiry_measured')):
            self.assertEqual(run({field:now+7*day}),('OK',soon))
            self.assertEqual(run({field:now+20*day}),('OK',measured))
            self.assertEqual(run({field:now-60000}),('PROBLEM',ended))

    def test_capture_recovers_after_quota_failure_without_erasing_history(self):
        import sqlite3
        from context_doctor_probes import capture
        directory=self.root/'.claude-mem';directory.mkdir()
        now=doctor.timestamp(doctor.utc_now())
        health={'consecutiveFailures':0,'lastSuccessAt':int(now.timestamp()*1000),
                'lastErrorAt':int((now-timedelta(days=1)).timestamp()*1000),
                'lastErrorKind':'quota_exhausted','failingSinceAt':None}
        path=directory/'observer-health.json';path.write_text(json.dumps(health))
        with sqlite3.connect(directory/'claude-mem.db') as conn:
            conn.execute('CREATE TABLE observations (created_at_epoch INTEGER)')
            conn.execute('CREATE TABLE sdk_sessions (started_at_epoch INTEGER)')
            conn.execute('INSERT INTO observations VALUES (?)',(int(now.timestamp()*1000),))
            conn.execute('INSERT INTO sdk_sessions VALUES (?)',(int(now.timestamp()*1000),))
        window=(now-timedelta(days=2)).isoformat()
        self.assertEqual(capture(self.root,window)[:2],('OK','capture_persisted'))
        self.assertEqual(json.loads(path.read_text()),health)
        health['consecutiveFailures']=1;path.write_text(json.dumps(health))
        self.assertEqual(capture(self.root,window)[:2],('PROBLEM','capture_errors_recorded'))

    def test_capture_blockers_are_actionable_without_private_metadata(self):
        import sqlite3
        from context_doctor_probes import capture
        directory = self.root / '.claude-mem'; directory.mkdir()
        now = doctor.timestamp(doctor.utc_now())
        ms = int(now.timestamp() * 1000)
        health = {'consecutiveFailures':15, 'lastSuccessAt':ms-1000,
                  'lastErrorAt':ms, 'failingSinceAt':ms,
                  'lastErrorKind':'auth_invalid', 'lastErrorMessage':'secret-payload',
                  'lastErrorAction':'secret-payload', 'lastErrorUrl':'secret-payload',
                  'lastErrorRequestId':'secret-payload', 'lastErrorProvider':'secret-payload',
                  'quotaCooldown':{'active':True, 'armedAt':ms-2000, 'until':ms+3600000,
                                   'message':'secret-payload'}}
        path = directory / 'observer-health.json'
        with sqlite3.connect(directory / 'claude-mem.db') as conn:
            conn.execute('CREATE TABLE observations (created_at_epoch INTEGER)')
            conn.execute('CREATE TABLE sdk_sessions (started_at_epoch INTEGER)')
            conn.execute('INSERT INTO observations VALUES (?)', (ms,))
            conn.execute('INSERT INTO sdk_sessions VALUES (?)', (ms,))
        window = (now-timedelta(days=2)).isoformat()
        def assess():
            path.write_text(json.dumps(health))
            result = capture(self.root, window)
            self.assertNotIn('secret-payload', json.dumps(result))
            self.assertEqual(json.loads(path.read_text()), health)
            return result
        result = assess()
        self.assertEqual(result[:2], ('PROBLEM', 'capture_auth_invalid'))
        self.assertEqual(result[2]['recovery'], 'reauthenticate_claude_code')
        health['consecutiveFailures'] = 0
        self.assertEqual(assess()[:2], ('PROBLEM', 'capture_quota_paused'))
        health['quotaCooldown']['until'] = ms-1000
        self.assertEqual(assess()[:2], ('OK', 'capture_persisted'))
        health['quotaCooldown']['until'] = 'secret-payload'
        self.assertEqual(assess()[:2], ('NOT_RUN', 'capture_cooldown_invalid'))
        health['quotaCooldown']['until'] = ms-1000
        health['consecutiveFailures'] = 1
        health['lastErrorKind'] = 'secret-payload'
        self.assertEqual(assess()[:2], ('PROBLEM', 'capture_errors_recorded'))
        health['lastErrorKind'] = 'auth_invalid'
        health['lastErrorAt'] = ms-2000  # A historical auth error is not active auth failure.
        self.assertNotIn('capture_blocker', assess()[2])

    def test_failed_monitor_start_is_not_hidden_by_successful_completion(self):
        from types import SimpleNamespace
        from contextlib import redirect_stdout
        import io
        report = self.valid_report()
        args = SimpleNamespace(state_dir=str(self.root/'run-state'), monitor_config='fixture',
                               config='fixture', repo=str(self.root), home=str(self.root), rtk_bin=None)
        output = io.StringIO()
        with patch.object(doctor, 'load_json', return_value=report['config']), \
             patch.object(doctor, 'collect_probe', return_value=report['probes'][0]), \
             patch.object(doctor, 'validate_report'), patch.object(doctor, 'render', return_value='fixture'), \
             patch('context_doctor_monitor.check_in', side_effect=[
                 {'status':'failed','reason':'monitor_credential_unavailable'}, {'status':'accepted'}]), \
             redirect_stdout(output):
            self.assertEqual(doctor.run(args), 2)
        self.assertIn('Monitor HTTP start: failed (monitor_credential_unavailable)', output.getvalue())
        evidence = json.loads(next(Path(args.state_dir).glob('*/delivery.json')).read_text())
        self.assertEqual(evidence['start']['status'], 'failed')
        self.assertEqual(evidence['completion']['status'], 'accepted')

    def test_runner_failure_retains_both_monitor_attempts_without_private_error(self):
        from types import SimpleNamespace
        from contextlib import redirect_stderr
        import io
        args = SimpleNamespace(state_dir=str(self.root/'run-state'), monitor_config='fixture', config='fixture')
        with patch.object(doctor, 'load_json', side_effect=ValueError('secret-payload')), \
             patch('context_doctor_monitor.check_in', side_effect=[{'status':'accepted'},
                 {'status':'failed','reason':'monitor_credential_unavailable'}]) as check_in, \
             redirect_stderr(io.StringIO()):
            self.assertEqual(doctor.run(args), 2)
        self.assertEqual([c.args[2] for c in check_in.call_args_list], ['in_progress','error'])
        self.assertEqual(check_in.call_args_list[0].args[1], check_in.call_args_list[1].args[1])
        self.assertFalse(list(Path(args.state_dir).glob('*/report.json')))
        evidence = next(Path(args.state_dir).glob('*/delivery.json')).read_text()
        self.assertEqual(json.loads(evidence)['completion']['status'], 'failed')
        self.assertNotIn('secret-payload', ''.join(p.read_text() for p in Path(args.state_dir).glob('*/*.json')))

    def test_cli_persists_not_run_and_rejects_manual_render_rewrite(self):
        config = self.root / 'config.json'
        spec = dict(self.spec, kind='harness', params={})
        config.write_text(json.dumps({'schema_version':1,'probes':[spec]}))
        state = self.root / 'state'
        result = subprocess.run([sys.executable,str(SCRIPTS/'context_doctor.py'),'run',
                    '--repo',str(self.root),'--home',str(self.root),'--state-dir',str(state),
                    '--config',str(config)],capture_output=True,text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn('Coverage incomplete',result.stdout)
        files = list(state.glob('*/report.json'))
        self.assertEqual(len(files),1)
        report = doctor.validate_report(json.loads(files[0].read_text()))
        self.assertEqual(report['probes'][0]['outcome'],'NOT_RUN')
        self.assertEqual(report['monitor']['status'],'disabled')

    def test_real_parent_kill_leaves_unfinished_attempt(self):
        binary = self.root / '.local/share/mise/shims/rtk'
        binary.parent.mkdir(parents=True)
        marker = self.root / 'child-parent'
        binary.write_text('#!'+sys.executable+'\nimport os,time,pathlib\npathlib.Path('+repr(str(marker))+').write_text(str(os.getppid()))\ntime.sleep(20)\n')
        binary.chmod(0o700)
        config = self.root / 'config.json'
        config.write_text(json.dumps({'schema_version':1,'probes':[dict(self.spec,kind='rtk',timeout_seconds=10,params={})]}))
        state = self.root / 'state'
        process = subprocess.Popen([sys.executable,str(SCRIPTS/'context_doctor.py'),'run',
                   '--repo',str(self.root),'--home',str(self.root),'--state-dir',str(state),
                   '--config',str(config)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            deadline=time.monotonic()+5
            while not marker.exists() and time.monotonic()<deadline:
                time.sleep(0.02)
            self.assertTrue(marker.exists())
            process.kill(); process.wait(timeout=2)
            self.assertEqual(list(state.glob('*/report.json')),[])
            self.assertIn('unfinished_run',doctor.watch(state,192,0)['reasons'])
        finally:
            if process.poll() is None:
                process.kill(); process.wait()
            if marker.exists():
                try: os.killpg(int(marker.read_text()),signal.SIGKILL)
                except ProcessLookupError: pass

    def test_capture_does_not_turn_stale_health_into_continuous_failure(self):
        import sqlite3
        from context_doctor_probes import capture
        directory=self.root/'.claude-mem';directory.mkdir()
        now=doctor.timestamp(doctor.utc_now())
        old=now-timedelta(days=3)
        (directory/'observer-health.json').write_text(json.dumps({'consecutiveFailures':0,
                 'lastSuccessAt':int(old.timestamp()*1000),'lastErrorAt':None,'failingSinceAt':None}))
        with sqlite3.connect(directory/'claude-mem.db') as conn:
            conn.execute('CREATE TABLE observations (created_at_epoch INTEGER)')
            conn.execute('CREATE TABLE sdk_sessions (started_at_epoch INTEGER)')
            conn.execute('INSERT INTO observations VALUES (?)',(int(now.timestamp()*1000),))
            conn.execute('INSERT INTO sdk_sessions VALUES (?)',(int(now.timestamp()*1000),))
        outcome,reason,facts=capture(self.root,(old-timedelta(days=1)).isoformat())
        self.assertEqual((outcome,reason),('PROBLEM','capture_telemetry_stale'))
        self.assertEqual(facts['consecutive_failures'],0)

    def test_no_sessions_is_unknown_not_healthy(self):
        import sqlite3
        from context_doctor_probes import capture
        directory=self.root/'.claude-mem';directory.mkdir()
        (directory/'observer-health.json').write_text(json.dumps({'consecutiveFailures':0}))
        with sqlite3.connect(directory/'claude-mem.db') as conn:
            conn.execute('CREATE TABLE observations (created_at_epoch INTEGER)')
            conn.execute('CREATE TABLE sdk_sessions (started_at_epoch INTEGER)')
        self.assertEqual(capture(self.root,doctor.utc_now())[:2],('NOT_RUN','no_sessions_in_window'))

    def test_refreshable_access_expiry_is_not_claimed_login_expiry(self):
        from context_doctor_probes import credential_expiry
        outcome,reason,facts=credential_expiry(self.root,lambda argv:(0,json.dumps({'claudeAiOauth':
                    {'expiresAt':1,'refreshToken':'secret-token'}}).encode()))
        self.assertEqual((outcome,reason),('NOT_RUN','refresh_expiry_unknown'))
        self.assertNotIn('secret-token',json.dumps(facts))

    def test_nonstring_timestamps_are_malformed_not_crashes(self):
        base="p=r['context'];o={'run_id':p['run_id'],'probe_id':r['spec']['id'],'config_digest':p['config_digest'],'observed_at':None,'outcome':'OK','reason':'measured','facts':{}}\n"
        for value in (None, 3, [], {}):
            row=self.collect(base+'o["observed_at"]='+repr(value)+'\nprint(json.dumps(o))\n')
            self.assertEqual((row['outcome'],row['reason']),('NOT_RUN','malformed_output'))

    def test_nonlocal_url_never_reaches_opener(self):
        from context_doctor_probes import probe, NoRedirect
        spec=dict(self.spec,params={'url':'http://127.0.0.1:80@external.example/health'})
        with patch('context_doctor_probes.urllib.request.build_opener') as opener:
            self.assertEqual(probe(spec,self.context)[:2],('NOT_RUN','nonlocal_probe_refused'))
            opener.assert_not_called()
        self.assertIsNone(NoRedirect().redirect_request(None,None,302,'',{},'https://external.example'))

    def test_socket_permission_denial_is_missing_coverage(self):
        import urllib.error
        from context_doctor_probes import probe
        with patch('context_doctor_probes.urllib.request.build_opener') as opener:
            opener.return_value.open.side_effect=urllib.error.URLError(PermissionError('sandbox denied'))
            self.assertEqual(probe(self.spec,self.context)[:2],('NOT_RUN','permission_denied'))

    def test_invalid_capture_age_cannot_disable_staleness_detection(self):
        for value in (-1,0,True,float('nan'),float('inf'),'24'):
            spec=dict(self.spec,kind='claude_mem',params={'maximum_age_hours':value})
            with self.assertRaises(ValueError):
                doctor.validate_config({'schema_version':1,'probes':[spec]})

    def test_delta_requires_bound_compatible_baseline(self):
        previous=self.valid_report()
        current=self.valid_report()
        current['delta']=doctor.report_delta(previous,current['probes'])
        self.assertIn('unchanged',doctor.render(current,previous))
        with self.assertRaises(ValueError):doctor.render(current)
        altered=copy.deepcopy(previous);altered['probes'][0]['reason']='something_else'
        with self.assertRaises(ValueError):doctor.render(current,altered)
        current['delta']['status']='changed'
        with self.assertRaises(ValueError):doctor.render(current,previous)

    def test_watchdog_rejects_other_scope_and_configuration(self):
        report=self.valid_report();state=self.root/'state'
        doctor.atomic_json(state/report['run_id']/'started.json',{k:report[k] for k in ('schema_version','run_id','started_at')})
        doctor.atomic_json(state/report['run_id']/'report.json',report)
        self.assertIn('scope_mismatch',doctor.watch(state,192,600,'/other',report['config_digest'])['reasons'])
        self.assertIn('config_mismatch',doctor.watch(state,192,600,str(self.root),'other')['reasons'])

    def test_watchdog_recovers_with_fresh_config_after_release(self):
        state=self.root/'state'; old=self.valid_report()
        doctor.atomic_json(state/'old'/'started.json', {'run_id':old['run_id'],'started_at':old['started_at']})
        doctor.atomic_json(state/'old'/'report.json', old)
        self.spec['timeout_seconds']=0.3
        current=self.valid_report()
        doctor.atomic_json(state/'current'/'started.json', {'run_id':current['run_id'],'started_at':current['started_at']})
        doctor.atomic_json(state/'current'/'report.json', current)
        self.assertEqual(doctor.watch(state,192,600,str(self.root),current['config_digest'])['outcome'],'OK')

    def test_malformed_historical_uuid_is_rejected_without_crashing_selection(self):
        state=self.root/'state'; report=self.valid_report(); report['run_id']=17
        doctor.atomic_json(state/'bad'/'report.json',report)
        self.assertIsNone(doctor.prior_report(state,report['config_digest'],report['source_digest'],report['repo'],doctor.utc_now()))
        report=self.valid_report(); report['delta']={'baseline_run_id':17,'baseline_digest':'a'*64,'status':'unchanged','changes':[]}
        with self.assertRaises(ValueError):doctor.validate_report(report)

    def test_sentry_signal_uses_same_checkin_identity_and_no_report_content(self):
        from context_doctor_monitor import check_in
        config=self.root/'monitor.json'
        config.write_text(json.dumps({'organization':'example','monitor_slug':'test',
                           'environment':'test','keychain_service':'test-dsn'}))
        with patch('context_doctor_monitor.subprocess.run') as keychain, patch('context_doctor_monitor.urllib.request.urlopen') as send:
            keychain.return_value=subprocess.CompletedProcess([],0,stdout=b'https://public@o123.ingest.us.sentry.io/456',stderr=b'')
            send.return_value.__enter__.return_value.status=200
            for status in ('in_progress','ok'):
                self.assertEqual(check_in(config,self.context['run_id'],status)['status'],'accepted')
            payloads=[json.loads(call.args[0].data.splitlines()[2]) for call in send.call_args_list]
            self.assertEqual(payloads[0]['check_in_id'],payloads[1]['check_in_id'])
            self.assertEqual(set(payloads[0]),{'check_in_id','monitor_slug','status','environment'})
            self.assertNotIn(str(self.root),str(payloads))

    def test_monitor_failure_is_visible_and_secret_free(self):
        from context_doctor_monitor import check_in
        config=self.root/'monitor.json'
        config.write_text(json.dumps({'organization':'example','monitor_slug':'test',
                           'environment':'test','keychain_service':'test-dsn'}))
        with patch('context_doctor_monitor.subprocess.run') as keychain:
            keychain.return_value=subprocess.CompletedProcess([],1,stdout=b'secret-value',stderr=b'')
            outcome=check_in(config,self.context['run_id'],'ok')
            self.assertEqual(outcome['status'],'failed')
            self.assertNotIn('secret-value',json.dumps(outcome))


    def sentry_failure(self, reason, service='claude-code:EXAMPLE_DSN'):
        sentry={'status':'failed','reason':reason}
        if service:
            sentry['service']=service
        return dict(sentry, sinks={'sentry':dict(sentry), 'heartbeat':{'status':'disabled'}})

    def monitor_outcome(self, **keychain_kwargs):
        from context_doctor_monitor import check_in
        config=self.root/'monitor.json'
        config.write_text(json.dumps({'organization':'example','monitor_slug':'test',
                           'environment':'test','keychain_service':'claude-code:EXAMPLE_DSN'}))
        with patch('context_doctor_monitor.subprocess.run',**keychain_kwargs):
            return check_in(config,self.context['run_id'],'ok')

    def test_monitor_credential_exit_codes_map_to_reasons_with_service(self):
        for code,reason in ((44,'monitor_credential_missing'),(36,'monitor_credential_interaction_not_allowed'),
                            (51,'monitor_credential_denied'),(128,'monitor_credential_denied')):
            outcome=self.monitor_outcome(return_value=subprocess.CompletedProcess([],code,stdout=b'secret-value',stderr=b''))
            self.assertEqual(outcome,self.sentry_failure(reason))
            self.assertNotIn('secret-value',json.dumps(outcome))

    def test_monitor_unknown_credential_exit_keeps_unavailable_reason(self):
        outcome=self.monitor_outcome(return_value=subprocess.CompletedProcess([],1,stdout=b'',stderr=b''))
        self.assertEqual(outcome,self.sentry_failure('monitor_credential_unavailable'))

    def test_monitor_security_timeout_is_credential_timeout(self):
        outcome=self.monitor_outcome(side_effect=subprocess.TimeoutExpired('security',3))
        self.assertEqual(outcome,self.sentry_failure('monitor_credential_timeout'))

    def test_monitor_transport_timeout_stays_delivery_failed(self):
        with patch('context_doctor_monitor.urllib.request.urlopen',side_effect=TimeoutError):
            outcome=self.monitor_outcome(return_value=subprocess.CompletedProcess([],0,stdout=b'https://public@o123.ingest.us.sentry.io/456',stderr=b''))
        self.assertEqual(outcome,self.sentry_failure('monitor_delivery_failed',service=None))

    def test_console_line_shows_reason_with_service(self):
        from types import SimpleNamespace
        from contextlib import redirect_stdout
        import io
        report = self.valid_report()
        args = SimpleNamespace(state_dir=str(self.root/'run-state'), monitor_config='fixture',
                               config='fixture', repo=str(self.root), home=str(self.root), rtk_bin=None)
        output = io.StringIO()
        missing = {'status':'failed','reason':'monitor_credential_missing','service':'claude-code:EXAMPLE_DSN'}
        with patch.object(doctor, 'load_json', return_value=report['config']), \
             patch.object(doctor, 'collect_probe', return_value=report['probes'][0]), \
             patch.object(doctor, 'validate_report'), patch.object(doctor, 'render', return_value='fixture'), \
             patch('context_doctor_monitor.check_in', side_effect=[missing, {'status':'accepted'}]), \
             redirect_stdout(output):
            self.assertEqual(doctor.run(args), 2)
        self.assertIn('Monitor HTTP start: failed (monitor_credential_missing claude-code:EXAMPLE_DSN)', output.getvalue())

    def test_monitor_lines_name_service_on_sentry_lines_only(self):
        missing={'status':'failed','reason':'monitor_credential_missing','service':'claude-code:EXAMPLE_DSN'}
        result=dict(missing, sinks={'sentry':dict(missing),
                                    'heartbeat':{'mode':'advisory','status':'failed','reason':'heartbeat_unavailable'}})
        self.assertEqual(doctor.monitor_lines('start', result),
                         ['Monitor HTTP start: failed (monitor_credential_missing claude-code:EXAMPLE_DSN)',
                          'Monitor HTTP start sentry: failed (monitor_credential_missing claude-code:EXAMPLE_DSN)',
                          'Monitor HTTP start heartbeat: failed [advisory] (heartbeat_unavailable)'])


SECRET = '0123456789abcdef' * 4
RUN_ID = '00000000-0000-4000-8000-000000000001'
DUE = '2026-12-17T13:00:00Z'


def utc(*parts):
    from datetime import datetime, timezone
    return datetime(*parts, tzinfo=timezone.utc)


NOW = utc(2026, 12, 17, 13, 5)


class FakeResponse:
    def __init__(self, status=202, body=b'{"ok":true,"outcome":"recorded"}'):
        self.status, self.body = status, body
        self.requested = []

    def read(self, limit):
        self.requested.append(limit)
        return self.body[:limit]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def http_error(code):
    import io, urllib.error
    return urllib.error.HTTPError(monitor.HEARTBEAT_URL, code, 'fixture', {}, io.BytesIO(b'secret-response-text'))


class HeartbeatSinkTests(unittest.TestCase):
    """Offline: Keychain, opener, clock and sleep are all patched."""

    def setUp(self):
        monitor._SCHEDULES.clear()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.sleeps = []
        self.patches = [patch.object(monitor, '_sleep', side_effect=self.sleeps.append),
                        patch.object(monitor, '_unix_now', side_effect=[1766000000, 1766000002, 1766000004, 1766000006])]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in self.patches:
            item.stop()
        monitor._SCHEDULES.clear()
        self.tmp.cleanup()

    def config(self, value):
        path = self.root / 'monitor.json'
        path.write_text(json.dumps(value))
        return path

    def sentry_keys(self):
        return {'organization':'example', 'monitor_slug':'test', 'environment':'test', 'keychain_service':'test-dsn'}

    def keychain(self, heartbeat=SECRET + '\n', sentry='https://public@o123.ingest.us.sentry.io/456', code=0):
        def run(argv, **kwargs):
            self.assertEqual(argv[:3], ['/usr/bin/security', 'find-generic-password', '-s'])
            self.assertEqual(kwargs.get('timeout'), 3)
            value = heartbeat if argv[3] == monitor.HEARTBEAT_SERVICE else sentry
            if isinstance(value, Exception):
                raise value
            data = value if isinstance(value, bytes) else value.encode()
            return subprocess.CompletedProcess(argv, code, stdout=data, stderr=b'')
        return patch.object(monitor.subprocess, 'run', side_effect=run)

    def send(self, *responses):
        return patch.object(monitor._OPENER, 'open', side_effect=list(responses))

    def beat(self, mode='advisory', status='in_progress', now=NOW, responses=(FakeResponse(),), **keys):
        path = self.config({'heartbeat':{'mode':mode}})
        with keys.pop('keychain', None) or self.keychain(**keys), self.send(*responses) as opener:
            result = monitor.check_in(path, RUN_ID, status, now=now)
        return result, opener

    # R1: config shapes

    def test_config_matrix(self):
        valid = [self.sentry_keys(), {'heartbeat':{'mode':'advisory'}}, {'heartbeat':{'mode':'required'}},
                 dict(self.sentry_keys(), heartbeat={'mode':'required'})]
        partial = self.sentry_keys(); partial.pop('environment')
        invalid = [{}, [], partial, dict(partial, heartbeat={'mode':'advisory'}), {'heartbeat':{}},
                   {'heartbeat':{'mode':'advisory', 'url':'https://example.invalid'}}, {'heartbeat':{'mode':'off'}},
                   {'heartbeat':'advisory'}, {'heartbeat':{'mode':'advisory'}, 'producer':'other'},
                   dict(self.sentry_keys(), extra=1), dict(self.sentry_keys(), organization='bad org')]
        for value in valid:
            self.assertEqual(monitor.load_config(self.config(value)), value)
        for value in invalid:
            with self.subTest(value=value), self.assertRaises((ValueError, TypeError)):
                monitor.load_config(self.config(value))
            with patch.object(monitor.subprocess, 'run') as keychain, patch.object(monitor._OPENER, 'open') as opener:
                self.assertEqual(monitor.check_in(self.config(value), RUN_ID, 'in_progress', now=NOW),
                                 {'status':'failed', 'reason':'monitor_delivery_failed'})
            keychain.assert_not_called(); opener.assert_not_called()
        self.assertEqual(monitor.check_in(None, RUN_ID, 'ok'), {'status':'disabled'})
        with self.keychain(), self.send(FakeResponse()) as opener:
            self.assertEqual(monitor.check_in(self.config({'heartbeat':{'mode':'advisory'}}), RUN_ID, 'finished', now=NOW),
                             {'status':'failed', 'reason':'monitor_delivery_failed'})
        opener.assert_not_called()

    # R1: signing

    def test_signing_vector(self):
        body = monitor.heartbeat_body(RUN_ID, 'in_progress', DUE)
        self.assertEqual(body, b'{"monitor":"weekly-context-doctor","runId":"00000000-0000-4000-8000-000000000001",'
                               b'"status":"start","scheduledAt":"2026-12-17T13:00:00Z"}')
        # Computed independently: printf '%s' 'rhize-routines.1766062800.<body>' | openssl dgst -sha256 -hmac <secret>
        self.assertEqual(monitor.heartbeat_signature(SECRET, 'rhize-routines', 1766062800, body),
                         'v1=de84c4b87cf6c9d9a8df2cc6afd3718ff90ccbaf5b6e948c0809957d2f0255f9')

    def test_request_shape_and_status_mapping(self):
        for status, event in (('in_progress','start'), ('ok','ok'), ('error','error')):
            monitor._SCHEDULES.clear()
            if status != 'in_progress':
                monitor._SCHEDULES[RUN_ID] = (DUE, None)
            result, opener = self.beat(status=status)
            self.assertEqual(result['sinks']['heartbeat'], {'mode':'advisory', 'status':'accepted', 'outcome':'recorded'})
            request = opener.call_args.args[0]
            self.assertEqual(opener.call_args.kwargs['timeout'], 5)
            self.assertEqual((request.full_url, request.get_method()), (monitor.HEARTBEAT_URL, 'POST'))
            self.assertEqual(json.loads(request.data), {'monitor':'weekly-context-doctor', 'runId':RUN_ID,
                                                        'status':event, 'scheduledAt':DUE})
            headers = {k.lower(): v for k, v in request.header_items()}
            self.assertEqual(headers['content-type'], 'application/json')
            self.assertEqual(headers['x-monitor-producer'], 'rhize-routines')
            stamp = int(headers['x-monitor-timestamp'])
            self.assertEqual(headers['x-monitor-signature'],
                             monitor.heartbeat_signature(SECRET, 'rhize-routines', stamp, request.data))
            self.patches[1].stop(); self.patches[1].start()

    # R2: scheduledAt

    def test_scheduled_occurrence_cases(self):
        cases = [
            (utc(2026, 12, 17, 13, 0, 0), ('2026-12-17T13:00:00Z', None)),   # exact 08:00:00 EST
            (utc(2026, 12, 17, 12, 45), (None, 'heartbeat_early_run')),      # 07:45
            (utc(2026, 12, 17, 12, 30), (None, 'heartbeat_early_run')),      # 07:30, exactly 30 min ahead
            (utc(2026, 12, 17, 12, 29), ('2026-12-10T13:00:00Z', None)),     # 07:29 Thursday -> last week
            (utc(2026, 12, 16, 20, 0), ('2026-12-10T13:00:00Z', None)),      # Wednesday
            (utc(2026, 3, 12, 12, 0), ('2026-03-12T12:00:00Z', None)),       # spring week, 08:00 EDT
            (utc(2026, 3, 12, 11, 29), ('2026-03-05T13:00:00Z', None)),      # spring week 07:29 EDT, 166.5 h
            (utc(2026, 3, 9, 15, 0), ('2026-03-05T13:00:00Z', None)),        # after spring forward
            (utc(2026, 11, 5, 13, 0), ('2026-11-05T13:00:00Z', None)),       # fall week, 08:00 EST
            (utc(2026, 11, 2, 15, 0), ('2026-10-29T12:00:00Z', None)),       # after fall back
            (utc(2026, 11, 5, 11, 59), ('2026-10-29T12:00:00Z', None)),      # 167 h 59 min
            (utc(2026, 11, 5, 12, 0), (None, 'heartbeat_catchup_expired')),  # 168 h in the 169 h week
            (utc(2026, 11, 5, 12, 20), (None, 'heartbeat_catchup_expired')), # 07:20 EST, 168 h 20 min
        ]
        for now, expected in cases:
            with self.subTest(now=now.isoformat()):
                self.assertEqual(monitor.scheduled_occurrence(now), expected)

    def test_start_and_finish_reuse_one_run_id_and_scheduled_at(self):
        path = self.config({'heartbeat':{'mode':'required'}})
        with self.keychain(), self.send(FakeResponse(), FakeResponse()) as opener:
            self.assertEqual(monitor.check_in(path, RUN_ID, 'in_progress', now=NOW)['status'], 'accepted')
            # A week later the finish still belongs to the start's occurrence.
            self.assertEqual(monitor.check_in(path, RUN_ID, 'ok', now=utc(2026, 12, 24, 14))['status'], 'accepted')
        bodies = [json.loads(call.args[0].data) for call in opener.call_args_list]
        self.assertEqual([b['status'] for b in bodies], ['start', 'ok'])
        self.assertEqual({(b['runId'], b['scheduledAt']) for b in bodies}, {(RUN_ID, DUE)})

    def test_finish_without_start_sends_nothing(self):
        for mode, top in (('advisory', 'degraded'), ('required', 'failed')):
            result, opener = self.beat(mode=mode, status='ok')
            opener.assert_not_called()
            self.assertEqual(result['status'], top)
            self.assertEqual(result['sinks']['heartbeat']['reason'], 'heartbeat_no_start')

    def test_skipped_start_carries_its_reason_to_the_finish_and_never_fails(self):
        for now, reason in ((utc(2026, 12, 17, 12, 45), 'heartbeat_early_run'),
                            (utc(2026, 11, 5, 12, 20), 'heartbeat_catchup_expired')):
            monitor._SCHEDULES.clear()
            path = self.config({'heartbeat':{'mode':'required'}})
            with self.keychain() as keychain, self.send() as opener:
                start = monitor.check_in(path, RUN_ID, 'in_progress', now=now)
                finish = monitor.check_in(path, RUN_ID, 'error', now=NOW)
            opener.assert_not_called(); keychain.assert_not_called()
            for result in (start, finish):
                self.assertEqual(result['status'], 'degraded')
                self.assertEqual(result['sinks']['heartbeat'], {'mode':'required', 'status':'skipped', 'reason':reason})
            self.assertEqual(self.sleeps, [])

    # R3: transport

    def test_accepted_outcomes(self):
        for outcome in ('recorded', 'duplicate', 'stale'):
            monitor._SCHEDULES.clear()
            result, _ = self.beat(responses=(FakeResponse(body=json.dumps({'ok':True, 'outcome':outcome}).encode()),))
            self.assertEqual(result, {'status':'accepted', 'sinks':{'sentry':{'status':'disabled'},
                                      'heartbeat':{'mode':'advisory', 'status':'accepted', 'outcome':outcome}}})
            self.patches[1].stop(); self.patches[1].start()

    def test_rejections_are_not_retried(self):
        cases = [(FakeResponse(body=b'{"ok":false,"outcome":"recorded"}'), 'heartbeat_bad_response'),
                 (FakeResponse(body=b'{"ok":true,"outcome":"other"}'), 'heartbeat_bad_response'),
                 (FakeResponse(status=200), 'heartbeat_bad_response'),
                 (FakeResponse(body=b'not json'), 'heartbeat_bad_response'),
                 (FakeResponse(body=b'{"ok":true,"outcome":"recorded"}' + b' ' * 4096), 'heartbeat_bad_response'),
                 (http_error(400), 'heartbeat_rejected_400'), (http_error(401), 'heartbeat_unauthorized'),
                 (http_error(302), 'heartbeat_redirect_refused'), (http_error(500), 'heartbeat_bad_response')]
        for response, reason in cases:
            monitor._SCHEDULES.clear()
            with self.subTest(reason=reason):
                result, opener = self.beat(mode='required', responses=(response, FakeResponse()))
                self.assertEqual(opener.call_count, 1)
                self.assertEqual(result['status'], 'failed')
                self.assertEqual(result['sinks']['heartbeat'], {'mode':'required', 'status':'failed', 'reason':reason})
                self.assertNotIn('secret-response-text', json.dumps(result))
            self.assertEqual(self.sleeps, [])
            self.patches[1].stop(); self.patches[1].start()

    def test_response_read_is_bounded(self):
        response = FakeResponse()
        self.beat(responses=(response,))
        self.assertEqual(response.requested, [4097])
        exact = FakeResponse(body=b'{"ok":true,"outcome":"recorded"}'.ljust(4096))
        monitor._SCHEDULES.clear(); self.patches[1].stop(); self.patches[1].start()
        self.assertEqual(self.beat(responses=(exact,))[0]['status'], 'accepted')

    def test_one_retry_for_unavailable_and_network_errors(self):
        import socket, urllib.error
        for first, second, expected in (
                (http_error(503), FakeResponse(), {'status':'accepted', 'outcome':'recorded'}),
                (http_error(503), http_error(503), {'status':'failed', 'reason':'heartbeat_unavailable'}),
                (socket.timeout('secret-timeout'), FakeResponse(body=b'{"ok":true,"outcome":"duplicate"}'),
                 {'status':'accepted', 'outcome':'duplicate'}),
                (urllib.error.URLError('secret-dns'), urllib.error.URLError('secret-dns'),
                 {'status':'failed', 'reason':'heartbeat_delivery_failed'}),
                (http_error(503), http_error(400), {'status':'failed', 'reason':'heartbeat_rejected_400'})):
            monitor._SCHEDULES.clear(); self.sleeps.clear()
            with self.subTest(expected=expected):
                result, opener = self.beat(responses=(first, second, FakeResponse()))
                self.assertEqual(opener.call_count, 2)
                self.assertEqual(self.sleeps, [2])
                self.assertEqual(result['sinks']['heartbeat'], dict(expected, mode='advisory'))
                one, two = (call.args[0] for call in opener.call_args_list)
                self.assertEqual(one.data, two.data)
                self.assertNotEqual(one.get_header('X-monitor-timestamp'), two.get_header('X-monitor-timestamp'))
                self.assertNotEqual(one.get_header('X-monitor-signature'), two.get_header('X-monitor-signature'))
                self.assertEqual(two.get_header('X-monitor-signature'), monitor.heartbeat_signature(
                    SECRET, 'rhize-routines', int(two.get_header('X-monitor-timestamp')), two.data))
                self.assertNotIn('secret-', json.dumps(result))
            self.patches[1].stop(); self.patches[1].start()

    def test_opener_refuses_redirects(self):
        import io, urllib.error, urllib.request
        handlers = monitor._OPENER.handlers
        self.assertTrue(any(isinstance(h, monitor._RefuseRedirect) for h in handlers))
        self.assertFalse(any(type(h) is urllib.request.HTTPRedirectHandler for h in handlers))
        refuse = next(h for h in handlers if isinstance(h, monitor._RefuseRedirect))
        request = urllib.request.Request(monitor.HEARTBEAT_URL, data=b'{}', method='POST')
        for code in (301, 302, 303, 307, 308):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                refuse.redirect_request(request, io.BytesIO(), code, 'Found', {'Location':'https://elsewhere.invalid/'},
                                        'https://elsewhere.invalid/')
            self.assertEqual(caught.exception.code, code)

    def test_invalid_or_unavailable_secret_is_never_sent(self):
        cases = [(SECRET.upper(), 'heartbeat_credential_invalid'), (SECRET[:63], 'heartbeat_credential_invalid'),
                 (SECRET + 'a', 'heartbeat_credential_invalid'), (' ' + SECRET, 'heartbeat_credential_invalid'),
                 (SECRET + '\n\n', 'heartbeat_credential_invalid'), ('', 'heartbeat_credential_invalid'),
                 (b'\xff' * 64, 'heartbeat_credential_invalid'),
                 (OSError('secret-os'), 'heartbeat_credential_unavailable'),
                 (subprocess.TimeoutExpired('security', 3), 'heartbeat_credential_unavailable')]
        for value, reason in cases:
            monitor._SCHEDULES.clear()
            with self.subTest(reason=reason):
                result, opener = self.beat(mode='required', heartbeat=value)
                opener.assert_not_called()
                self.assertEqual(result['sinks']['heartbeat'], {'mode':'required', 'status':'failed', 'reason':reason})
                self.assertNotIn(SECRET[:16], json.dumps(result))
        monitor._SCHEDULES.clear()
        result, opener = self.beat(mode='required', code=44)
        opener.assert_not_called()
        self.assertEqual(result['sinks']['heartbeat']['reason'], 'heartbeat_credential_unavailable')

    # R4: sinks, modes and visibility

    def test_sinks_are_independent(self):
        path = self.config(dict(self.sentry_keys(), heartbeat={'mode':'advisory'}))
        with self.keychain(), self.send(FakeResponse()) as opener, \
             patch.object(monitor.urllib.request, 'urlopen', side_effect=RuntimeError('secret-sentry')):
            result = monitor.check_in(path, RUN_ID, 'in_progress', now=NOW)
        self.assertEqual(opener.call_count, 1)
        self.assertEqual(result['status'], 'failed')
        self.assertEqual(result['sinks']['sentry'], {'status':'failed', 'reason':'monitor_delivery_failed'})
        self.assertEqual(result['sinks']['heartbeat']['status'], 'accepted')
        monitor._SCHEDULES.clear()
        sentry = FakeResponse(status=200)
        with self.keychain(), patch.object(monitor, '_heartbeat', side_effect=RuntimeError('secret-heartbeat')), \
             patch.object(monitor.urllib.request, 'urlopen', return_value=sentry) as sentry_send:
            result = monitor.check_in(path, RUN_ID, 'in_progress', now=NOW)
        self.assertEqual(sentry_send.call_count, 1)
        self.assertEqual(result['sinks']['sentry'], {'status':'accepted'})
        self.assertEqual(result['sinks']['heartbeat'], {'mode':'advisory', 'status':'failed', 'reason':'heartbeat_delivery_failed'})
        self.assertEqual((result['status'], result['reason']), ('degraded', 'heartbeat_delivery_failed'))
        self.assertNotIn('secret-', json.dumps(result))

    def test_advisory_and_required_top_level_status(self):
        sentry = FakeResponse(status=202)
        for mode, top in (('advisory', 'degraded'), ('required', 'failed')):
            monitor._SCHEDULES.clear()
            path = self.config(dict(self.sentry_keys(), heartbeat={'mode':mode}))
            with self.keychain(), self.send(http_error(401)), \
                 patch.object(monitor.urllib.request, 'urlopen', return_value=sentry):
                result = monitor.check_in(path, RUN_ID, 'in_progress', now=NOW)
            self.assertEqual((result['status'], result['reason']), (top, 'heartbeat_unauthorized'))
            self.assertEqual(result['sinks']['sentry'], {'status':'accepted'})
        monitor._SCHEDULES.clear()
        with self.keychain(), self.send(FakeResponse()), patch.object(monitor.urllib.request, 'urlopen', return_value=sentry):
            self.assertEqual(monitor.check_in(path, RUN_ID, 'in_progress', now=NOW)['status'], 'accepted')

    def test_sentry_only_config_keeps_its_top_level_contract(self):
        path = self.config(self.sentry_keys())
        with self.keychain(code=1) as keychain, self.send() as opener:
            result = monitor.check_in(path, RUN_ID, 'ok')
        opener.assert_not_called()
        self.assertEqual(keychain.call_count, 1)
        self.assertEqual((result['status'], result['reason']), ('failed', 'monitor_credential_unavailable'))
        self.assertEqual(result['sinks']['heartbeat'], {'status':'disabled'})
        with self.keychain(sentry=OSError('secret')), self.send():
            self.assertEqual(monitor.check_in(path, RUN_ID, 'ok')['reason'], 'monitor_delivery_failed')

    def test_results_printing_and_evidence_hold_no_secret(self):
        from types import SimpleNamespace
        from contextlib import redirect_stdout
        import io
        holder = DoctorContractTests('test_private_atomic_write')
        holder.setUp()
        self.addCleanup(holder.tearDown)
        report = holder.valid_report()
        path = self.config(dict(self.sentry_keys(), heartbeat={'mode':'advisory'}))
        args = SimpleNamespace(state_dir=str(self.root/'run-state'), monitor_config=str(path),
                               config='fixture', repo=str(self.root), home=str(self.root), rtk_bin=None)
        output = io.StringIO()
        sentry = FakeResponse(status=202)
        with patch.object(doctor, 'load_json', return_value=report['config']), \
             patch.object(doctor, 'collect_probe', return_value=report['probes'][0]), \
             patch.object(doctor, 'validate_report'), patch.object(doctor, 'render', return_value='fixture'), \
             patch.object(monitor, '_utc_now', return_value=NOW), self.keychain(), \
             self.send(FakeResponse(), http_error(503), http_error(503)), \
             patch.object(monitor.urllib.request, 'urlopen', return_value=sentry), redirect_stdout(output):
            code = doctor.run(args)
        self.assertIn(code, (0, 1))  # an advisory heartbeat failure never makes exit 2
        text = output.getvalue()
        self.assertIn('Monitor HTTP start: accepted', text)
        self.assertIn('Monitor HTTP start heartbeat: accepted [advisory] recorded', text)
        self.assertIn('Monitor HTTP completion: degraded (heartbeat_unavailable)', text)
        self.assertIn('Monitor HTTP completion sentry: accepted', text)
        self.assertIn('Monitor HTTP completion heartbeat: failed [advisory] (heartbeat_unavailable)', text)
        evidence = ''.join(p.read_text() for p in Path(args.state_dir).glob('*/*.json'))
        for private in (SECRET, SECRET.upper(), 'public@o123', 'secret-response-text'):
            self.assertNotIn(private, evidence + text)
        delivery = json.loads(next(Path(args.state_dir).glob('*/delivery.json')).read_text())
        self.assertEqual(delivery['completion']['sinks']['heartbeat']['reason'], 'heartbeat_unavailable')
        self.assertEqual(json.loads(next(Path(args.state_dir).glob('*/report.json')).read_text())['monitor'],
                         {'status':'configured'})


if __name__ == '__main__':
    unittest.main()
