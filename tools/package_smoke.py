"""Install each built artifact in a fresh environment, outside the source checkout."""

import argparse
import subprocess
import tarfile
import tempfile
import tomllib
import zipfile
from pathlib import Path

if __package__:
    from .qualification.provider import REPOSITORY, selected_revision
else:
    from qualification.provider import REPOSITORY, selected_revision


def check_archive(artifact):
    """Inspect names before installation: no private inputs or local handoffs."""
    if artifact.suffix == ".whl":
        with zipfile.ZipFile(artifact) as archive:
            names = archive.namelist()
        assert not any(name.startswith("examples/") for name in names)
    else:
        with tarfile.open(artifact) as archive:
            names = archive.getnames()
        assert any(name.endswith("/examples/dataset_catalog.py") for name in names)
    for name in names:
        parts = Path(name).parts
        assert not {".git", ".planning", ".qualification", ".staging"}.intersection(parts), name
        assert not any(part == ".env" or part.startswith(".env.") for part in parts), name
        assert Path(name).suffix.lower() not in {
            ".parquet", ".npz", ".b2nd", ".db", ".sqlite", ".db-wal", ".db-shm",
            ".sqlite-wal", ".sqlite-shm", ".pgcustom",
        }, name


def release_artifacts(directory, version):
    """Reject mixed versions or incomplete builds without deleting old artifacts."""
    expected = {f"meldstore-{version}-py3-none-any.whl", f"meldstore-{version}.tar.gz"}
    artifacts = list(directory.glob("*.whl")) + list(directory.glob("*.tar.gz"))
    if {path.name for path in artifacts} != expected:
        raise RuntimeError(f"Expected exactly the wheel and sdist for {version} in {directory}")
    return sorted(artifacts)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--formats", action="store_true")
    parser.add_argument("--postgres", action="store_true", help="Verify optional PostgreSQL install")
    parser.add_argument("--dist-dir", type=Path, help="Artifact directory (default: checkout dist/)")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    with (root / "pyproject.toml").open("rb") as stream:
        version = tomllib.load(stream)["project"]["version"]
    directory = args.dist_dir.resolve() if args.dist_dir else root / "dist"
    artifacts = release_artifacts(directory, version)
    pin = selected_revision()
    code = f"pin = {pin!r}\nrepo = {REPOSITORY!r}\n" + """
import importlib.metadata
import json
from pathlib import Path
from meldstore import BlobSchema, Catalog, Integer, LocalStorage, MetadataMigration, Predicate, Store, Text, restore_backup
distribution = importlib.metadata.distribution('meldstore')
dependency = importlib.metadata.distribution('melddb')
assert dependency.metadata['License-Expression'] == 'Apache-2.0'
assert any(str(path).endswith('/licenses/LICENSE') for path in dependency.files)
requirements = distribution.requires or []
assert any(f'melddb @ git+{repo}@{pin}'.lower() == requirement.lower() for requirement in requirements)
origin = json.loads(dependency.read_text('direct_url.json'))
assert origin['url'] in (repo, repo.removesuffix('.git'))
assert origin['vcs_info']['vcs'] == 'git' and origin['vcs_info']['commit_id'] == pin
assert distribution.metadata['License-Expression'] == 'Apache-2.0'
assert any(str(path).endswith('/licenses/LICENSE') for path in distribution.files)
assert not any(str(path).startswith('examples/') for path in distribution.files)
Path('source.bin').write_bytes(b'installed artifact payload')
for adapter in ('sqlite', 'melddb'):
    with Catalog(adapter + '.db', adapter=adapter) as catalog:
        schema = BlobSchema('smoke', {'title': Text(required=True)})
        assert catalog.install_schema(schema) == schema.table_name
        assert catalog.install_schema(schema) == schema.table_name
        with catalog.transaction() as tx:
            assert tx.validate_constraints() is None
        store = Store(catalog, LocalStorage(adapter + '-objects'))
        store.install_schema(schema)
        assert catalog.sql('SELECT * FROM pragma_journal_mode', write=False) == [{'journal_mode': 'wal'}]
        assert store.install_query_indexes() == ['ms_gc_pending']
        assert store.install_query_indexes() == []
        blob = store.import_file('source.bin', schema=schema, metadata={'title': 'smoke'})
        target = BlobSchema('smoke', {'title': Text(required=True), 'number': Integer(required=True)}, version=2)
        migration = MetadataMigration('smoke-v2', schema, target, 'add-number', lambda row: dict(row, number=1))
        assert store.migrate(migration, dry_run=True)['migrated_rows'] == 1
        assert store.migrate(migration)['state'] == 'complete'
        edited = store.update_metadata(blob['id'], schema=target, changes={'number': 2}, expected_version=2)
        assert edited['version'] == 3
        assert len(store.find(schema=target, predicates=(Predicate('number', 'gte', 2),))) == 1
        with store.materialize(blob['id']) as payload:
            assert payload.read_bytes() == b'installed artifact payload'
        exported = store.export_file(blob['id'], adapter + '-exported.bin')
        assert exported.read_bytes() == b'installed artifact payload'
        store.delete(blob['id'], expected_version=3)
        assert store.deletion_status(blob['id'])['state'] == 'pending'
    with Catalog(adapter + '.db', adapter=adapter, maintenance=True) as catalog:
        with catalog.transaction() as tx:
            assert tx.validate_constraints() is None
        store = Store(catalog, LocalStorage(adapter + '-objects'))
        assert catalog.maintain_sqlite()['checkpoint']['busy'] == 0
        assert len(store.reconcile()['pending']) == 1
        assert store.cleanup()[0]['state'] == 'done'
        assert store.deletion_status(blob['id'])['state'] == 'done'
        live = store.import_file('source.bin', schema=target, metadata={'title': 'backup', 'number': 4}, id='backup-live')
        catalog.sql('CREATE TABLE app_links(id TEXT REFERENCES ms_blobs(id))')
        catalog.sql("INSERT INTO app_links VALUES('backup-live')")
        store.backup(adapter + '-backup', application={'id':'smoke','schema_revision':'1'})
    restored = restore_backup(adapter + '-backup', adapter + '-restored')
    with Catalog(restored['catalog'], adapter=adapter) as catalog:
        store = Store(catalog, LocalStorage(restored['storage']))
        assert store.stat('backup-live') == live
        assert catalog.sql('SELECT id FROM app_links') == [{'id': 'backup-live'}]
        with store.materialize('backup-live') as payload:
            assert payload.read_bytes() == b'installed artifact payload'
print('Both adapters passed from installed artifact')
"""
    code = ("import importlib.metadata\n"
            f"assert importlib.metadata.version('meldstore') == {version!r}\n") + code
    if args.formats:
        code += """
import numpy as np
import pandas as pd
import polars as pl
import pyarrow as pa
from polars.testing import assert_frame_equal
for adapter in ('sqlite', 'melddb'):
    schema = BlobSchema('formats', {}, handlers=(
        'bytes', 'numpy.npz', 'numpy.blosc2', 'pandas.parquet', 'polars.parquet', 'pyarrow.parquet'))
    with Catalog(adapter + '-formats.db', adapter=adapter) as catalog:
        store = Store(catalog, LocalStorage(adapter + '-formats-objects'))
        store.install_schema(schema)
        values = {'bytes': b'hello', 'numpy.npz': np.arange(6), 'numpy.blosc2': np.arange(6),
                  'pandas.parquet': pd.DataFrame({'x': [1, 2]}),
                  'polars.parquet': pl.DataFrame({'x': [1, 2]}),
                  'pyarrow.parquet': pa.table({'x': [1, 2]})}
        for handler, value in values.items():
            store.put(value, schema=schema, metadata={}, handler=handler, id=handler)
    with Catalog(adapter + '-formats.db', adapter=adapter, maintenance=True) as catalog:
        store = Store(catalog, LocalStorage(adapter + '-formats-objects'))
        store.backup(adapter + '-formats-backup', application={'id':'formats','schema_revision':'1'})
    restored = restore_backup(adapter + '-formats-backup', adapter + '-formats-restored')
    with Catalog(restored['catalog'], adapter=adapter) as catalog:
        store = Store(catalog, LocalStorage(restored['storage']))
        for handler, value in values.items():
            result = store.get(handler)
            if handler.startswith('numpy.'):
                np.testing.assert_array_equal(result, value, strict=True)
            elif handler == 'pandas.parquet':
                pd.testing.assert_frame_equal(result, value)
            elif handler == 'polars.parquet':
                assert_frame_equal(result, value)
            elif handler == 'pyarrow.parquet':
                assert result.equals(value)
            else:
                assert result == value
print('Every optional handler passed from installed artifact')
"""
    dependency_probe = """
import importlib.util
import sys
import meldstore
assert 'psycopg' not in sys.modules
assert callable(meldstore.Catalog.connect_postgres)
assert callable(meldstore.PostgresArchiveTools)
assert callable(meldstore.restore_postgres_backup)
assert callable(meldstore.preflight_sqlite_to_postgres)
assert callable(meldstore.transfer_sqlite_to_postgres)
"""
    if args.postgres:
        dependency_probe += "assert importlib.util.find_spec('psycopg') is not None\n"
    else:
        dependency_probe += "assert importlib.util.find_spec('psycopg') is None\n"
    code = dependency_probe + code
    extras = ["parquet", "numpy", "blosc2", "polars", "arrow"] if args.formats else []
    if args.postgres:
        extras.append("postgres")
    suffix = "[" + ",".join(extras) + "]" if extras else ""
    for artifact in artifacts:
        check_archive(artifact)
        with tempfile.TemporaryDirectory(prefix="meldstore-package-") as directory:
            subprocess.run(
                [
                    "uv",
                    "run",
                    "--no-project",
                    "--isolated",
                    "--with",
                    str(artifact) + suffix,
                    "python",
                    "-I",
                    "-c",
                    code,
                ],
                cwd=directory,
                check=True,
            )
        print(f"Verified {artifact.name}", flush=True)


if __name__ == "__main__":
    main()
