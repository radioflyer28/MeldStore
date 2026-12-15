"""Run or verify the bounded metadata-only key study."""

import argparse
import logging
from contextlib import nullcontext
from pathlib import Path

from tools.qualification.execution import ExecutionGuard
from tools.qualification.interval_checkpoint import utc_now
from tools.qualification.interval_evidence import ROOT
from tools.qualification.interval_service import IntervalService
from tools.qualification.key_evidence import (
    comparable,
    config,
    load,
    resume,
    save,
    sources,
    summarize,
    verify,
    verify_case,
)
from tools.qualification.key_fixture import ADAPTERS, LAYOUTS, PROFILES, require, schedule
from tools.qualification.key_measure import measure, metadata_only
from tools.qualification.key_probes import connect, database, probe
from tools.qualification.resources import Budget, fresh_root
from tools.qualification.services import inspect_resource


def run(
    output,
    profile="smoke",
    adapters=ADAPTERS,
    seconds=1800,
    resume_from=None,
    pause_after=None,
    keep_awake=False,
):
    require(0 < seconds <= 21600, "Session budget must be 1 to 21600 seconds")
    cfg = config(profile, adapters)
    scale = PROFILES[profile]
    matrix = schedule(scale, adapters)
    require(
        pause_after is None or 0 < pause_after < len(matrix) and pause_after % 3 == 0,
        "Pause only after a complete group of three layouts",
    )
    source = sources()
    protected = [ROOT / p for p in ("src", "tests", "tools", "docs", "openspec", ".git", ".venv")]
    report = dict(config=cfg, source=source, results=[], sessions=[], probes=[])
    if resume_from:
        protected.append(Path(resume_from).resolve().parent)
        report = resume(resume_from, cfg, source)
    start = len(report["results"])
    require(pause_after is None or pause_after > start, "Already past requested pause")
    root, token = fresh_root(output, protected)
    path = root / "report.json"
    session = dict(start=start, started=utc_now(), seconds=seconds, clean=False)
    report["sessions"].append(session)
    report["status"] = "running"
    save(path, report)
    try:
        with ExecutionGuard(keep_awake=keep_awake) as guard, metadata_only():
            budget = Budget(root, seconds=seconds, invariant=guard.check)
            budget.check()
            provider = (
                IntervalService(root, token, budget.deadline)
                if "postgres" in adapters
                else nullcontext()
            )
            with provider as service:
                if service:
                    budget.service_check = service.check_reserve
                    session["service"] = service.provenance()
                    require(
                        session["service"] == report["sessions"][0]["service"],
                        "Checkpoint service differs",
                    )
                if not start:
                    for adapter in adapters:
                        for layout in LAYOUTS:
                            budget.check()
                            report["probes"].append(probe(root, service, adapter, layout))
                            print("Verified", adapter, layout, flush=True)
                for i, cell in enumerate(matrix[start:], start + 1):
                    adapter = cell["adapter"]
                    print(utc_now(), i, "/", len(matrix), cell, flush=True)
                    row = dict(cell=cell, session=len(report["sessions"]) - 1)
                    for kind in ("relationships", "catalog"):
                        budget.check()
                        with (
                            database(root, service, adapter) as target,
                            connect(adapter, target) as db,
                        ):
                            links = kind == "relationships"
                            row[kind] = measure(db, cell, scale, links, budget.check)
                            verify_case(row[kind], scale, links, cell["layout"])
                    budget.check()
                    report["results"].append(row)
                    if i % 3 == 0:
                        comparable(report["results"][-3:])
                    save(path, report)
                    if i % 3 == 0 and (i == pause_after or (root / "PAUSE").exists()):
                        break
            if service:
                require(
                    inspect_resource("container", service.pg) is None
                    and inspect_resource("volume", service.pg + "-data") is None,
                    "Cleanup failed",
                )
            require(not list(root.glob("key-*")), "Temporary resources remain")
            budget.service_check = None
            require(sources() == source, "Sources changed during execution")
            budget.check()
        stop = len(report["results"])
        session.update(
            clean=True,
            ended=utc_now(),
            stop=stop,
            peak_rss=budget.max_rss,
            continuity=guard.evidence(),
        )
        paused = stop < len(matrix)
        report["status"] = "paused" if paused else "passed"
        verify(report, paused=paused)
        if not paused:
            save(root / "summary.json", summarize(report))
        save(path, report)
        print(report["status"], stop, "treatments", flush=True)
        return report
    except BaseException as exc:
        report.update(status="failed", reason=type(exc).__name__)
        save(path, report)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify", type=Path)
    mode.add_argument("--output", type=Path)
    parser.add_argument("--profile", choices=PROFILES, default="smoke")
    parser.add_argument("--adapters", choices=ADAPTERS, nargs="+", default=ADAPTERS)
    parser.add_argument("--seconds", type=int, default=1800)
    parser.add_argument("--pause-after", type=int)
    parser.add_argument("--resume-from", type=Path)
    parser.add_argument("--keep-awake", action="store_true")
    args = parser.parse_args()
    if args.verify:
        report = load(args.verify)
        count = verify(report, paused=report["status"] == "paused")
        if report["status"] == "passed":
            require(
                load(args.verify.with_name("summary.json")) == summarize(report), "Summary mismatch"
            )
        print("Verified", report["status"], count, "treatments")
        return
    run(
        args.output,
        args.profile,
        args.adapters,
        args.seconds,
        args.resume_from,
        args.pause_after,
        args.keep_awake,
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    main()
