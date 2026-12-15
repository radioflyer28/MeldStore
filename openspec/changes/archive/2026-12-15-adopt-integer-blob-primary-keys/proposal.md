# Adopt integer blob primary keys

## Why

Applications with many links per blob repeat public IDs in every relationship and index. In the [key study](../../../../docs/evidence/blob-keys-2026-12-15.md), integer links reduced total space for 300,000 UUID-based links by 27.8% on SQLite and 12.6% on PostgreSQL, while changing only internal joins saved little in this workload and timings varied.

## What Changes

- **BREAKING** for SQL that assumes the registry primary key is text. New catalogs use only format 2 with database-generated `ms_blobs(row_id)` and immutable, unique, non-null `ms_blobs(id)`. Recommend explicit integer foreign keys for new local relationships. Existing explicit text targets remain supported.
- Keep caller-supplied strings and generated UUIDv4 hex IDs, public results, ordering, cursors, retries and retirement history. Use integer joins for live objects and metadata. Preserve metadata table text keys and user fields.
- **BREAKING** for format 1 stores and backups. Reject them without modifying or converting them. Keep synthetic release fixtures in tests only, with no dual-format runtime, migration utility or format 1 restore path.
- Preserve local keys in same-format restores. Rebuild links by public ID when a logical copy assigns new keys. Require integrated tests before extending deployment claims.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `relational-metadata` covers format admission, stable SQL targets, local key resolution, guarded joins and safe refusal.
- `blob-lifecycle` covers publication, retirement and recovery with either reference type.
- `backup-and-transfer` covers format-aware backup, restore, logical transfer and verification.
- `postgresql-metadata` covers generated identity, dependency inventory and explicit remapping on cutover.

## Impact

MeldStore owns installation, verification, runtime SQL, migrations, backups, transfer manifests, fixtures and guidance. The study recommended retaining format 1 on performance grounds alone. The reason to adopt format 2 is to give applications a supported integer reference without a second registry. Short IDs and some write workloads may see no benefit. Adoption requires a fresh catalog and review of application SQL. The decision assumes no known deployed format 1 stores. A prerelease artifact can still exist, so publish the break and direct its owners to the matching old release.

Use the current MeldDB pin and public transaction APIs. No provider or shared contract change is proposed. Keep payload formats, storage coordination and deployment scope unchanged.
