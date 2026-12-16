"""Matched SQL paths, including key resolution. Times exclude oracle work."""

import hashlib
import json
from contextlib import ExitStack, contextmanager
from itertools import batched
from time import perf_counter
from unittest.mock import patch

import obstore

from meldstore import ValidationError
from tools.qualification import interval_fixture as intervals
from tools.qualification.find_fixture import sql_only_store
from tools.qualification.fixture import relationships
from tools.qualification.interval_worker import no_payload
from tools.qualification.key_fixture import (
    BATCH,
    SCHEMA,
    Layout,
    check_all_links,
    fixture,
    identities,
    order,
    ordered,
    record,
    require,
    verify_pages,
)
from tools.qualification.measurements import Measurements, latency


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


@contextmanager
def metadata_only():
    with ExitStack() as stack:
        for name in (
            "get",
            "get_range",
            "get_ranges",
            "head",
            "put",
            "copy",
            "delete",
            "list",
            "open_reader",
            "open_writer",
            "rename",
        ):
            if hasattr(obstore, name):
                stack.enter_context(patch.object(obstore, name, no_payload))
        yield


def space(db):
    result = intervals.allocation(db)
    result.pop("indexes")
    result.pop("unavailable_reason", None)
    if db.adapter == "postgres":
        result["objects"] = db.sql(
            """SELECT relname AS name,relkind::text AS kind,
            pg_relation_size(oid) AS bytes FROM pg_class
            WHERE relnamespace=current_schema()::regnamespace AND relkind IN ('r','i','S')
            ORDER BY relname""",
            write=False,
        )
        result["wal_unavailable"] = "PostgreSQL WAL is cluster-wide"
    else:
        from pathlib import Path

        wal = Path(str(db.path) + "-wal")
        result["wal_bytes"] = wal.stat().st_size if wal.exists() else 0
        try:
            result["objects"] = db.sql(
                """SELECT d.name,coalesce(s.type,'table') AS kind,
                SUM(d.pgsize) AS bytes FROM dbstat d LEFT JOIN sqlite_master s ON d.name=s.name
                GROUP BY d.name,s.type ORDER BY d.name""",
                write=False,
            )
        except ValidationError:
            result["objects_unavailable"] = "dbstat unavailable through adapter"
    return result


def timed_read(fn, expected, profile, check, counter):
    samples = []
    calls = None
    for i in range(profile.samples + profile.warmup):
        check()
        before = counter.calls.copy()
        start = perf_counter()
        result = fn()
        elapsed = perf_counter() - start
        require(result == expected, "Read oracle mismatch")
        observed = dict(counter.calls - before)
        if i >= profile.warmup:
            if calls is None:
                calls = observed
            require(observed == calls, "Read call count changed")
            samples.append(elapsed)
    return dict(raw=samples, **latency(samples), calls=calls, expected=fingerprint(expected))


class Rollback(Exception):
    pass


def write_batches(model, fn, rows, check, counter):
    times = []
    rollback = []
    total = 0
    calls = counter.calls.copy()
    for batch in batched(rows, BATCH):
        check()
        start = perf_counter()
        with model.db.transaction() as tx:
            fn(tx, batch)
        times.append(perf_counter() - start)
        total += len(batch)
    committed = dict(counter.calls - calls)
    check()
    if fn == model.publish:
        extra = [record(100000 + i, f"trial-{i}") for i in range(len(batch))]
    else:
        extra = [(total + i, *row[1:]) for i, row in enumerate(batch)]
    start = perf_counter()
    try:
        with model.db.transaction() as tx:
            fn(tx, extra)
            raise Rollback
    except Rollback:
        rollback.append(perf_counter() - start)
    return dict(
        rows=total,
        batch_seconds=times,
        committed_per_second=total / sum(times),
        rollback_seconds=rollback,
        rollback_rows=len(extra),
        calls=committed,
    )


def plan(db, sql, params):
    explain = "EXPLAIN " if db.adapter == "postgres" else "EXPLAIN QUERY PLAN "
    return db.sql(explain + sql, params, write=False)


def interval_reads(model, group, inputs, read, check):
    # Scan the independent Python generator once for all windows.
    from collections import Counter

    windows = intervals.cases(group) + intervals.boundary_cases(group)
    counts = [Counter() for _ in windows]
    for i, public, _, start, end in relationships(inputs):
        if i % 10000 == 0:
            check()
        for (low, high), counter in zip(windows, counts, strict=True):
            if start < high and end > low:
                counter[public] += 1
    plans = {}
    for i, ((low, high), counter) in enumerate(zip(windows, counts, strict=True)):
        params = (high, low)
        expected = [dict(blob_id=k, matches=counter[k]) for k in sorted(counter)]

        def select(params=params):
            return model.db.sql(model.interval, params, write=False)

        if i < 4:
            name = f"q{i}"
            plans[name] = plan(model.db, model.interval, params)
            read(name, select, expected)
        else:
            require(select() == expected, "Interval boundary mismatch")
    check_all_links(model, inputs, check)
    return plans


def inspect_ddl(db):
    if db.adapter == "postgres":
        return db.sql(
            """SELECT name,ddl FROM ms_pg_layout UNION ALL
            SELECT indexname,indexdef FROM pg_indexes WHERE schemaname='public'
            AND tablename LIKE 'app_%%' ORDER BY name""",
            write=False,
        )
    return db.sql(
        "SELECT name,sql AS ddl FROM sqlite_master WHERE sql IS NOT NULL ORDER BY name", write=False
    )


def measure(db, cell, profile, links, check):
    model = Layout(db, cell["layout"])
    model.install(links)
    size = profile.blobs if links else profile.catalog
    ids = identities(size, cell["population"])
    records = [record(i, ids[i]) for i in order(size)]
    expected = ordered(records)
    counter = Measurements()
    reads = {}
    plans = {}

    def read(name, fn, want):
        reads[name] = timed_read(fn, want, profile, check, counter)

    with counter.catalog(db):
        writes = {"publish": write_batches(model, model.publish, records, check, counter)}
        if links:
            group, inputs = fixture(profile, ids)
            writes["links"] = write_batches(
                model, model.insert_links, relationships(inputs), check, counter
            )
        if model.pg:
            db.sql("ANALYZE")
        else:
            db.maintain_sqlite(analyze=True)
        stats = intervals.statistics(db)
        settings = intervals.settings(db)
        require(bool(stats), "Missing optimizer statistics")
        if model.pg:
            require(settings["server_version"].startswith("17."), "Expected PostgreSQL 17")
        if links:
            intervals.verify_treatment(db, "covering-start", stats, settings)
        allocation = space(db)
        verify_pages(model, records)
        require(not model.read(point="trial-0"), "Write rollback failed")
        plans["hit"] = plan(
            db,
            f"SELECT id,{model.key} AS k FROM ms_blobs WHERE id={model.b} AND state='ready'",
            (ids[0],),
        )
        read("hit", lambda: model.read(point=ids[0]), [record(0, ids[0])])
        read("miss", lambda: model.read(point="missing"), [])
        plans["filter"] = plan(db, *model.select(filtered=True))
        read(
            "filter",
            lambda: model.read(filtered=True),
            [r for r in expected if r["metadata"]["label"] == "group-1"][:100],
        )
        if links:
            plans.update(interval_reads(model, group, inputs, read, check))
        else:
            for n in (256, 257, 1000):
                plans[f"page{n}"] = plan(db, *model.select(limit=n))
                read(f"page{n}", lambda n=n: model.read(limit=n), expected[:n])
        if model.layout == "A":
            from meldstore.query import Order

            store = sql_only_store(db)
            read("api_stat", lambda: store.stat(ids[0]), record(0, ids[0]))
            read(
                "api_find",
                lambda: store.find(schema=SCHEMA, order_by=[Order("label")]),
                expected[:100],
            )
        require(
            settings == intervals.settings(db) and stats == intervals.statistics(db),
            "Optimizer settings or statistics changed",
        )
    ddl = inspect_ddl(db)
    return dict(
        settings=settings,
        statistics=fingerprint(stats),
        ddl=ddl,
        allocation=allocation,
        fixture=fingerprint([records, inputs if links else None]),
        plans=plans,
        writes=writes,
        reads=reads,
        integrity=True,
        payload_calls=0,
    )
