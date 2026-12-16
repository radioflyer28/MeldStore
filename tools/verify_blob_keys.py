"""Independent audit of full key-study evidence, with no DB or service access."""

import hashlib
import json
import math
import random
import sys
from itertools import product
from pathlib import Path
from uuid import UUID

import xxhash


def check(value, reason):
    if not value:
        raise ValueError(reason)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def oracle(n, kind):
    rng = random.Random(271828)
    ids = [
        f"find-{i:04d}" if kind == "short" else UUID(int=rng.getrandbits(128), version=4).hex
        for i in range(n)
    ]
    rows = [
        dict(
            id=k,
            metadata={"label": f"group-{i % 3}", "row_id": i},
            version=1,
            schema_name="keys",
            schema_version=1,
            state="ready",
            token=f"token-{i}",
            storage_id="synthetic",
            object_key=f"objects/{i}",
            byte_size=0,
            digest="0" * 32,
            hash_algorithm="xxh3_128",
            handler_id="file",
            handler_version=1,
        )
        for i, k in enumerate(ids)
    ]
    first = rows[0]
    rows.sort(key=lambda r: (r["metadata"]["label"], r["id"]))
    answers = {
        "hit": [first],
        "miss": [],
        "api_stat": first,
        "api_find": rows[:100],
        "filter": [r for r in rows if r["metadata"]["label"] == "group-1"][:100],
    }
    if n == 10000:
        answers.update({f"page{k}": rows[:k] for k in (256, 257, 1000)})
    else:
        # 3,000 links per blob. Each of the 120 offsets occurs 25 times.
        for j, (lo, hi) in enumerate(((0, 1), (120, 121), (30, 3000), (0, 6120))):
            counts = []
            for i, key in enumerate(ids):
                matches = 25 * sum(lo - 5 < 60 * i + offset < hi for offset in range(120))
                if matches:
                    counts.append(dict(blob_id=key, matches=matches))
            answers[f"q{j}"] = sorted(counts, key=lambda r: r["blob_id"])
    return {name: digest(value) for name, value in answers.items()}


def audit(path):
    packet = json.loads(path.read_text(encoding="utf8"))
    data = packet["report"]
    check(packet["study"] == "blob-keys-v1" and digest(data) == packet["digest"], "Digest")
    check(data["status"] == "passed" and data["config"]["profile"] == "full", "Scope")
    adapters = ("sqlite", "melddb", "postgres")
    pops = ("short", "uuid")
    expected = set(product(adapters, pops, "ABC", (1, 2, 3)))
    answers = {(n, pop): oracle(n, pop) for n, pop in product((100, 10000), pops)}
    probes = data["probes"]
    check(
        len(probes) == 9
        and {(r["adapter"], r["layout"]) for r in probes} == set(product(adapters, "ABC")),
        "Probe coverage",
    )
    check(
        all(r["reopen"] and r["interruption"] and r["restore"] for r in probes)
        and sum(len(r["conversions"]) for r in probes) == 12,
        "Compatibility",
    )
    calls = rollbacks = links = 0
    seen = set()
    sessions = data["sessions"]
    endpoint = 0
    for index, session in enumerate(sessions):
        check(
            session["start"] == endpoint
            and session["clean"]
            and not session["continuity"]["continuity_lost"]
            and session["stop"] % 3 == 0,
            "Session",
        )
        check(
            all(row["session"] == index for row in data["results"][endpoint : session["stop"]]),
            "Ownership",
        )
        endpoint = session["stop"]
    check(endpoint == len(data["results"]) == 54, "Length")
    for entry in data["results"]:
        c = entry["cell"]
        pop = c["population"]
        seen.add((c["adapter"], pop, c["layout"], c["round"]))
        for case, n in (("relationships", 100), ("catalog", 10000)):
            item = entry[case]
            check(item["integrity"] and item["payload_calls"] == 0, "Integrity")
            reference = answers[n, pop]
            check(
                set(item["reads"])
                == {k for k in reference if c["layout"] == "A" or not k.startswith("api_")},
                "Read coverage",
            )
            for key, read in item["reads"].items():
                samples = sorted(read["raw"])
                check(read["expected"] == reference[key], "Oracle")
                check(
                    len(samples) == 40
                    and samples[0] > 0
                    and math.isfinite(samples[-1])
                    and samples[19] == read["p50"]
                    and samples[37] == read["p95"],
                    "Percentiles",
                )
                calls += len(samples)
            check(item["writes"]["publish"]["rows"] == n, "Catalog rows")
            if n == 100:
                check(item["writes"]["links"]["rows"] == 300000, "Relationship rows")
                links += 300000
            for write in item["writes"].values():
                check(
                    len(write["rollback_seconds"]) == 1 and write["rollback_seconds"][0] > 0,
                    "Rollback",
                )
                rollbacks += 1
    check(seen == expected and calls == 30960 and rollbacks == 162, "Matrix")
    return dict(
        study=packet["study"],
        report_digest=packet["digest"],
        source=data["source"]["revision"],
        report_xxh3_128=xxhash.xxh3_128(path.read_bytes()).hexdigest(),
        sessions=len(sessions),
        treatments=len(seen),
        fixtures=len(seen) * 2,
        probes=len(probes),
        verified_reads=calls,
        committed_links=links,
        rollback_trials=rollbacks,
        payload_qualification=False,
    )


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
