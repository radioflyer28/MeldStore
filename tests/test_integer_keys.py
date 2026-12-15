"""Catalog-local references and portable public identity."""

import sqlite3
from contextlib import closing

import pytest

from meldstore import (
    BlobSchema,
    Catalog,
    ConstraintError,
    Integer,
    IntegrityError,
    LocalStorage,
    SchemaConflictError,
    Store,
    TransactionError,
    restore_backup,
)
from tools.qualification.catalog_controls import create_control

SCHEMA = BlobSchema("sample", {"row_id": Integer()}, handlers=("bytes",))


@pytest.fixture(params=["sqlite", "melddb"])
def sample(tmp_path, request):
    with Catalog(tmp_path / "catalog.db", adapter=request.param, maintenance=True) as db:
        store = Store(db, LocalStorage(tmp_path / "objects"))
        store.install_schema(SCHEMA)
        db.sql(
            "CREATE TABLE app_link (seq INTEGER PRIMARY KEY, "
            "blob INTEGER NOT NULL REFERENCES ms_blobs(row_id) ON DELETE RESTRICT)"
        )
        yield store


def put(store, public):
    return store.put(b"data", schema=SCHEMA, metadata={"row_id": 876}, handler="bytes", id=public)


def test_remapping_rejects_missing_or_duplicate_identity():
    from meldstore.postgres_transfer import _registry_map, _translate_rows

    rows = [{"id": "first", "row_id": 1}, {"id": "second", "row_id": 2}]
    for broken in (
        rows[:1],
        [rows[0], rows[0]],
        [rows[0], dict(rows[1], row_id=1)],
        [rows[0], dict(rows[1], id="other")],
    ):
        with pytest.raises(IntegrityError):
            _registry_map(rows, broken)
        with pytest.raises(IntegrityError):
            _registry_map(broken, rows)
    for invalid in (3, True, "1"):
        with pytest.raises(IntegrityError):
            _translate_rows([{"ref": invalid}], ("ref",), {1: 10})


def test_format_two_targets_and_guarded_publication(sample, tmp_path):
    db = sample.catalog
    table = SCHEMA.table_name
    db.sql(
        "CREATE TABLE app_text (public TEXT REFERENCES ms_blobs(id), "
        f"record TEXT REFERENCES {table}(id), name TEXT, version INTEGER, "
        "FOREIGN KEY(public,name,version) REFERENCES ms_blobs(id,schema_name,schema_version))"
    )
    prepared = sample.prepare(b"data", schema=SCHEMA, handler="bytes")
    with db.transaction() as tx:
        row = sample.finalize(prepared, tx=tx, schema=SCHEMA, id="z", metadata={"row_id": 876})
        assert "row_id" not in row
        key = tx.sql("SELECT row_id FROM ms_blobs WHERE id=?", ("z",))[0]["row_id"]
        assert type(key) is int
        tx.sql_many("INSERT INTO app_link VALUES(?,?)", [(1, key), (2, key)])
        tx.sql("INSERT INTO app_text VALUES('z','z','sample',1)")
        sample.publish("z", tx=tx)
    assert put(sample, "z") == sample.stat("z")
    second = put(sample, "a")
    assert second["metadata"] == {"row_id": 876}
    assert [r["id"] for r in sample.find(schema=SCHEMA)] == ["a", "z"]
    for sql in (
        "UPDATE ms_blobs SET row_id=98 WHERE id='z'",
        "UPDATE ms_blobs SET id='other' WHERE id='z'",
        f"UPDATE {table} SET ms_blob_row_id=98,version=version+1 WHERE id='z'",
        "INSERT INTO app_link VALUES(3,999)",
    ):
        with pytest.raises(ConstraintError):
            db.sql(sql)
    with pytest.raises(ConstraintError):
        with db.transaction() as tx:
            tx.sql(
                "INSERT INTO ms_blobs(id,schema_name,schema_version) VALUES('x','sample',1),('y','sample',1)"
            )
            tx.sql(
                f"INSERT INTO {table}(id,ms_blob_row_id) SELECT 'x',row_id FROM ms_blobs WHERE id='y'"
            )
    archive = tmp_path / "archive"
    result = sample.backup(archive, application={"id": "links", "schema_revision": "1"})
    assert result["catalog_format"] == 2
    restored = restore_backup(archive, tmp_path / "restore")
    with Catalog(
        restored["catalog"], adapter="sqlite" if db.adapter == "melddb" else "melddb"
    ) as other:
        copy = Store(other, LocalStorage(restored["storage"]))
        assert copy.get("z") == b"data"
        assert other.sql("SELECT row_id FROM ms_blobs WHERE id='z'") == [{"row_id": key}]
        assert other.sql("SELECT blob FROM app_link") == [{"blob": key}] * 2
        assert other.sql("SELECT public FROM app_text") == [{"public": "z"}]
        put(copy, "new")
    db.sql("DELETE FROM app_text")
    with pytest.raises(ConstraintError):
        sample.delete("z", expected_version=1)
    assert sample.get("z") == b"data"


def test_caught_failure_rolls_back_both_kinds_of_link(sample):
    db = sample.catalog
    db.sql("CREATE TABLE app_public (id TEXT REFERENCES ms_blobs(id))")
    prepared = sample.prepare(b"x", schema=SCHEMA, handler="bytes")
    with pytest.raises(TransactionError):
        with db.transaction() as tx:
            sample.finalize(prepared, tx=tx, id="one", schema=SCHEMA, metadata={})
            key = tx.sql("SELECT row_id FROM ms_blobs WHERE id='one'")[0]["row_id"]
            tx.sql("INSERT INTO app_public VALUES('one')")
            sample.publish("one", tx=tx)
            with pytest.raises(ConstraintError):
                tx.sql_many("INSERT INTO app_link VALUES(?,?)", [(1, key), (2, key + 1)])
    for table in ("ms_blobs", "ms_objects", "app_link", "app_public"):
        assert db.sql(f"SELECT * FROM {table}") == []


def test_reused_high_key_does_not_redirect_cleanup(sample):
    put(sample, "first")
    original = sample.catalog.sql("SELECT row_id FROM ms_blobs")
    sample.delete("first", expected_version=1)
    record = put(sample, None)
    assert len(record["id"]) == 32
    assert sample.catalog.sql("SELECT row_id FROM ms_blobs") == original
    sample.cleanup()
    assert sample.get(record["id"]) == b"data"


def test_old_catalog_and_archive_are_refused_before_mutation(tmp_path):
    create_control(tmp_path)
    path = tmp_path / "source.sqlite"
    original = path.read_bytes()
    for adapter in ("sqlite", "melddb"):
        with pytest.raises(SchemaConflictError, match="format"):
            Catalog(path, adapter=adapter, journal_mode="delete")
        assert path.read_bytes() == original
    dest = tmp_path / "restored"
    with pytest.raises(IntegrityError, match="format"):
        restore_backup(tmp_path / "archive", dest)
    assert not dest.exists()


@pytest.mark.parametrize(
    "damage",
    [
        "DROP TABLE ms_format",
        "DROP TRIGGER ms_blob_identity",
        "DROP TRIGGER ms_no_resurrection",
        "DROP TRIGGER ms_objects_immutable",
        "DROP TRIGGER ms_encoding_update",
        f"DROP TRIGGER {SCHEMA.table_name}_ready",
        "PRAGMA ignore_check_constraints=ON; UPDATE ms_format SET version=42",
    ],
)
@pytest.mark.parametrize("adapter", ["sqlite", "melddb"])
def test_mixed_or_unsupported_catalog(tmp_path, adapter, damage):
    path = tmp_path / "broken.db"
    with Catalog(path, adapter=adapter) as db:
        Store(db, LocalStorage(tmp_path / "root")).install_schema(SCHEMA)
    with closing(sqlite3.connect(path, autocommit=True)) as db:
        db.executescript(damage)
    with pytest.raises(SchemaConflictError):
        Catalog(path, adapter=adapter)
