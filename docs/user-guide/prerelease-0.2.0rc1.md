# MeldStore 0.2.0rc1 GitHub prerelease

[Documentation](../README.md) / [Release preparation](../release.md)

**Breaking change for existing catalogs.** Start with a new format 2 catalog
and an empty storage location. This release refuses format 1 catalogs and
backups. There is no in-place upgrade, downgrade or format 1 restore.

## Recreate selected data from format 1

Keep the original catalog, backups and payloads together. Use the matching
[format 1 release](../prerelease-0.1.0rc3.md) in a separate environment.
Save the public IDs, metadata and application relationships separately.
Recreate your schemas in a fresh format 2 store.

- For files, use [`export_file()`](../file-export.md) in the old store and
  `import_file()` in the new store. Verify the exported bytes.
- For [structured values](../handlers.md), read with `get()` using the
  original handler and version. Transfer the decoded value between environments
  and write it with `put()` using a compatible handler and version. Verify the
  decoded result because re-encoding can change the bytes. Using `import_file()`
  would create a file record that `get()` cannot decode.

Pass the original public ID as `id=` and supply the metadata on each write.
Rebuild application links through those IDs and verify them before switching.
This procedure does not preserve catalog history.

## What changes for applications

- Public blob IDs remain strings. Supply an ID or use the generated UUID.
  The registry now allocates an integer `row_id` for local relationships.
  Review existing SQL that omits the referenced column. Use
  `REFERENCES ms_blobs(row_id)` for local keys and `REFERENCES ms_blobs(id)`
  for portable text links. See the [catalog contract](../contracts.md).
- Same-backend restores preserve key pairs. For
  [SQLite to PostgreSQL cutover](../postgresql-transfer.md), declare local
  references so each destination can map them through public IDs.
- [Store.find()](../metadata.md) loads selected records in batches of up to
  256 IDs. Pagination and result ordering are unchanged.
- MeldDB is pinned to `4eebe57bcb0e3c64669c32917fd79eef608976ad`.
  This includes the PostgreSQL JSON loader correction. MeldStore validates
  its own SQL tables. See the [provider checks](../evidence/melddb-postgresql-hardening-2026-12-16.md).

## Install from GitHub

Published December 17, 2026 as [v0.2.0rc1](https://github.com/radioflyer28/MeldStore/releases/tag/v0.2.0rc1).
Use Python 3.12+, uv, Git and a [qualified SQLite runtime](../sqlite.md).
In a fresh uv project, choose one installation command.

For the core library, run

```console
uv add "meldstore @ https://github.com/radioflyer28/MeldStore/releases/download/v0.2.0rc1/meldstore-0.2.0rc1-py3-none-any.whl"
```

For [PostgreSQL metadata](../postgresql.md), run

```console
uv add "meldstore[postgres] @ https://github.com/radioflyer28/MeldStore/releases/download/v0.2.0rc1/meldstore-0.2.0rc1-py3-none-any.whl"
```

## Using MeldDB with MeldStore

Either command installs both libraries. Check the versions in the same project.

```console
uv run python -c "from importlib.metadata import version; print(version('meldstore'), version('melddb'))"
```

Expect `0.2.0rc1 0.1.0rc1`. You can import `melddb` directly. Keep the
[Git dependency](https://github.com/radioflyer28/melddb/commit/4eebe57bcb0e3c64669c32917fd79eef608976ad)
that MeldStore installs. The [standalone MeldDB prerelease](https://github.com/radioflyer28/melddb/releases/tag/v0.1.0rc1)
has identical library code, but adding its wheel to this project would give
uv two different sources for MeldDB. Use a separate project to test that wheel.

Fresh installs require GitHub access. Other dependencies use version ranges,
so keep your application's lockfile. Both projects use Apache-2.0.
See the [wheel, source archive and checksums](../evidence/release-0.2.0rc1-2026-12-17.md).

## Tested scope

The [full format 2 workload](../evidence/format-2-workload-2026-12-16.md)
passed 103 operations using 100 synthetic Parquet files totaling 20.04 GB
and 300,000 SQL relationships per adapter. The application links used
public text IDs. [Separate tests](../format-2-verification.md) covered
integer references. The workload ran on merge `f821841` before the version
bump. It covered direct SQLite, MeldDB SQLite and PostgreSQL 17.11 with
S3-compatible RustFS on one Windows host.

Keep a single persistent coordination directory shared by all S3 participants
on one host. AWS, multi-host coordination and full-scale Linux workloads
remain unqualified. Follow the [recovery procedures](../postgresql-recovery.md)
for PostgreSQL tools, quiescence and destination verification.
