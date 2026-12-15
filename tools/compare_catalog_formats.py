"""Bounded SQL comparison of two production installers. No payloads or user inputs."""

import argparse
import io
import json
import subprocess
import sys
from itertools import batched, product
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import monotonic, perf_counter
from unittest.mock import patch
from zipfile import ZipFile

import xxhash

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "38b841eaa6b1b70799c471e324285f90c8b4b2bd"
BLOBS, LINKS, ROUNDS = 300, 6000, 3


def measure(source, target, adapter, population, version):
    # Use a fresh interpreter per treatment, including for the current checkout.
    sys.path[:0] = [str(Path(source) / "src"), source]
    import meldstore
    from tools.qualification import find_fixture
    from tools.qualification.key_fixture import identities
    from tools.qualification.key_measure import space
    from tools.qualification.key_probes import connect

    if not Path(meldstore.__file__).resolve().is_relative_to(Path(source) / "src"):
        raise RuntimeError("Unexpected installer")
    ids = identities(BLOBS, population)
    pg = adapter == "postgres"
    key = "row_id" if version == 2 else "id"
    kind = ("BIGINT" if pg else "INTEGER") if version == 2 else "TEXT"
    bind = "%s" if pg else "?"
    with connect(adapter, target) as db:
        with patch.object(find_fixture, "record_id", ids.__getitem__):
            start = perf_counter()
            schema = find_fixture.seed_find(db, count=BLOBS, encoding="mixed")
            seed_rate = BLOBS / (perf_counter() - start)
        if db.sql("SELECT version FROM ms_format", write=False) != [{"version": version}]:
            raise RuntimeError("Unexpected format")
        db.sql(
            f"CREATE TABLE app_links(seq INTEGER PRIMARY KEY, ref {kind} NOT NULL "
            f"REFERENCES ms_blobs({key}) ON DELETE RESTRICT)"
        )
        db.sql("CREATE INDEX app_ref ON app_links(ref)")
        start = perf_counter()
        for batch in batched(range(LINKS), 1000):
            with db.transaction() as tx:
                # Each batch references every public ID. Resolve inside its transaction.
                refs = (
                    {r["id"]: r["row_id"] for r in tx.sql("SELECT id,row_id FROM ms_blobs")}
                    if version == 2
                    else {public: public for public in ids}
                )
                tx.sql_many(
                    f"INSERT INTO app_links VALUES({bind},{bind})",
                    ((i, refs[ids[i % BLOBS]]) for i in batch),
                )
        link_rate = LINKS / (perf_counter() - start)
        rows = db.sql(
            f"SELECT b.id FROM app_links a JOIN ms_blobs b ON a.ref=b.{key} ORDER BY a.seq",
            write=False,
        )
        if [row["id"] for row in rows] != ids * (LINKS // BLOBS):
            raise RuntimeError("Changed relationship")
        store = find_fixture.sql_only_store(db)

        def read(fn):
            expected = fn()
            times = []
            for _ in range(5):
                start = perf_counter()
                actual = fn()
                times.append((perf_counter() - start) * 1000)
                if expected != actual:
                    raise RuntimeError("Unstable public records")
            return expected, median(times)

        record, stat_ms = read(lambda: store.stat(ids[0]))
        page, page_ms = read(lambda: store.find(schema=schema, limit=BLOBS))
        if [r["id"] for r in page] != sorted(ids) or record not in page:
            raise RuntimeError("Incorrect public page")
        digest = xxhash.xxh3_128_hexdigest(json.dumps(page, sort_keys=True, default=str).encode())
        size = space(db)
        indexes = [o for o in size["objects"] if o["kind"] in ("index", "i")]
        (link_index,) = [o["bytes"] for o in indexes if o["name"] == "app_ref"]
        return dict(
            format=version,
            adapter=adapter,
            population=population,
            database_bytes=size["database"],
            index_bytes=sum(o["bytes"] for o in indexes),
            link_index_bytes=link_index,
            seed_per_s=round(seed_rate),
            links_per_s=round(link_rate),
            stat_ms=round(stat_ms, 4),
            page_ms=round(page_ms, 4),
            page_xxh3_128=digest,
        )


def compare(output):
    from tools.qualification.evidence import provenance, write_report
    from tools.qualification.interval_service import IntervalService
    from tools.qualification.key_fixture import ADAPTERS, POPULATIONS
    from tools.qualification.key_probes import database
    from tools.qualification.resources import Budget, fresh_root
    from tools.qualification.services import inspect_resource

    info = provenance()
    root, token = fresh_root(output, [ROOT / path for path in (".git", "src", "tools", "tests")])
    budget = Budget(root, seconds=600)
    runs = []
    archive = subprocess.check_output(
        [
            "git",
            "--no-replace-objects",
            "archive",
            "--format=zip",
            BASELINE,
            "src/meldstore",
            "tools",
        ],
        cwd=ROOT,
    )
    with (
        TemporaryDirectory(dir=root) as tmp,
        IntervalService(root, token, budget.deadline) as service,
    ):
        budget.service_check = service.check_reserve
        with ZipFile(io.BytesIO(archive)) as package:
            package.extractall(tmp)
        for i, adapter, population in product(range(ROUNDS), ADAPTERS, POPULATIONS):
            for version in (1, 2) if i % 2 == 0 else (2, 1):
                budget.check()
                with database(root, service, adapter) as target:
                    args = [
                        tmp if version == 1 else str(ROOT),
                        str(target),
                        adapter,
                        population,
                        version,
                    ]
                    result = subprocess.run(
                        [sys.executable, "-I", __file__, "--worker"],
                        input=json.dumps(args),
                        text=True,
                        stdout=subprocess.PIPE,
                        check=True,
                        timeout=min(60, budget.deadline - monotonic()),
                    )
                    runs.append(dict(round=i + 1, **json.loads(result.stdout)))
            if runs[-1]["page_xxh3_128"] != runs[-2]["page_xxh3_128"]:
                raise RuntimeError("Different public records across versions")
            print(i + 1, adapter, population, "verified", flush=True)
    if (
        inspect_resource("container", service.pg) is not None
        or inspect_resource("volume", service.pg + "-data") is not None
    ):
        raise RuntimeError("Check disposable resource cleanup")
    write_report(
        root / "comparison.json",
        dict(
            provenance=info,
            baseline=BASELINE,
            postgres=service.provenance(),
            blobs=BLOBS,
            links=LINKS,
            rounds=ROUNDS,
            runs=runs,
        ),
    )


if __name__ == "__main__":
    if sys.argv[1:] == ["--worker"]:
        print(json.dumps(measure(*json.load(sys.stdin))))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--output", type=Path, required=True)
        compare(parser.parse_args().output)
