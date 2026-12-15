import pytest

from meldstore import Catalog, SchemaConflictError
from tools.qualification.key_fixture import (
    PROFILES,
    SCHEMA,
    TABLE,
    Layout,
    identities,
    order,
    record,
    schedule,
)


@pytest.mark.parametrize("layout", list("ABC"))
def test_new_installer_cannot_redefine_a_historical_treatment(tmp_path, monkeypatch, layout):
    from meldstore import installation

    monkeypatch.setattr(installation, "FORMAT_VERSION", 2)
    with Catalog(tmp_path / "control.db", adapter="sqlite") as db:
        with pytest.raises(ValueError, match="Historical A/B/C study requires format 1"):
            Layout(db, layout).install()
        assert not db.sql("SELECT name FROM sqlite_master WHERE name='ms_format'")


def test_schedule():
    full = schedule(PROFILES["full"])
    assert len(full) == 54 and full == schedule(PROFILES["full"])
    assert len(schedule(PROFILES["smoke"])) == 18
    assert len(schedule(PROFILES["smoke"], ("sqlite",))) == 6
    for i in range(0, len(full), 3):
        group = full[i : i + 3]
        assert {cell["layout"] for cell in group} == set("ABC")
        assert len({(c["adapter"], c["population"], c["round"]) for c in group}) == 1
    for adapter in ("sqlite", "melddb", "postgres"):
        for kind in ("short", "uuid"):
            cells = [
                c["layout"] for c in full if c["adapter"] == adapter and c["population"] == kind
            ]
            assert set(cells[::3]) == set("ABC")
    assert order(300) == order(300) != list(range(300))
    values = identities(10000, "uuid")
    assert values == identities(10000, "uuid")
    assert all(len(i) == 32 and i[12] == "4" and i[16] in "89ab" for i in values)


@pytest.mark.parametrize("adapter", ["sqlite", "melddb"])
@pytest.mark.parametrize("layout", list("ABC"))
def test_layout(adapter, layout, tmp_path):
    with Catalog(tmp_path / "probe.db", adapter=adapter) as db:
        model = Layout(db, layout)
        model.install()
        ids = identities(4, "uuid")
        with db.transaction() as tx:
            model.publish(tx, [record(i, ids[i]) for i in order(4)])
        assert len(db.sql(f"SELECT row_id FROM {TABLE}")) == 4
        if layout != "A":
            with pytest.raises(SchemaConflictError):
                db.install_schema(SCHEMA)
        assert db.sql("SELECT count(*) AS n FROM ms_blobs") == [{"n": 4}]


@pytest.mark.parametrize("adapter", ["sqlite", "melddb"])
@pytest.mark.parametrize("layout", list("ABC"))
def test_pages(adapter, layout, tmp_path):
    from tools.qualification.key_fixture import verify_pages

    with Catalog(tmp_path / "probe.db", adapter=adapter) as db:
        model = Layout(db, layout)
        model.install(False)
        ids = identities(300, "short")
        rows = [record(i, ids[i]) for i in order(300)]
        with db.transaction() as tx:
            model.publish(tx, rows)
        verify_pages(model, rows)
        assert len(model.read(limit=256)) == 256
        assert model.read(point="missing") == []
        db.sql(f"UPDATE {TABLE} SET label='wrong',version=2 WHERE row_id=4")
        with pytest.raises(ValueError, match="oracle"):
            verify_pages(model, rows)


@pytest.mark.parametrize("adapter", ["sqlite", "melddb"])
@pytest.mark.parametrize("layout", list("ABC"))
def test_probes(tmp_path, adapter, layout):
    from tools.qualification.key_probes import probe

    assert probe(tmp_path, None, adapter, layout)["restore"]


@pytest.mark.parametrize(
    "pairs", [[("a", 1)], [("a", 1), ("a", 2)], [("a", 1), ("b", 1)], [("b", 1), ("a", 2)]]
)
def test_bad_mapping(pairs):
    from tools.qualification.key_probes import check_map

    with pytest.raises(ValueError):
        check_map(pairs, {"a": 1, "b": 2})


@pytest.mark.parametrize("layout", list("ABC"))
@pytest.mark.parametrize("links", [False, True])
def test_measure(tmp_path, layout, links):
    from tools.qualification.key_measure import measure, metadata_only

    with Catalog(tmp_path / "study.db", adapter="sqlite", maintenance=True) as db, metadata_only():
        result = measure(
            db, dict(layout=layout, population="uuid"), PROFILES["smoke"], links, lambda: None
        )
        assert result["reads"]["hit"]["samples"] == 3
        assert result["writes"]["publish"]["committed_per_second"] > 0
        if links:
            assert result["reads"]["q3"]["calls"] == {"sql": 1}
            from tools.qualification.key_fixture import check_all_links, fixture

            _, data = fixture(PROFILES["smoke"], identities(4, "uuid"))
            db.sql("UPDATE app_intervals SET config_id='config-2' WHERE id=0")
            with pytest.raises(ValueError, match="Relationship"):
                check_all_links(Layout(db, layout), data)


def test_guard():
    import obstore

    from tools.qualification.key_measure import metadata_only

    with metadata_only(), pytest.raises(AssertionError):
        obstore.get(None, "forbidden")


def test_checkpoint_workflow(tmp_path):
    from tools.qualification.key_evidence import load, resume, save, verify
    from tools.qualify_blob_keys import run

    first, second = tmp_path / "first", tmp_path / "second"
    report = run(first, adapters=["sqlite"], pause_after=3)
    assert report["config"]["profile"] == "custom"
    path = first / "report.json"
    original = path.read_bytes()
    with pytest.raises(ValueError, match="fresh"):
        run(first, adapters=["sqlite"])
    with pytest.raises(ValueError, match="overlap"):
        run(first / "nested", adapters=["sqlite"], resume_from=path)
    with pytest.raises(ValueError, match="provenance"):
        resume(path, report["config"], {})
    complete = run(second, adapters=["sqlite"], resume_from=path)
    assert path.read_bytes() == original
    assert verify(complete) == 6
    assert len(complete["sessions"]) == 2
    assert load(second / "report.json") == complete
    assert load(second / "summary.json")
    path.write_bytes(original.replace(b"paused", b"failed"))
    with pytest.raises(ValueError, match="digest"):
        load(path)
    with pytest.raises(ValueError, match="private"):
        save(tmp_path / "secret.json", {"dsn": "password=redacted"})


@pytest.fixture(scope="module")
def evidence(tmp_path_factory):
    from tools.qualify_blob_keys import run

    return run(tmp_path_factory.mktemp("test") / "run", adapters=["sqlite"])


@pytest.mark.parametrize(
    "damage",
    [
        "settings",
        "fixture",
        "samples",
        "cleanup",
        "missing",
        "payload",
        "plan",
        "wrong",
        "session",
        "probe",
        "active",
    ],
)
def test_evidence_damage(evidence, damage):
    from copy import deepcopy

    from tools.qualification.key_evidence import verify

    report = deepcopy(evidence)
    cell = report["results"][0]["relationships"]
    if damage in ("settings", "fixture"):
        cell[damage] = "wrong"
    elif damage == "samples":
        cell["reads"]["q0"]["raw"].pop()
    elif damage == "cleanup":
        report["sessions"][0]["clean"] = False
    elif damage == "missing":
        report["results"].pop()
    elif damage == "payload":
        cell["payload_calls"] = 1
    elif damage == "plan":
        cell["plans"].pop("hit")
    elif damage == "wrong":
        cell["reads"]["q2"]["expected"] = "0" * 64
    elif damage == "session":
        report["results"][1]["session"] = 99
    elif damage == "probe":
        report["probes"][1]["restore"] = False
    else:
        report["status"] = "running"
    with pytest.raises(ValueError):
        verify(report)


def test_unavailable_and_regression(evidence):
    from copy import deepcopy

    from tools.qualification.key_evidence import summarize

    report = deepcopy(evidence)
    for entry in report["results"]:
        cell = entry["catalog"]
        cell["allocation"].pop("objects", None)
        cell["allocation"]["objects_unavailable"] = "fixture"
        cell["allocation"]["database"] = 100 if entry["cell"]["layout"] == "A" else 150
    for key, values in summarize(report).items():
        if key.endswith("/catalog"):
            assert "index_bytes" not in values
            assert values["database_bytes"]["B/A"]["median"] == 1.5


def test_interruption(tmp_path, monkeypatch):
    from tools import qualify_blob_keys as runner
    from tools.qualification.key_evidence import load, verify

    def stop(*args):
        raise KeyboardInterrupt

    monkeypatch.setattr(runner, "measure", stop)
    with pytest.raises(KeyboardInterrupt):
        runner.run(tmp_path / "interrupted", adapters=["sqlite"])
    report = load(tmp_path / "interrupted" / "report.json")
    assert report["status"] == "failed" and not report["results"]
    with pytest.raises(ValueError):
        verify(report, paused=True)


def test_mixed_rounds(evidence, monkeypatch):
    from copy import deepcopy
    from dataclasses import replace

    from tools.qualification.key_evidence import config, summarize

    report = deepcopy(evidence)
    rows = {(row["cell"]["layout"], row["cell"]["population"]): row for row in report["results"]}
    prof = replace(PROFILES["smoke"], rounds=3)
    monkeypatch.setitem(PROFILES, "smoke", prof)
    report["config"] = config("smoke", ["sqlite"])
    report["results"] = []
    for cell in schedule(prof, ["sqlite"]):
        row = deepcopy(rows[cell["layout"], cell["population"]])
        row["cell"] = cell
        row["catalog"]["allocation"]["database"] = (
            100 if cell["layout"] == "A" else [80, 105, 75][cell["round"] - 1]
        )
        report["results"].append(row)
    report["sessions"][0]["stop"] = len(report["results"])
    result = summarize(report)["sqlite/uuid/catalog"]["database_bytes"]
    assert result["B/A"] == dict(low=0.75, median=0.8, high=1.05, mixed=True)
    assert result["C/B"]["median"] == 1
