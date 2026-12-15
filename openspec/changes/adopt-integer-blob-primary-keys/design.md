# Design

## Context

[The proposal](proposal.md) explains the decision to support integer relationships. Format 1 uses a text registry primary key, text metadata keys and text object links. Both SQLite adapters share installation SQL. PostgreSQL verifies a separate native layout. Backup, restore, provider qualification and the key study currently depend on format 1. The [study](../../../docs/evidence/blob-keys-2026-12-15.md) measured synthetic metadata, with mixed timing results. Its fixture DDL lacks production format markers and recovery coverage.

## Goals / Non-Goals

- Give applications a documented integer FK target in a new catalog without requiring a second mapping table on every join.
- Keep format 1 operational for existing stores, backups and applications. Allow applications to adopt integer links independently.
- Keep blobs immutable, public operations string-based and SQL explicit. No automatic application DDL translation, distributed identity service, key-based object paths, new codec or provider API.

## Decisions

### Dispatch by persisted layout

Use `ms_format.version` to select immutable, backend-specific layout definitions and SQL fragments for each operation. Validate the marker and expected structures in the operation's transaction. Only an empty namespace can initialize the default. Existing unversioned or mixed objects fail closed. Keep extension markers distinct from the catalog version and check each installed extension against its layout. Preserve legacy readable combinations. Scope any cached verification to existing operation boundaries.

Bind both SQLite adapters to the same DDL. Include PostgreSQL identity generation, sequence ownership and associated indexes in structural checks and owned namespace inventories. Keep provider usage on the current public pinned SQL, bulk and constraint validation interfaces. Escalate any missing guarantee through the shared workset before changing that dependency.

### Separate local and portable identity

| Role | Format 2 |
| --- | --- |
| Registry primary key | SQLite `row_id INTEGER PRIMARY KEY`, PostgreSQL `row_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY` |
| Public identity | `id TEXT NOT NULL UNIQUE` with existing validation and comparison semantics |
| Application links | Explicit `REFERENCES ms_blobs(row_id) ON DELETE RESTRICT` with SQLite INTEGER or PostgreSQL BIGINT, or explicit text `REFERENCES ms_blobs(id)` |
| Metadata | Retain text `id` primary key, add unique non-null `ms_blob_row_id` in the reserved namespace |
| Live object | Integer FK to the registry with one object per live blob and the current token uniqueness rule |

Use native allocation as measured. SQLite can reuse a deleted high key and PostgreSQL can leave gaps. SQLite AUTOINCREMENT would impose a stronger historical guarantee on just one backend and would not keep keys portable. Never persist an unverified bare integer outside its catalog or carry a resolved value across transaction retries. Keep tombstones, pending cleanup, preparation tokens, object coordinates and recovery keyed by existing durable identities.

Keep the registry's unique public schema triple for existing explicit composite references. Add a unique tuple of local key, ID, schema and schema version with a matching metadata FK, so independently valid keys cannot be swapped. Preserve update guards and columns named `row_id` in application schemas. Verify extra index costs against the measured layouts. Leave application indexing decisions to the application.

### Resolve keys in the publication transaction

Keep the current prepare, finalize, application SQL and publish sequence. After finalize, select the key by bound public ID in the caller's transaction. Require exactly one result. Use the same pattern for a batch of distinct IDs with bounded parameters, then bind references via ordinary SQL or `sql_many`. Avoid connection-local last-insert state, a separate transaction or a changed record return type. A caught constraint failure poisons the scope. Inspect unknown outcomes after reopen by public ID.

Use local joins to load live metadata and objects, validating correspondence and projections. Preserve bounded descriptor reads, the single page snapshot and public-ID ordering. Keep schema migrations separate from format conversion. Carry both keys through optimistic edits and schema backfills. Retirement must delete the referenced registry row inside the existing transaction so either restrictive FK can veto the entire operation. No storage I/O inside a long write transaction.

### Make conversion explicit and reversible before cutover

Offer `preflight_catalog_upgrade` and `upgrade_catalog` as offline operations for same-engine format 1 to 2 copies. Use existing maintenance, artifact verification, destination binding and readiness mechanisms. Accept a fresh destination, reviewed application manifest and explicit resource bounds. Use a verified whole-store artifact as the recovery point. In-place table replacement risks engine-specific retargeting, unreviewed application triggers and partial changes.

Keep ordinary backup and same-engine restore format-preserving. Preserve exact key pairs, SQLite SQL export and PostgreSQL sequence state. Reject unsafe allocation before readiness. Existing SQLite-to-PostgreSQL transfers preserve the source format by default. Convert first as a separate operation if needed.

Extend the manifest model with optional per-table declarations mapping source and target reference columns and their key kinds. Existing text manifests continue to work for unchanged format 1. Require reviewed source definitions, explicit destination DDL, complete inventories, stable verification columns for each row or junction and application verification. PostgreSQL catalogs can lose evidence of originally omitted targets. Require application confirmation from source migrations when intent cannot be reconstructed. Reject unknown dependencies and require explicit review of views, triggers, positional inserts and wildcard projections.

For each logical import, construct a bounded map from source key to public ID to newly allocated destination key. Keep text links unchanged unless conversion is declared. Resolve each declared column including repeated and nullable links. Reconcile actual destination rows back to source public identities and application verification columns, including multiplicity. FK validity alone misses permutations. Use deterministic transforms, separate dry-run and actual maps, target constraint checks before rollback, and no external side effects in callbacks.

## Risks / Trade-offs

- **Stale local keys** → Keep IDs in messages, caches and recovery. Resolve by public ID in the writing scope and retain restrictive FKs.
- **Additional unique indexes and dual layouts** → Exercise both formats against a fixed format 1 control. Record point reads, pages, link writes and database allocation. Preserve historical evidence separately.
- **Legacy SQL and old clients** → Require explicit targets, publish a compatibility matrix and stop old writers before switching. Keep the new default gated on integrated recovery tests.
- **Disk use and interruption** → Check space for source, artifact and destination. Refuse overlap or occupied resources. Keep incomplete destinations unavailable and inspect uncertain completion before any retry.

## Migration Plan

1. Ship format-aware readers, verification and explicit writers before enabling the new default. Preserve the format 1 fixture installer for historical tests.
2. Quiesce clients, take exclusive maintenance access, clear pending lifecycle or migration work and verify the recovery artifact. Preflight the reviewed inventory, target DDL and mappings in disposable rollback-only scopes.
3. Repeat checks on the frozen input. Copy and verify payloads outside write scopes. Load the isolated catalog, verify schema and dependent rows, descriptors, hashes, constraints and allocator state, then publish readiness last. Leave the source intact.
4. Require application acceptance before switching clients. Before destination writes, rollback means reopening the unchanged source with the original clients. After destination writes, quiesce and reconcile or recover from a verified current backup. A stale source cannot recover newer writes automatically.
