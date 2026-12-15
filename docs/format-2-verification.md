# Catalog format 2 verification

The development build requires a new catalog and fresh storage. It rejects
format 1 catalogs and backups. Keep [released controls](catalog-controls.md)
for regression tests. No catalog upgrader, downgrade or legacy restore is
included. Metadata schema evolution still works within a format 2 catalog.

## Scope and revisions

Tested on 2026-12-15 on one Windows host using Python 3.13.15 and SQLite
3.53.1. The measured implementation was MeldStore
`58648e733f0587cf990185aa44186fecccb26457` with the unchanged MeldDB pin
`01e27441d7512f85663c8a86986429d62a69bff9`. The smoke and comparison
reports recorded clean source trees. Source fingerprints and the frozen
lockfile matched after the runs. See the [paired SQL comparison](evidence/catalog-formats-2026-12-15.md)
for storage, performance regressions and reproducible measurements.

PostgreSQL 17.11 and RustFS used disposable Docker services on loopback,
ephemeral credentials and one persistent local coordinator per binding.
The exact images were
`postgres:17@sha256:67f41722b7a8cbdb868a44a4995c846eddfdc2973bccb291ce937dce88ad5675`
and `rustfs/rustfs:1.0.0-rc.6@sha256:97171b3d72cd47dc81000f92ea84de25608bfc35a94c965501afaeb5d99f6035`.
The PostgreSQL adapter used psycopg 3.3.8. These tests cover neither AWS nor
multi-host coordination. The pinned provider emitted psycopg warnings about
closures in serialization functions. Long-running resource use remains unqualified.

## Integrated results

- PostgreSQL lab run `20261215T222925Z-11bdfb` passed 285 tests without
  skips. It exercised identity ownership and bounds, rollback gaps, schema
  drift, foreign-key guards, shared publication failure, lost responses,
  retirement, native archive recovery and verified cutover. Both SQLite
  adapters were sources. A swap between valid local references had to fail
  despite matching counts and valid foreign keys.
- The separate RustFS lab passed 27 tests and its create-only, multipart,
  outage and cleanup checks. The 32 MiB and 256 MiB import, materialization
  and export probes completed. Both service labs reported cleanup.
- The synthetic smoke profile passed on direct SQLite, SQLite via MeldDB
  and PostgreSQL with RustFS. It used four generated Parquet files totaling
  10,350,345 bytes and 2,000 application links. The SQLite variants each
  recorded 34 operations and PostgreSQL recorded 32. They included verified
  exports, concurrent clients, rollback and uncertain publication, interrupted
  and resumed schema changes, backup interruption, corrupt and occupied target
  rejection, full restore, and cleanup. Both SQLite variants also completed
  preflight and transfer to fresh PostgreSQL targets. Post-run inspection
  found all five smoke resources and both comparison resources absent.
- The smoke application uses portable text links. The integer-specific
  deployment tests separately checked remapped and repeated links, nullable
  values, explicit composite targets, same-catalog key preservation and
  verified retrieval. See the [cutover guide](postgresql-transfer.md).
- All five opt-in live workload tests passed. In addition to the three
  adapter workflows, both SQLite sources passed a separate preflight and
  cutover with 300,000 synthetic text links, four small files and an explicit
  301,040-row metadata limit. This exercises the larger SQL workload only.

## Test and packaging checks

- Frozen test extra on its own passed 959 tests and skipped 389. The skips
  included 285 PostgreSQL, 27 RustFS, five opt-in workload cases, 65 optional
  dependency cases and seven Windows symlink cases. The service suites and
  optional installations were exercised separately. Counts across runs overlap.
- The all-extras suite excluding the PostgreSQL and S3 tests passed 1,036
  tests and skipped 12. Five opted into the live workload run separately.
  This Windows host could not create symlinks for the seven remaining checks
  covering interval recovery, backup, export and lifecycle operations.
- The frozen Ruff check and strict OpenSpec validation passed. Clean uv
  installs of the wheel and sdist outside the repository passed with core
  dependencies and again with PostgreSQL and every handler extra. The package
  still carries the old prerelease version string. These local test builds
  must not replace published artifacts.
- No full payload-scale or cross-platform release run was performed for this
  change. There were no private inputs. Requalify deployment changes before
  extending these claims or publishing a new version.

## Reproduction

Use a checkout with full history, a working Docker engine, and new output
directories. The live harnesses create and clean up isolated services.
Run the following commands from the repository root in PowerShell.

```powershell
uv run --frozen --extra test ruff check .
uv run --frozen --extra test pytest -q -rs
uv run --frozen --all-extras pytest -q -rs --ignore=tests/postgres_provider --ignore=tests/test_s3.py
uv run --frozen --all-extras python tools/postgres_lab.py --with-rustfs
uv run --frozen --all-extras python tools/s3_lab.py
uv run --frozen --all-extras python tools/qualify_representative.py --profile smoke --seconds 900 --output .qualification/format2-smoke
$previous = $env:MELDSTORE_WORKLOAD_LIVE
try {
    $env:MELDSTORE_WORKLOAD_LIVE = '1'
    uv run --frozen --all-extras pytest tests/qualification/test_live_workload.py -q
} finally {
    $env:MELDSTORE_WORKLOAD_LIVE = $previous
}
uv build --out-dir .qualification/format2-dist
uv run --frozen --all-extras python tools/package_smoke.py --dist-dir .qualification/format2-dist
uv run --frozen --all-extras python tools/package_smoke.py --dist-dir .qualification/format2-dist --formats --postgres
openspec validate adopt-integer-blob-primary-keys --strict
```
