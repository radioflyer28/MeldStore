"""One isolated process per adapter, with durable partial evidence."""

import threading
import time
from contextlib import nullcontext
from pathlib import Path

from tools.qualification.concurrency import concurrent
from tools.qualification.evidence import write_report
from tools.qualification.measurements import Measurements
from tools.qualification.operations import operational, uncertain_publication
from tools.qualification.resources import Budget
from tools.qualification.services import VolumeProbeError, record_probe_failure
from tools.qualification.workload import (
    finish_migration,
    ingest,
    metadata_workload,
    migrations,
    opened,
    rollback_publication,
    verify_payloads,
)
from tools.qualify_local import peak_rss


def footprint(root):
    total = 0
    for path in Path(root).rglob('*'):
        try:
            if path.is_file() and not path.is_symlink():
                total += path.stat().st_size
        except FileNotFoundError:
            pass  # A staging file was removed between directory scan and stat.
    return total


def variant(adapter, root, manifest, services, limits):
    work = root / adapter
    work.mkdir(exist_ok=False)
    report = {'adapter': adapter, 'status': 'incomplete', 'operations': [],
              'sampling_interval_seconds': .25, 'sampled_disk_bytes': 0,
              'resource_scope': 'client RSS; variant staging/catalog/archive disk; corpus excluded'}
    metrics = Measurements(lambda: write_report(work / 'report.json', report))
    report['operations'] = metrics.operations
    write_report(work / 'report.json', report)
    stop = threading.Event()
    samples, failures = [], []

    def check_sampler():
        if failures:
            raise failures[0]

    budget = Budget(root, **limits, service_check=services.check_reserve, invariant=check_sampler)

    def sample():
        while not stop.is_set():
            try:
                samples.append(footprint(work))
                budget.check()
            except BaseException as exc:
                if not isinstance(exc, VolumeProbeError):
                    exc = RuntimeError('Resource sampler failed: ' + type(exc).__name__)
                failures.append(exc)
                # Main workload checks Budget at every boundary; supervisor enforces hard timeout.
                stop.set()
            stop.wait(.25)

    monitor = threading.Thread(target=sample, daemon=True)
    monitor.start()

    def stop_sampler():
        stop.set()
        monitor.join(timeout=max(0, budget.deadline - time.monotonic()))

    try:
        with services.database() if adapter == 'postgres' else nullcontext(None) as dsn:
            config = {'adapter': adapter, 'dsn': dsn, 'catalog': work / 'catalog.sqlite',
                      'coordinator': work / 'coordinator', 'options': services.options()}
            with opened(config, initialize=True) as store, metrics.storage(), metrics.catalog(store.catalog):
                ingest(store, manifest, root / 'corpus', metrics, budget)
                metadata_workload(store, manifest, metrics, budget)
                rollback_publication(store, manifest, root / 'corpus', metrics)
                with metrics.operation('export_verify'):
                    verify_payloads(store, manifest, work / 'exports', budget)
            concurrent(config, manifest, metrics, budget)
            uncertain_publication(config, manifest, root / 'corpus', metrics)
            with opened(config, maintenance=True) as store, metrics.storage(), metrics.catalog(store.catalog):
                plan, before = migrations(store, manifest, metrics, budget)
            with opened(config, maintenance=True) as store, metrics.storage(), metrics.catalog(store.catalog):
                finish_migration(store, manifest, metrics, plan, before)
            operational(config, manifest, work, services, metrics, budget)
        # Run object cleanup within the process monitored by the supervisor.
        services.clear_payloads()
        # A final in-flight probe must finish before the adapter can pass.
        stop_sampler()
        budget.check()
        report['status'] = 'passed'
    except BaseException as exc:
        report['status'] = 'failed'
        report['error_type'] = type(exc).__name__
        record_probe_failure(report, exc)
        raise
    finally:
        if not stop.is_set() or monitor.is_alive():
            stop_sampler()
        report['peak_rss_bytes'] = peak_rss()
        report['sampled_service_volume_bytes'] = services.max_volume_bytes
        report['service_disk_unavailable_samples'] = services.volume_samples_unavailable
        report['service_disk_unavailable_reason'] = (
            'Files disappeared during live volume traversal' if services.volume_samples_unavailable else None)
        report['call_count_scope'] = (
            'Wrapped public APIs only; missing counts are unmeasured, not zero or wire round trips')
        if failures:
            record_probe_failure(report, failures[0])
        if report['status'] == 'failed':
            # A second Docker failure collecting stats must not hide the original.
            report['service_resource_snapshot'] = None
            report['service_resource_snapshot_unavailable_reason'] = 'Skipped after adapter failure'
        else:
            report['service_resource_snapshot'] = services.resource_snapshot()
        report['sampled_disk_bytes'] = max([footprint(work), *samples])
        report['elapsed_seconds'] = time.monotonic() - budget.started
        report['pid_recorded'] = False  # Machine/process identifiers are not publishable evidence.
        write_report(work / 'report.json', report)
        # sys.exit remains the supervisor's responsibility; no process-global exit here.
