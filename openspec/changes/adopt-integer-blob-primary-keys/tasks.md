# Tasks

## 1. Freeze historical controls

- [x] 1.1 Generate synthetic format 1 catalogs and whole-store backups with the pinned release writer before changing installers. Verify legacy file rows, encoded records and application links on SQLite and PostgreSQL 17 with RustFS under the historical writer. Document provenance and how to add future versions.
- [x] 1.2 Isolate the historical key-study baseline from changing installers. Verify the original report offline and run the A/B/C smoke profile with the historical implementation. Document its reproducible revision.

## 2. Introduce format 2 as the only supported layout

- [ ] 2.1 Add shared SQLite registry and metadata DDL, integer object associations and guards. Test both adapters for explicit integer, text and composite references, immutable identities, wrong pairings, user-defined `row_id` and schema-table references.
- [ ] 2.2 Add PostgreSQL 17 identity, indexes, constraints and structural inventory. Test the exact MeldDB pin against an isolated database for sequence ownership, drift, rollback gaps, missing guards and application namespace separation.
- [ ] 2.3 Require format 2 for existing catalogs on both SQLite adapters and PostgreSQL. Test format 1 controls, unknown, mixed and partial layouts, unchanged sources before journal changes or binding, empty setup, schema registration, reopening and direct SQLite import independence.
- [ ] 2.4 Document format 2 SQL layouts, backend types and generated-key limits. Run the example DDL and bound public-ID lookup on each adapter, including repeated integer links and existing text links.

## 3. Preserve publication and query behavior

- [ ] 3.1 Adapt finalize, publish and retries to the selected layout. Verify supplied IDs and generated UUIDv4 hex, mixed application links, caught late bulk failure, duplicate conflicts and unknown-commit inspection after reopen on all adapters.
- [ ] 3.2 Use verified integer associations for format 2 stat, find and retrieval. Test reversed allocation order, ties, cursors, user fields, batch and byte limits, snapshot isolation, invalid associations, file records and zero payload I/O during metadata queries.
- [ ] 3.3 Carry both keys through guarded edits and schema migration. Test dry runs, stale writes, interrupted backfill, resumption and constraint validation without changing dependent links.
- [ ] 3.4 Update retirement guards, reconciliation and cleanup. Test restrictive links of each type, tombstones, interrupted deletion and a reused SQLite key. Document transaction-scoped resolution and recovery by public ID in the lifecycle guide.

## 4. Recover format 2 and reject older backups

- [ ] 4.1 Extend SQLite backup validation, physical restore and portable SQL export. Test format 1 backup refusal without destination changes and round-trip format 2 through both adapters, checking exact key pairs, application triggers, indexes, descriptors, hashes, retirement history and next allocation.
- [ ] 4.2 Extend PostgreSQL native archive inventory and operator restore checks. Reject format 1 artifacts even with archive envelope version 2 before any destination writes and restore format 2 into isolated fresh destinations, verify application relationships and next allocation, and reject unsafe sequences or damaged payloads before readiness.
- [ ] 4.3 Update backup and recovery instructions with the supported format and version checks. Exercise the documented restore and inspection steps, including interrupted copies, incomplete artifacts and refusal of occupied targets.

## 5. Transfer format 2 between SQLite and PostgreSQL

- [ ] 5.1 Extend application manifests with reviewed dependencies, row verification columns and reference mappings. Test explicit text links, omitted targets, incomplete inventories, schema-table keys, views and ambiguous shorthand. Document explicit rewrites.
- [ ] 5.2 Build bounded public-ID remapping and independent destination reconciliation. Test repeated, composite and nullable links, shuffled allocation, duplicate or missing identities, a valid-but-swapped FK permutation and resource limits.
- [ ] 5.3 Exercise both SQLite sources with real verified payloads, independently allocated preflight and import maps, rollback-only forced constraint checks and a valid-but-swapped mapping. Test format 1 refusal before destination writes. Update and run the cutover example.

## 6. Qualify the breaking release

- [ ] 6.1 Run a bounded comparison of production format 2 against frozen format 1 for short and UUID IDs on all adapters. Record space, indexes, reads, write rates, variability and regressions separately from the archived study. Verify identical public outcomes.
- [ ] 6.2 Qualify format 2 end to end on disposable local SQLite and the pinned PostgreSQL 17 and RustFS deployment. Record exact revisions, topology, shared transaction failure, cutover, full recovery, interrupted publication, cleanup and any unqualified cases. Require passing integrated gates before release.
- [ ] 6.3 Update README, examples and release notes with the fresh-catalog requirement, SQL target changes and refusal of older catalogs and backups. Exercise the published examples against format 2 only.
- [ ] 6.4 Run `uv run --frozen --extra test pytest`, `uv run --frozen --extra test ruff check .`, `uv build` and clean wheel/sdist installation smoke checks. Report skips, verify the pin and lockfile, and run `openspec validate adopt-integer-blob-primary-keys --strict`.
