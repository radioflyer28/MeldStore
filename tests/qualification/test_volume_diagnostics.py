"""Fault injection for the disposable representative workload's volume probes."""

import json
import subprocess
from types import SimpleNamespace

import pytest

from tools.qualification import runner, services
from tools.qualification.resources import ResourceLimit, fresh_root

PRIVATE = "password=hidden /tmp/private-file"


def lab(tmp_path):
    root, token = fresh_root(tmp_path / 'run')
    return services.Services(root, token)


@pytest.mark.parametrize('probe', ['du', 'df'])
@pytest.mark.parametrize('case,reason,code', [
    ('denied', 'permission_denied', 1),
    ('generic', 'command_failed', 125),
    ('malformed', 'invalid_output', 0),
    ('timeout', 'timeout', None),
    ('spawn', 'launch_failed', None),
])
def test_safe_probe_failure(tmp_path, monkeypatch, probe, case, reason, code):
    service = lab(tmp_path)
    calls = []

    def run(args, **kwargs):
        calls.append(args)
        if case == 'timeout':
            raise subprocess.TimeoutExpired(args, 2, stderr=PRIVATE)
        if case == 'spawn':
            raise OSError(PRIVATE)
        return SimpleNamespace(returncode=code, stdout=PRIVATE,
                               stderr=PRIVATE + (': Permission denied' if case == 'denied' else ''))

    monkeypatch.setattr(services.subprocess, 'run', run)
    sample = service.volume_bytes if probe == 'du' else service.free_bytes
    with pytest.raises(ResourceLimit if case == 'timeout' else RuntimeError) as failure:
        sample()
    assert len(calls) == 1
    assert failure.value.diagnostic == {
        'service': 'postgres', 'probe': probe, 'reason': reason, 'exit_code': code, 'attempt': 1}
    assert PRIVATE not in str(failure.value)
    assert service.volume_samples_unavailable == 0


def test_rustfs_failure_after_churn_keeps_reason_and_last_complete_size(tmp_path, monkeypatch):
    service = lab(tmp_path)
    service.max_volume_bytes = 123
    attempts = []

    def run(args, **kwargs):
        if args[-1] != '/data':
            return SimpleNamespace(returncode=0, stdout='500 /var/lib/postgresql/data')
        attempts.append(args)
        gone = "du: cannot access '/data/tmp/unlinked': No such file or directory"
        return SimpleNamespace(returncode=1, stderr=gone if len(attempts) == 1 else
                               gone + '\n' + PRIVATE + ': Permission denied')

    monkeypatch.setattr(services.subprocess, 'run', run)
    with pytest.raises(RuntimeError, match='sampling failed') as failure:
        service.volume_bytes()
    assert len(attempts) == 2
    assert failure.value.diagnostic == {
        'service': 'rustfs', 'probe': 'du', 'reason': 'permission_denied', 'exit_code': 1, 'attempt': 2}
    assert service.max_volume_bytes == 123
    assert service.volume_samples_unavailable == 0


def test_background_failure_survives_adapter_shutdown(tmp_path, monkeypatch):
    from threading import Event

    service = lab(tmp_path)
    finished = Event()

    def fail(*args, **kwargs):
        return SimpleNamespace(returncode=125, stderr=PRIVATE)

    def opening(*args, **kwargs):
        # Wait for the sampler to fail, then emulate another foreground failure.
        assert finished.wait(timeout=5)
        raise RuntimeError('Foreground operation stopped')

    def check(*args):
        try:
            service.volume_bytes()
        finally:
            finished.set()

    monkeypatch.setattr(services.subprocess, 'run', fail)
    monkeypatch.setattr(service, 'check_reserve', check)
    monkeypatch.setattr(service, 'options', dict)
    monkeypatch.setattr(service, 'resource_snapshot', lambda: pytest.fail('unexpected Docker stats'))
    monkeypatch.setattr(runner, 'opened', opening)
    with pytest.raises(RuntimeError, match='Foreground operation stopped'):
        runner.variant('sqlite', service.root, {}, service, {'reserve_bytes': 0})
    text = (service.root / 'sqlite' / 'report.json').read_text()
    assert PRIVATE not in text and service.token not in text
    report = json.loads(text)
    assert report['status'] == 'failed'
    assert report['sampled_service_volume_bytes'] is None
    assert report['volume_probe_failure'] == {
        'service': 'postgres', 'probe': 'du', 'reason': 'command_failed',
        'attempt': 1, 'exit_code': 125}


@pytest.mark.parametrize('stage', ['preflight', 'supervisor', 'adapter', 'cleanup'])
def test_run_retains_sanitized_probe_failure(tmp_path, monkeypatch, stage):
    from tools import qualify_representative as cli
    from tools.qualification import evidence

    error = services.VolumeProbeError('rustfs', 'df' if stage == 'preflight' else 'du',
                                      1, 'permission_denied', 1)

    class Lab:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            if stage == 'cleanup':
                raise RuntimeError('Cleanup failed')

        def provenance(self):
            return {}

        def free_bytes(self, **kwargs):
            if stage == 'preflight':
                raise error
            return 10**15

        def check_reserve(self, *_):
            if stage in ('supervisor', 'cleanup'):
                raise error

    def process(*, target, args):
        def start():
            adapter, output = args[:2]
            folder = output / adapter
            folder.mkdir()
            evidence.write_report(folder / 'report.json', {
                'adapter': adapter, 'status': 'failed', 'volume_probe_failure': error.diagnostic})

        return SimpleNamespace(start=start, is_alive=lambda: False, join=lambda **kwargs: None,
                               exitcode=1)

    output = tmp_path / 'run'
    monkeypatch.setattr(evidence, 'provenance', dict)
    monkeypatch.setattr(services, 'Services', Lab)
    monkeypatch.setattr(cli, 'capacity', lambda *args: {})
    monkeypatch.setattr(cli, 'generate', lambda *args, **kwargs: {'files': [{'bytes': 10}]})
    monkeypatch.setattr(cli.multiprocessing, 'get_context', lambda _: SimpleNamespace(Process=process))
    with pytest.raises(RuntimeError, match='sampling failed|Adapter qualification failed|Cleanup failed'):
        cli.main(['--output', str(output), '--reserve-bytes', '0'])
    report = json.loads((output / 'report.json').read_text())
    assert report['status'] == 'failed'
    assert report['representative_qualified'] is False
    failed = report['adapters']['sqlite'] if stage == 'adapter' else report
    assert failed['volume_probe_failure'] == error.diagnostic
    if stage == 'cleanup':
        assert report['error_type'] == 'RuntimeError'
