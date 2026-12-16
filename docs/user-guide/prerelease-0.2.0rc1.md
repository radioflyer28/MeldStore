# MeldStore 0.2.0rc1 release candidate

[Documentation](../README.md) / [Release preparation](../release.md)

**Breaking change for existing catalogs.** Start with a new format 2 catalog
and an empty storage location. This candidate refuses format 1 catalogs and
backups. There is no in-place upgrade, downgrade or format 1 restore.

Keep old catalogs, backups and payloads together with their matching
[0.1.0rc3 release](../prerelease-0.1.0rc3.md). If you need those data in
a new store, export the files and application metadata using the old software.
Recreate your schemas, import into fresh storage and rebuild application
relationships using public IDs. Check payloads and links before switching.
A file export alone does not preserve SQL metadata or history.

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

## Try the candidate

This candidate is prepared for a GitHub prerelease. It has not been published.
Use Python 3.12+, uv, Git and a [qualified SQLite runtime](../sqlite.md).
With the wheel in the root of a disposable uv project, run

```console
uv add ./meldstore-0.2.0rc1-py3-none-any.whl
uv run python -c "from importlib.metadata import version; print(version('meldstore'))"
```

Use `uv add "./meldstore-0.2.0rc1-py3-none-any.whl[postgres]"` for
[PostgreSQL metadata](../postgresql.md). The wheel retains the exact public
MeldDB Git dependency. Other dependencies use version ranges. A new uv
project may select newer versions than the qualification environment.
Keep your application's lockfile to reproduce its resolution. A fresh
install needs access to GitHub. MeldStore
and MeldDB use Apache-2.0. A source distribution is also prepared as
`meldstore-0.2.0rc1.tar.gz`.

## Tested scope

The [full format 2 workload](../evidence/format-2-workload-2026-12-16.md)
passed 103 operations using 100 synthetic Parquet files totaling 20.04 GB
and 300,000 SQL relationships per adapter. This measurement used merge
`f821841` before the candidate version bump. It covers direct SQLite,
MeldDB SQLite and PostgreSQL 17.11 with RustFS on one Windows host.

Keep a single persistent coordination directory shared by all S3 participants
on one host. AWS, multi-host coordination and full-scale Linux workloads
remain unqualified. Follow the [recovery procedures](../postgresql-recovery.md)
for PostgreSQL tools, quiescence and destination verification.
