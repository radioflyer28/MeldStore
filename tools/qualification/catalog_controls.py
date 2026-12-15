"""Create synthetic stores and backups with a pinned release in an isolated process."""

import io
import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

# Git commit for v0.1.0rc3. Keep each writer independent of the current installer.
WRITERS = {1: "5318f1fa05980c3af859115fef7c4a56e21d20ad"}


# The pre-adoption key study is a separate control from the release writer.
STUDY = "38b841eaa6b1b70799c471e324285f90c8b4b2bd"


def extract_study(directory):
    """Load the pinned installer, workload and tests without consulting the network."""
    archive = subprocess.check_output(
        ["git", "--no-replace-objects", "archive", "--format=zip", STUDY,
         "src/meldstore", "tools", "pyproject.toml", "uv.lock", "tests/qualification/test_blob_keys.py"],
        cwd=Path(__file__).resolve().parents[2],
    )
    with ZipFile(io.BytesIO(archive)) as package:
        package.extractall(directory)


def create_control(directory, *, version=1, postgres=None):
    """Produce a fresh catalog plus whole-store artifact. Never fetch code at test time."""
    root = Path(__file__).resolve().parents[2]
    writer = directory / "writer"
    writer.mkdir()
    try:
        archive = subprocess.check_output(
            [
                "git",
                "--no-replace-objects",
                "archive",
                "--format=zip",
                WRITERS[version],
                "src/meldstore",
            ],
            cwd=root,
        )
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            f"Compatibility tests need commit {WRITERS[version]} in local Git history"
        ) from exc
    with ZipFile(io.BytesIO(archive)) as package:
        package.extractall(writer)
    # No connection details in process arguments, files or captured test output.
    subprocess.run(
        [sys.executable, "-I", str(Path(__file__).resolve())],
        cwd=directory,
        input=json.dumps({"version": version, "postgres": postgres}),
        text=True,
        timeout=120,
        check=True,
    )


def _populate(store, schema, version, **options):
    source = Path("input.bin")
    source.write_bytes(b"file control\x00")
    store.install_schema(schema)
    store.import_file(source, schema=schema, metadata={"row_id": 71}, id="z-file")
    store.put(
        b"encoded control", schema=schema, metadata={"row_id": 20}, handler="bytes", id="a-encoded"
    )
    store.update_metadata("a-encoded", schema=schema, changes={"row_id": 21}, expected_version=1)
    with store.catalog.transaction() as tx:
        if tx.sql("SELECT version FROM ms_format") != [{"version": version}]:
            raise RuntimeError("Released writer created the wrong format")
        tx.sql(
            "CREATE TABLE app_links (seq INTEGER PRIMARY KEY, blob TEXT NOT NULL "
            "REFERENCES ms_blobs(id) ON DELETE RESTRICT)"
        )
        tx.sql("INSERT INTO app_links VALUES (1, 'z-file'), (2, 'a-encoded'), (3, 'z-file')")
        tx.sql("CREATE INDEX app_links_blob ON app_links(blob)")
        tx.sql(
            "CREATE VIEW app_join AS SELECT a.seq, b.id FROM app_links a "
            "JOIN ms_blobs b ON b.id=a.blob"
        )
    assert store.get("a-encoded") == b"encoded control"
    with store.materialize("z-file") as path:
        assert path.read_bytes() == b"file control\x00"
    page = store.find(schema=schema)
    assert [row["id"] for row in page] == ["a-encoded", "z-file"]
    encoded, raw = page
    assert encoded == store.stat("a-encoded")
    assert encoded["metadata"] == {"row_id": 21} and encoded["version"] == 2
    assert encoded["handler_id"] == "bytes" and encoded["descriptor"] == {}
    assert raw["metadata"] == {"row_id": 71} and raw["version"] == 1
    assert raw["handler_id"] == "file" and "descriptor" not in raw
    assert store.catalog.sql("SELECT * FROM app_join ORDER BY seq") == [
        {"seq": 1, "id": "z-file"},
        {"seq": 2, "id": "a-encoded"},
        {"seq": 3, "id": "z-file"},
    ]
    manifest = store.backup(
        Path("archive"), application={"id": "compat", "schema_revision": "1"}, **options
    )
    assert len(manifest["objects"]) == 2
    expected = {"z-file": b"file control\x00", "a-encoded": b"encoded control"}
    for entry in manifest["objects"]:
        payload = Path("archive/storage") / entry["object_key"]
        assert payload.read_bytes() == expected.pop(entry["id"])
    assert not expected


def _write():
    src = Path("writer/src").resolve()
    sys.path.insert(0, str(src))
    import meldstore as ms

    if not Path(ms.__file__).resolve().is_relative_to(src):
        raise RuntimeError("Compatibility writer must import the pinned package")
    request = json.load(sys.stdin)
    schema = ms.BlobSchema("controls", {"row_id": ms.Integer()}, handlers=("file", "bytes"))
    pg = request["postgres"]
    if pg is None:
        with ms.Catalog("source.sqlite", adapter="sqlite", maintenance=True) as catalog:
            store = ms.Store(catalog, ms.LocalStorage("objects"))
            _populate(store, schema, request["version"])
    else:
        storage = ms.S3Storage(coordination_directory=pg["root"], **pg["options"])
        with ms.Catalog.connect_postgres(pg["dsn"]) as catalog:
            catalog.install_schema(schema)
            catalog.bind_postgres_storage(storage, initialize=True, maintenance=True)
            tools = ms.PostgresArchiveTools(pg["internal"], prefix=tuple(pg["prefix"]))
            _populate(ms.Store(catalog, storage), schema, request["version"], tools=tools)


if __name__ == "__main__":
    _write()
