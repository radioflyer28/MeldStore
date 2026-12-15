# Design

## Context

[The proposal](proposal.md) explains the decision to support integer relationships. Format 1 uses a text registry primary key, text metadata keys and text object links. Both SQLite adapters share installation SQL. PostgreSQL verifies a separate native layout. Backup, restore, provider qualification and the key study currently depend on format 1. The [study](../../../../docs/evidence/blob-keys-2026-12-15.md) measured synthetic metadata, with mixed timing results. Its fixture DDL lacks production format markers and recovery coverage.

## Goals / Non-Goals

- Give applications a documented integer FK target in a new catalog without requiring a second mapping table on every join.
- Keep historical format writers in tests only. Require a fresh format 2 store and keep application-owned SQL migrations independent.
- Keep blobs immutable, public operations string-based and SQL explicit. No automatic application DDL translation, distributed identity service, key-based object paths, new codec or provider API.

## Decisions

### Admit a single catalog format

Use `ms_format.version = 2` for the new layout only. On SQLite, inspect an existing catalog before any persistent journal-policy changes. On PostgreSQL, check before storage binding or installing objects. Keep generic empty SQL catalogs usable for explicit setup. Reject a previous or unknown version, malformed markers, mixed layouts or partial installations with a clear error. Only a namespace free of reserved objects can initialize. Verify installed structures, including extension guards and PostgreSQL identity sequence ownership. Catalog, extension and archive versions are separate. Do not increment unrelated markers.

Test the boundary with a synthetic catalog and backup produced in a temporary directory by the exact released writer. Use a subprocess with a pinned local Git revision and the frozen test environment. Verify data and links under that writer, then check rejection and unchanged sources under the new code. Record the writer, dependency context and expected logical values. Add a released format 2 writer when format 3 planning begins. The old A/B/C study remains reproducible at its documented commit. Keep its text control isolated from production installers.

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

Use local joins to load live metadata and objects, validating correspondence and projections. Preserve bounded descriptor reads, the single page snapshot and public-ID ordering. Keep versioned application metadata migrations available within format 2. Carry both keys through optimistic edits and schema backfills. Retirement must delete the referenced registry row inside the existing transaction so either restrictive FK can veto the entire operation. No storage I/O inside a long write transaction.

### Recover format 2 and verify logical transfers

For same-backend backup and restore preserve exact key pairs, SQLite SQL export and PostgreSQL sequence state. Reject unsafe allocation before readiness. Require an explicit catalog version in new manifests, cross-check it against catalog contents and refuse old artifacts before allocating a destination. The existing PostgreSQL archive envelope already has version 2 and cannot identify the catalog version. Stage and verify trusted native archives in isolation before publishing any destination.

For SQLite to PostgreSQL cutover extend the manifest with explicit per-table declarations for integer references and stable verification columns. Applications own target DDL, explicit text or integer references, indexes, views, triggers and verification. Verify the full inventory and reject omitted or ambiguous mappings. Keep direct text references intact. Review shorthand `REFERENCES ms_blobs` because the implicit target now means the integer.

For each logical import, construct a bounded map from source key to public ID to newly allocated destination key. Keep text links unchanged unless conversion is declared. Resolve each declared column including repeated and nullable links. Reconcile actual destination rows back to source public identities and application verification columns, including multiplicity. FK validity alone misses permutations. Use deterministic transforms, separate dry-run and actual maps, target constraint checks before rollback, and no external side effects in callbacks.

## Risks / Trade-offs

- **Stale local keys** → Keep IDs in messages, caches and recovery. Resolve by public ID in the writing scope and retain restrictive FKs.
- **Additional unique indexes** → Measure the format 2 code against a frozen format 1 reference. Keep historical results separate.
- **Legacy SQL and old clients** → Document the breaking release, require explicit key targets in examples and provide a diagnostic for older data.
- **Disk use and interruption** → Check space for source, artifact and destination. Refuse overlap or occupied resources. Keep incomplete destinations unavailable and inspect uncertain completion before any retry.

## Rollout and recovery

1. Capture released controls before changing installers. Switch the development build to format 2 only and publish the break in release notes. There is no supported format 1 import, upgrade or downgrade.
2. Run integrated tests on disposable stores before release. Create new catalogs, storage roots and coordinators explicitly. Never reinitialize an old location. To inspect an old store, use its matching release on an isolated copy.
3. For supported format 2 transfers freeze the source, repeat preflight, verify payloads outside SQL write scopes and publish readiness last. Clients switch explicitly. Before new writes the original remains a rollback point. After writes, reconcile or recover a current backup. An earlier release cannot open a format 2 catalog.
