"""Provider-free contracts for isolation, receipt integrity and restored source bytes."""
import json
from pathlib import Path
import stat

import pytest

from test_test_evidence import repository, spec, test_evidence, git

IMAGE = 'sha256:' + 'a' * 64


def test_cleanup_inspection_failure_is_never_clean(monkeypatch, tmp_path):
    adapter = test_evidence.sandbox_adapter()
    sandbox = adapter.DockerSandbox.__new__(adapter.DockerSandbox)
    sandbox.image = IMAGE
    calls = []
    def client(*args, **kwargs):
        calls.append(args)
        if args[0] == 'wait':
            return '0'
        if args[0] in {'rm', 'ps'}:
            raise adapter.SandboxUnavailable('daemon unavailable')
        return 'container-id'
    sandbox.client = client
    with pytest.raises(adapter.CleanupFailed, match='removal could not be verified'):
        sandbox.run(tmp_path, ['python3', 'test.py'], 1)
    run = calls[0]
    assert all(flag in run for flag in ('--network=none', '--read-only', '--cap-drop=ALL', '--no-healthcheck', '--log-driver=none', '--pull=never'))
    assert 'readonly' in run[run.index('--mount') + 1]
    assert '-i' in run and 'HOME=/tmp' in run
    assert any(args[:3] == ('rm', '--force', '--volumes') for args in calls)


def test_snapshot_rejects_same_size_drift_and_excludes_credentials(tmp_path):
    repo = repository(tmp_path)
    (repo / '.envrc').write_text('fake-ambient-secret')
    git(repo, 'add', '.')
    git(repo, 'commit', '-qm', 'credential fixture')
    adapter = test_evidence.sandbox_adapter()
    destination = tmp_path / 'copy'
    destination.mkdir()
    before = adapter.snapshot(repo, destination, test_evidence.run_git)
    assert before == adapter.tree_digest(destination)
    assert not (destination / '.envrc').exists()
    (repo / 'calc.js').write_text((repo / 'calc.js').read_text().replace('a + b', 'a - b'))
    with pytest.raises(adapter.SandboxUnavailable, match='source changed'):
        adapter.snapshot(repo, destination, test_evidence.run_git)


def test_mutation_restores_crlf_bytes_and_executable_mode(tmp_path, monkeypatch):
    repo = repository(tmp_path)
    original = b'exports.add = (a, b) => a + b;\r\n'
    (repo / 'calc.js').write_bytes(original)
    (repo / 'calc.js').chmod(0o755)
    git(repo, 'add', '.')
    git(repo, 'commit', '-qm', 'CRLF fixture')
    adapter = test_evidence.sandbox_adapter()
    seen = []
    class Sandbox:
        def __init__(self, *args):
            pass
        def run(self, root, command, timeout):
            seen.append(((root / 'calc.js').read_bytes(), stat.S_IMODE((root / 'calc.js').stat().st_mode)))
            return 1 if len(seen) == 2 else 0
    monkeypatch.setattr(adapter, 'DockerSandbox', Sandbox)
    result = adapter.execute(repo, spec(repo), IMAGE, test_evidence.run_git)
    assert [r[1] for r in seen] == [0o555] * 3
    assert seen[0][0] == seen[2][0] == original
    assert seen[1][0] == original.replace(b'a + b', b'a - b')
    assert result['before'] != result['after'] and result['mutant'] == 1
    assert (repo / 'calc.js').read_bytes() == original


def test_python_invocation_is_declared_and_digest_bound(tmp_path):
    repo = repository(tmp_path)
    (repo / 'test_calc.py').write_text('import unittest\n')
    git(repo, 'add', '.')
    git(repo, 'commit', '-qm', 'Python fixture')
    value = spec(repo, test_files=['test_calc.py'], test_invocation={'source': 'python_unittest', 'name': 'test_calc.py'})
    validated = test_evidence.validate_spec(value, repo)
    packet = test_evidence.run_evidence(repo, validated, tmp_path / 'packet.json', tmp_path / 'leases')
    assert packet['invocation']['source'] == 'python_unittest'
    assert packet['verdict'] == 'execution_unavailable'
    assert test_evidence.validate_packet(packet, repo)['review_verdict'] == 'unsupported'
    (repo / 'test_calc.py').write_text('changed')
    with pytest.raises(test_evidence.EvidenceError, match='invocation has drifted'):
        test_evidence.validate_packet(packet, repo)
    value['test_files'] = ['test.js']
    with pytest.raises(test_evidence.EvidenceError, match='listed in test_files'):
        test_evidence.validate_spec(value, repo)


def test_python_glob_and_noop_mutation_are_refused(tmp_path):
    repo = repository(tmp_path)
    (repo / 'test_*.py').write_text('import unittest\n')
    value = spec(repo, test_files=['test_*.py'], test_invocation={'source': 'python_unittest', 'name': 'test_*.py'})
    with pytest.raises(test_evidence.EvidenceError, match='canonical'):
        test_evidence.validate_spec(value, repo)
    value = spec(repo)
    value['mutation']['replace'] = value['mutation']['search']
    with pytest.raises(test_evidence.EvidenceError, match='change'):
        test_evidence.validate_spec(value, repo)


def test_policy_hash_covers_producer_and_adapter(tmp_path, monkeypatch):
    adapter = test_evidence.sandbox_adapter()
    module = tmp_path / 'test_sandbox.py'
    producer = tmp_path / 'test_evidence.py'
    module.write_bytes(b'adapter')
    producer.write_bytes(b'producer')
    monkeypatch.setattr(adapter, '__file__', str(module))
    original = adapter.policy_hash()
    producer.write_bytes(b'changed producer')
    assert adapter.policy_hash() != original
    original = adapter.policy_hash()
    module.write_bytes(b'changed adapter')
    assert adapter.policy_hash() != original


@pytest.mark.parametrize('selected_has_test,expected', [(True, 0), (False, 20)])
def test_unittest_harness_runs_only_the_selected_file(tmp_path, selected_has_test, expected):
    import subprocess
    import sys
    adapter = test_evidence.sandbox_adapter()
    tests = tmp_path / 'tests'
    nested = tests / 'nested'
    nested.mkdir(parents=True)
    (nested / '__init__.py').write_text('')
    (nested / 'test_calc.py').write_text('import unittest\nclass Other(unittest.TestCase):\n def test_other(self): self.fail("unselected")\n')
    (tests / 'test_calc.py').write_text('import unittest\n' + ('class Selected(unittest.TestCase):\n def test_selected(self): self.assertTrue(True)\n' if selected_has_test else ''))
    result = subprocess.run([sys.executable, '-I', '-B', '-c', adapter.PYTHON_RUNNER,
                             'python_unittest', 'tests/test_calc.py'], cwd=tmp_path, capture_output=True)
    assert result.returncode == expected, result.stderr


@pytest.mark.parametrize('selected,expected', [
    ('def test_selected(): assert True\n', 0),
    ('def test_selected(): assert False\n', 10),
    ('def test_selected(): raise RuntimeError("unavailable")\n', 20),
    ('import pytest\ndef test_selected(): pytest.skip("unavailable")\n', 20),
    ('VALUE = 1\n', 20),
    ('def test_selected(:\n', 20),
])
def test_pytest_harness_counts_selected_items_and_preserves_failure_classes(tmp_path, selected, expected):
    import os
    import subprocess
    import sys
    adapter = test_evidence.sandbox_adapter()
    (tmp_path / 'test_selected.py').write_text(selected)
    (tmp_path / 'test_other.py').write_text('def test_other(): assert False\n')
    result = subprocess.run([sys.executable, '-I', '-B', '-c', adapter.PYTHON_RUNNER,
                             'python_pytest', 'test_selected.py'], cwd=tmp_path, capture_output=True,
                            env={**os.environ, 'PYTEST_DISABLE_PLUGIN_AUTOLOAD': '1'}, timeout=20)
    assert result.returncode == expected, result.stdout + result.stderr


def test_sandbox_receipt_is_bound_to_observed_packet_and_private_store(tmp_path, monkeypatch):
    monkeypatch.setenv('HOME', str(tmp_path / 'home'))
    adapter = test_evidence.sandbox_adapter()
    packet = {'sandbox': None, 'verdict': 'killed', 'baseline': 0}
    packet['sandbox'] = adapter.record(packet, IMAGE)
    adapter.verify(packet)
    packet['baseline'] = 1
    with pytest.raises(adapter.SandboxUnavailable, match='binding mismatch'):
        adapter.verify(packet)


@pytest.mark.parametrize('image', ['python:latest', 'sha256:abc', '', None])
def test_unpinned_image_never_invokes_docker(image, tmp_path):
    adapter = test_evidence.sandbox_adapter()
    with pytest.raises(adapter.SandboxUnavailable, match='explicit local'):
        adapter.DockerSandbox(image, tmp_path / 'config')


def test_remote_context_and_image_volume_are_refused(tmp_path, monkeypatch):
    adapter = test_evidence.sandbox_adapter()
    # This provider-free contract already substitutes the client; isolate discovery too.
    monkeypatch.setattr(adapter.shutil, 'which', lambda *_args, **_kwargs: '/fixture/docker')
    monkeypatch.setattr(adapter.subprocess, 'Popen', lambda *_args, **_kwargs: pytest.fail('real Docker must not run'))
    monkeypatch.setenv('DOCKER_HOST', 'tcp://remote.example.invalid:2375')
    with pytest.raises(adapter.SandboxUnavailable, match='local Unix'):
        adapter.DockerSandbox(IMAGE, tmp_path / 'remote')
    monkeypatch.setenv('DOCKER_HOST', 'unix:///local-fixture.sock')
    monkeypatch.setattr(adapter.DockerSandbox, 'client', lambda *a, **kw: json.dumps({'Id': IMAGE, 'Config': {'Volumes': {'/data': {}}}}))
    with pytest.raises(adapter.SandboxUnavailable, match='identity'):
        adapter.DockerSandbox(IMAGE, tmp_path / 'volume')


def test_missing_docker_cli_is_unavailable_without_invoking_client(tmp_path, monkeypatch):
    adapter = test_evidence.sandbox_adapter()
    monkeypatch.setattr(adapter.shutil, 'which', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(adapter.DockerSandbox, 'client', lambda *_args, **_kwargs: pytest.fail('client must not run'))
    with pytest.raises(adapter.SandboxUnavailable, match='Docker is unavailable'):
        adapter.DockerSandbox(IMAGE, tmp_path / 'missing')
    assert not (tmp_path / 'missing').exists()


@pytest.mark.parametrize('inspection_error', [None, OSError('Git unavailable'), test_evidence.EvidenceError('Git failed')])
def test_cleanup_failure_names_resource_and_cannot_support_claim(tmp_path, monkeypatch, inspection_error):
    repo = repository(tmp_path)
    monkeypatch.setenv('HOME', str(tmp_path / 'home'))
    adapter = test_evidence.sandbox_adapter()
    name = 'rhize-test-evidence-' + 'f' * 32
    def fail(*a):
        raise adapter.CleanupFailed('cannot verify removal: ' + name)
    monkeypatch.setattr(adapter, 'execute', fail)
    monkeypatch.setattr(test_evidence, 'sandbox_adapter', lambda: adapter)
    if inspection_error is not None:
        fingerprint = test_evidence.working_fingerprint
        calls = []
        def inspect(repo):
            calls.append(repo)
            if len(calls) > 1:
                raise inspection_error
            return fingerprint(repo)
        monkeypatch.setattr(test_evidence, 'working_fingerprint', inspect)
    packet = test_evidence.run_evidence(repo, spec(repo), tmp_path / 'packet.json', tmp_path / 'leases', IMAGE)
    assert packet['verdict'] == 'cleanup_failed'
    assert packet['cleanup']['resource'] == name
    if inspection_error is not None:
        assert packet['repository']['final_working_tree_fingerprint'] is None
        monkeypatch.setattr(test_evidence, 'working_fingerprint', fingerprint)
    assert test_evidence.validate_packet(packet, repo)['review_verdict'] == 'FAIL_REQUIRES_HUMAN'


@pytest.mark.parametrize('startup_delay', [0, .75])
def test_host_client_deadline_terminates_forked_descendants(tmp_path, monkeypatch, startup_delay):
    import os
    import signal
    import subprocess
    import sys
    import time
    adapter = test_evidence.sandbox_adapter()
    sandbox = adapter.DockerSandbox.__new__(adapter.DockerSandbox)
    pids = tmp_path / 'pids'
    cli = tmp_path / 'fixture-cli'
    cli.write_text('#!' + sys.executable + '\nimport os,time\ntime.sleep(' + repr(startup_delay) + ')\nos.fork()\nwith open(' + repr(str(pids)) + ',"a") as f: f.write(str(os.getpid())+"\\n")\ntime.sleep(60)\n')
    cli.chmod(0o700)
    sandbox.binary, sandbox.config, sandbox.env = str(cli), tmp_path, {}
    popen = subprocess.Popen
    def ready_popen(*args, **kwargs):
        process = popen(*args, **kwargs)
        deadline = time.monotonic() + 10
        try:
            while not pids.exists() or len(pids.read_text().splitlines()) != 2:
                assert time.monotonic() < deadline, 'fork fixture did not become ready'
                time.sleep(.01)
        except BaseException:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait(timeout=5)
            raise
        return process
    # Warm the real fork fixture before the client's unchanged cleanup interval begins.
    with monkeypatch.context() as patch:
        patch.setattr(adapter.subprocess, 'Popen', ready_popen)
        with pytest.raises(adapter.SandboxUnavailable, match='deadline'):
            sandbox.client(timeout=.5)
    children = pids.read_text().splitlines()
    assert len(children) == 2
    for pid in children:
        state = subprocess.run(['/bin/ps', '-o', 'stat=', '-p', pid], capture_output=True, text=True).stdout.strip()
        assert not state or state.startswith('Z'), (pid, state)


def test_host_client_still_bounds_slow_startup(tmp_path, monkeypatch):
    import subprocess
    import sys
    adapter = test_evidence.sandbox_adapter()
    sandbox = adapter.DockerSandbox.__new__(adapter.DockerSandbox)
    started = tmp_path / 'started'
    cli = tmp_path / 'fixture-cli'
    cli.write_text('#!' + sys.executable + '\nimport time\ntime.sleep(60)\nopen(' + repr(str(started)) + ',"w").close()\n')
    cli.chmod(0o700)
    sandbox.binary, sandbox.config, sandbox.env = str(cli), tmp_path, {}
    popen, processes = subprocess.Popen, []
    def record_popen(*args, **kwargs):
        process = popen(*args, **kwargs)
        processes.append(process)
        return process
    monkeypatch.setattr(adapter.subprocess, 'Popen', record_popen)
    with pytest.raises(adapter.SandboxUnavailable, match='deadline'):
        sandbox.client(timeout=.5)
    assert len(processes) == 1 and processes[0].poll() is not None
    assert not started.exists()


def test_native_node_invocation_and_scoped_packet_are_bound(tmp_path):
    repo = repository(tmp_path)
    raw = spec(repo, mutation=None, test_invocation={"source": "node_test", "name": "test.js"},
               snapshot_files=["test.js", "calc.js", "package.json"])
    test_evidence.validate_spec(raw, repo)
    packet = test_evidence.run_evidence(repo, raw, tmp_path / "packet.json", tmp_path / "leases")
    assert [row["path"] for row in packet["snapshot_files"]] == ["test.js", "calc.js", "package.json"]
    assert test_evidence.validate_packet(packet, repo)["review_verdict"] == "unsupported"
    packet["snapshot_files"].pop()
    with pytest.raises(test_evidence.EvidenceError, match="every contract file"):
        test_evidence.validate_packet(packet, repo)
    for paths in (["test.js", "calc.js"], ["test.js"], ["test.js", "calc.js", "calc.js"], [], ["./test.js", "calc.js"]):
        with pytest.raises(test_evidence.EvidenceError):
            test_evidence.validate_spec({**raw, "snapshot_files": paths}, repo)
    with pytest.raises(test_evidence.EvidenceError, match="canonical supported"):
        test_evidence.validate_spec({**raw, "test_invocation": {"source": "node_test", "name": "package.json"}}, repo)


def test_scoped_snapshot_requires_tracked_safe_files_and_ignores_unselected_links(tmp_path):
    repo = repository(tmp_path)
    (repo / 'unrelated-link').symlink_to('calc.js')
    (repo / '.env.secret').write_text('fixture-only')
    git(repo, 'add', '.')
    git(repo, 'commit', '-qm', 'unrelated symlink')
    adapter = test_evidence.sandbox_adapter()
    destination = tmp_path / 'selected'
    destination.mkdir()
    adapter.snapshot(repo, destination, test_evidence.run_git, ['calc.js', 'test.js'])
    assert sorted(path.name for path in destination.iterdir()) == ['calc.js', 'test.js']
    for paths, reason in ((['unrelated-link'], 'nonregular'), (['missing.js'], 'not tracked'), (['.env.secret'], 'excluded')):
        with pytest.raises(adapter.SandboxUnavailable, match=reason):
            adapter.snapshot(repo, destination, test_evidence.run_git, paths)
    with pytest.raises(adapter.SandboxUnavailable, match='nonregular'):
        adapter.snapshot(repo, tmp_path / 'full', test_evidence.run_git)


@pytest.mark.parametrize('source,expected', [
    ("const {test}=require('node:test'); test('runs',()=>{});", 0),
    ("", 20),
    ("process.exit(0);", 20),
    ("const {test}=require('node:test'); test.skip('skip',()=>{});", 20),
    ("const {test}=require('node:test'); test.todo('todo');", 20),
    ("const {test}=require('node:test'); test('fail',()=>{throw new Error('failure')});", 20),
    ("const {test}=require('node:test'); test('cancel',{timeout:100},()=>new Promise(()=>{}));", 20),
    ("this is invalid JavaScript!", 20),
])
def test_native_node_driver_requires_completed_real_tests(tmp_path, source, expected):
    import os
    import shutil
    import subprocess
    node = os.environ.get('RHIZE_TEST_NODE') or shutil.which('node')
    assert node, 'Native Node runner tests require Node 22 or later'
    driver = tmp_path / 'driver.mjs'
    driver.write_text(test_evidence.sandbox_adapter().NODE_RUNNER)
    target = tmp_path / 'case.cjs'
    target.write_text(source)
    result = subprocess.run([node, str(driver), str(target)], capture_output=True, timeout=15)
    assert result.returncode == expected, result.stderr.decode()


def test_snapshot_preserves_nested_package_scope(tmp_path):
    repo = repository(tmp_path)
    (repo / 'nested').mkdir()
    (repo / 'nested/package.json').write_text('{"type":"module"}')
    (repo / 'nested/helper.js').write_text('export const value = 1;')
    paths = ['test.js', 'calc.js', 'package.json', 'nested/helper.js']
    with pytest.raises(test_evidence.EvidenceError, match='every contract file'):
        test_evidence.snapshot_paths(repo, paths, {'test.js', 'calc.js'})
    paths.append('nested/package.json')
    assert test_evidence.snapshot_paths(repo, paths, {'test.js', 'calc.js'}) == paths
