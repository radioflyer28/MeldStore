# Changelog

## Unreleased

- Explain how to use MeldStore and its pinned MeldDB dependency together.
- Include linked evidence reports and OpenSpec pages in source builds and
  point package metadata to the documentation index.

- Retain [Docker volume probe diagnostics](docs/representative-workloads.md#docker-volume-sampling)
  in failed workload reports without exposing paths, credentials or raw Docker output.
- Update installation instructions and record the verified GitHub release assets.

## [0.2.0rc1](https://github.com/radioflyer28/MeldStore/releases/tag/v0.2.0rc1) — GitHub prerelease (2026-12-17)

- [Read the candidate notes](docs/user-guide/prerelease-0.2.0rc1.md) before
  creating a new format 2 store. Keep old catalogs with their matching release.
- Batch `Store.find()` record retrieval in groups of up to 256 selected IDs
  while preserving ordering and pagination. See [metadata queries](docs/metadata.md).

- [Full format 2 qualification](docs/evidence/format-2-workload-2026-12-16.md)
  passed on one Windows host with PostgreSQL 17.11 and S3-compatible RustFS.
  Each catalog adapter processed 100 synthetic files and 300,000 application links.

- Update the MeldDB Git pin to `4eebe57bcb0e3c64669c32917fd79eef608976ad`
  for the PostgreSQL JSON loader fix and managed structural checks.
  Qualification now verifies the provider before starting disposable services.
  [Prepare the historical study](docs/catalog-controls.md#frozen-integer-key-study)
  before running the test suite in a fresh environment.

- **Breaking** — create a new format 2 catalog and fresh storage. Format 1
  catalogs and backups are refused without conversion. The prerelease writer
  is retained for [historical tests](docs/catalog-controls.md) only.
- Use `ms_blobs(row_id)` as the local primary key. Choose explicit integer
  references for new local links and `ms_blobs(id)` for portable text links.
  Review shorthand references and joins. Internal objects now use
  `blob_row_id` and schema rows also carry `ms_blob_row_id`. Public IDs,
  UUID defaults, handlers, results, pagination and metadata versions remain stable.
- Same-backend restores retain key pairs. For SQLite to PostgreSQL,
  [declare local references](docs/postgresql-transfer.md) and verify the
  application rows after mapping keys through public IDs.
- See [format 2 qualification](docs/format-2-verification.md) for tested
  deployment scope and [measured trade-offs](docs/evidence/catalog-formats-2026-12-15.md).
- [Compare integer and text blob keys](docs/evidence/blob-keys-2026-12-15.md)
  on SQLite and PostgreSQL 17. That study used the historical format 1 baseline.
- Expand repository agent guidance with project structure, validation and shared
  contract responsibilities; add scoped documentation-maintenance rules.
- Organize documentation into User Guide, API Reference and Contributor Guide,
  with separate historical-plan and verification-evidence indexes. Existing topic
  links remain valid. Start at the [documentation index](docs/README.md).

## 0.1.0rc3 — GitHub prerelease (2026-11-12)

- Add opt-in PostgreSQL metadata through MeldDB's exact revision
  `01e27441d7512f85663c8a86986429d62a69bff9`, including explicit constraint
  validation, native SQL layouts, guarded edits and resumable metadata migrations.
- Bind PostgreSQL/RustFS to one persistent single-host coordinator. Preserve
  publication, integrity, external SQL transactions and uncertain-outcome recovery.
- Add verified offline SQLite cutover with an explicit application SQL manifest,
  plus PostgreSQL-native whole-database archives and fresh verified restore.
- Add mandatory live PostgreSQL 17/RustFS CI qualification and optional dependency
  installation checks. See [qualification evidence](docs/postgresql-verification.md)
  for the tested scope; this does not change MeldDB's experimental backend status
  or imply AWS/multi-host qualification. Published as an approved GitHub prerelease.

- Update locked optional dependencies to certifi 2026.10.18, msgpack 1.2.3 and
  urllib3 2.8.0 to resolve the four reported GitHub dependency alerts.
- Add explicit transaction-scoped `sql_many` for ordered, single-pass application
  metadata inserts through both SQLite adapters, with fail-closed rollback and no
  implicit transaction, chunking, retry, or payload I/O.
- Pin MeldDB's published bulk-SQL contract and coordinate its compatibility
  boundary through `meld-platform-specs`; synthetic workload measurements remain
  application evidence rather than a cUAS feature in MeldStore core.

## 0.1.0rc2 — GitHub prerelease (2026-09-24)

- Adopt MeldDB's public SQLite runtime and maintenance contracts at the MeldDB
  adapter seam while retaining an independent direct-sqlite3 implementation.
- Enforce declared read transactions in SQLite rather than by first-keyword
  classification, including read-only top-level CTE support.
- Add structured transaction outcome evidence, rollback-specific errors,
  fail-closed catalog quarantine, and exhaustive close/lease cleanup.
- Adopt MeldDB's application-owned SQL contract at an exact revision and qualify
  external-table inspection, mixed application/blob rollback, conversion-free
  direct-SQLite reopen, and complete external-table physical snapshots.
- Keep MeldStore's catalog-plus-payload backup and portable SQL export independent
  from MeldDB's managed logical export.
- Preserve the ordinary SQL catalog, IDs, metadata versions, payload hashes and
  backup formats. Support remains SQLite/single-host; RustFS qualification does
  not imply AWS or PostgreSQL qualification.

## 0.1.0rc1 — GitHub prerelease (2026-09-17)

Initial MeldStore MVP, approved for GitHub prerelease distribution. The tested
MeldDB Git pin is retained; Git is required for installation. No PyPI release
is included; see the [release checklist](docs/release.md).

### Included

- Persistent `export_file(id, destination)` with size/XXH3-128 verification,
  create-only publication and no source deletion; move semantics are deferred.
- Immutable file/byte storage with user-defined relational metadata, stable
  public IDs, explicit shared SQL transactions, and optimistic metadata edits.
- Local and S3-compatible payloads through obstore, verified with XXH3-128 before
  successful materialization/deserialization. Existing files retain exact bytes.
- SQLite metadata through MeldDB or direct sqlite3, with WAL policy, read
  transactions, declared indexes, and explicit maintenance.
- Optional pandas, Polars and PyArrow Parquet handlers; NumPy NPZ and native
  Blosc2 array handlers; explicit custom handler registration.
- Versioned metadata declarations and explicit resumable migrations; publication
  recovery, restrictive retirement, reconciliation and exclusive cleanup.
- Verified offline catalog/payload backup, fresh restore and relocation.
- Independent generic examples plus separate application-owned SQL integration
  fixtures. No built-in sensor, aircraft, track, or other domain model.
- Apache-2.0 licenses for MeldStore and its pinned MeldDB dependency,
  source-distribution examples, and packaging
  checks that reject private test data and local handoffs.

### Qualification and limits

Windows/Linux Python 3.12–3.14 and pinned Docker-local RustFS are qualified as
recorded in the [S08 evidence](docs/s08-verification.md). Representative local
and RustFS tests each passed 100 files totaling 16.37 GB, including backup,
restore, and unchanged-original verification.

This is a synchronous, single-host catalog/coordinator system, including when
payloads are remote. PostgreSQL and cross-host coordination are a future
milestone. AWS, Garage and macOS are not qualified. Whole-object verification
and offline maintenance require substantial temporary space. Interval indexing
and bulk ingestion have measured application-level follow-ups.

XXH3-128 detects accidental corruption; it is not an authenticity signature.
No caching policies, automatic deduplication, pickle fallback, payload editing,
distributed leases or automatic correlation are included. Release-candidate
status does not establish an unrestricted production-support guarantee.
