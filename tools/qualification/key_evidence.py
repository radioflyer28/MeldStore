"""Evidence gates for paired key trials. No resume from unclean sessions."""

import json
import math
import statistics
from dataclasses import asdict

import xxhash

from tools.qualification.evidence import sanitized, write_report
from tools.qualification.interval_evidence import ROOT, provenance
from tools.qualification.interval_service import MEMORY, STARTUP_SETTINGS
from tools.qualification.key_fixture import (
    ADAPTERS,
    BATCH,
    LAYOUTS,
    PROFILES,
    SEED,
    require,
    schedule,
)
from tools.qualification.key_measure import fingerprint
from tools.qualification.measurements import latency

STUDY = "blob-keys-v1"


def sources():
    info = provenance()
    for name in ("tools/qualify_blob_keys.py", "pyproject.toml"):
        info["sources"][name] = xxhash.xxh3_128((ROOT / name).read_bytes()).hexdigest()
    return info


def config(name, adapters):
    require(
        adapters and len(adapters) == len(set(adapters)) and set(adapters) <= set(ADAPTERS),
        "Unknown or duplicate adapter",
    )
    return dict(
        profile=name if tuple(adapters) == ADAPTERS else "custom",
        scale=name,
        adapters=list(adapters),
        seed=SEED,
        profile_values=asdict(PROFILES[name]),
        batch=BATCH,
        client_bytes=4000000000,
        reserve_bytes=2000000000,
        postgres_bytes=MEMORY,
    )


def save(path, data):
    write_report(path, {"study": STUDY, "report": data, "digest": fingerprint(data)})


def load(path):
    packet = json.loads(path.read_text(encoding="utf-8"))
    sanitized(packet)
    require(
        packet["study"] == STUDY and packet["digest"] == fingerprint(packet["report"]),
        "Evidence digest or study differs",
    )
    return packet["report"]


def positive(x):
    return type(x) in (int, float) and math.isfinite(x) and x > 0


def verify_case(case, profile, links, layout):
    reads = case["reads"]
    names = {"hit", "miss", "filter"}
    names.update(["q0", "q1", "q2", "q3"] if links else ["page256", "page257", "page1000"])
    require(set(case["plans"]) == names - {"miss"} and all(case["plans"].values()), "Missing plan")
    if layout == "A":
        names.update(("api_stat", "api_find"))
    require(
        set(reads) == names and case["payload_calls"] == 0 and case["integrity"] is True,
        "Incomplete reads",
    )
    for item in reads.values():
        raw = item["raw"]
        require(
            len(raw) == profile.samples
            and all(map(positive, raw))
            and item["calls"]["sql"] > 0
            and len(item["expected"]) == 64
            and all(item[k] == v for k, v in latency(raw).items()),
            "Invalid read samples",
        )
    counts = {"publish": profile.blobs if links else profile.catalog}
    if links:
        counts["links"] = profile.links
    require(set(case["writes"]) == set(counts), "Incomplete writes")
    for name, count in counts.items():
        item = case["writes"][name]
        raw = item["batch_seconds"]
        require(
            item["rows"] == count
            and len(raw) == math.ceil(count / BATCH)
            and all(map(positive, raw))
            and item["committed_per_second"] == count / sum(raw)
            and item["calls"]["sql_many"] >= len(raw)
            and len(item["rollback_seconds"]) == 1
            and positive(item["rollback_seconds"][0])
            and item["rollback_rows"] == ((count - 1) % BATCH + 1),
            "Invalid write samples",
        )
    alloc = case["allocation"]
    require(
        positive(alloc["database"])
        and (alloc.get("objects") or alloc.get("objects_unavailable"))
        and case["ddl"]
        and case["statistics"]
        and case["settings"],
        "Missing cost or settings",
    )


def comparable(group):
    for kind in ("relationships", "catalog"):
        first = group[0][kind]
        for entry in group[1:]:
            case = entry[kind]
            require(
                first["fixture"] == case["fixture"] and first["settings"] == case["settings"],
                "Fixture or settings mismatch",
            )
            for name in first["reads"]:
                if not name.startswith("api_"):
                    require(
                        case["reads"][name]["expected"] == first["reads"][name]["expected"],
                        "Read oracle differs",
                    )
    require(len({r["session"] for r in group}) == 1, "Split comparison group")


def verify(report, paused=False):
    cfg = report["config"]
    adapters = cfg["adapters"]
    require(cfg == config(cfg["scale"], adapters), "Configuration mismatch")
    profile = PROFILES[cfg["scale"]]
    cells = schedule(profile, adapters)
    rows = report["results"]
    require(report["status"] == ("paused" if paused else "passed"), "Unclean evidence")
    require(
        0 < len(rows) <= len(cells) and len(rows) % 3 == 0 and (len(rows) < len(cells)) == paused,
        "Incomplete matrix",
    )
    sessions = report["sessions"]
    require(
        sessions and report["source"]["sources"] and report["source"]["provider"], "No provenance"
    )
    index = 0
    for number, session in enumerate(sessions):
        require(
            session["clean"] is True
            and session["start"] == index
            and index < session["stop"] <= len(rows)
            and session["stop"] % 3 == 0
            and session["ended"] >= session["started"]
            and session["seconds"] > 0
            and not session["continuity"]["continuity_lost"]
            and session["peak_rss"] <= cfg["client_bytes"],
            "Unverified session",
        )
        if "postgres" in adapters:
            require(
                session["service"] == sessions[0]["service"]
                and session["service"]["startup_settings"] == STARTUP_SETTINGS
                and session["service"]["memory_limit_bytes"] == MEMORY,
                "Service changed",
            )
        for entry in rows[index : session["stop"]]:
            require(entry["session"] == number, "Session mismatch")
        index = session["stop"]
    require(index == len(rows), "Unowned samples")
    probes = report["probes"]
    require(
        [(p["adapter"], p["layout"]) for p in probes]
        == [(a, k) for a in adapters for k in LAYOUTS],
        "Incomplete probes",
    )
    for p in probes:
        expected = [[p["adapter"], k] for k in "BC"] if p["layout"] == "A" else []
        if p["adapter"] != "postgres" and "postgres" in adapters:
            expected.append(["postgres", p["layout"]])
        require(
            p["conversions"] == expected
            and all(p[k] is True for k in ("restore", "interruption", "reopen")),
            "Failed probe",
        )
    for i, row in enumerate(rows):
        require(row["cell"] == cells[i], "Treatment mismatch")
        for kind in ("relationships", "catalog"):
            verify_case(row[kind], profile, kind == "relationships", row["cell"]["layout"])
        if i % 3 == 2:
            comparable(rows[i - 2 : i + 1])
    return len(rows)


def resume(path, cfg, source):
    data = load(path)
    verify(data, paused=True)
    require(data["config"] == cfg and data["source"] == source, "Checkpoint provenance mismatch")
    return data


def metrics(case):
    result = {"database_bytes": case["allocation"]["database"]}
    objects = case["allocation"].get("objects")
    if objects:
        result["index_bytes"] = sum(r["bytes"] for r in objects if r["kind"] in ("i", "index"))
    for name, item in case["writes"].items():
        result[name + "_rows_s"] = item["committed_per_second"]
        result[name + "_rollback_s"] = item["rollback_seconds"][0]
    for name, item in case["reads"].items():
        if not name.startswith("api_"):
            for q in ("p50", "p95"):
                result[name + "_" + q] = item[q]
    return result


def summarize(report):
    verify(report)
    groups = {}
    rows = report["results"]
    for i in range(0, len(rows), 3):
        trio = rows[i : i + 3]
        cell = trio[0]["cell"]
        for kind in ("relationships", "catalog"):
            values = {row["cell"]["layout"]: metrics(row[kind]) for row in trio}
            key = "/".join([cell["adapter"], cell["population"], kind])
            group = groups.setdefault(key, {})
            for metric in sorted(set.intersection(*(set(v) for v in values.values()))):
                absolute = {k: v[metric] for k, v in values.items()}
                require(all(positive(n) for n in absolute.values()), "Unavailable ratio")
                ratios = {a + "/" + b: absolute[a] / absolute[b] for a, b in ("BA", "CB", "CA")}
                group.setdefault(metric, {"rounds": []})["rounds"].append(
                    dict(round=cell["round"], session=trio[0]["session"], **absolute, **ratios)
                )
    for group in groups.values():
        for values in group.values():
            for pair in ("B/A", "C/B", "C/A"):
                ratios = [r[pair] for r in values["rounds"]]
                values[pair] = dict(
                    median=statistics.median(ratios),
                    low=min(ratios),
                    high=max(ratios),
                    mixed=min(ratios) < 1 < max(ratios),
                )
    return groups
