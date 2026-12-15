# Tasks

## 1. Preserve the released catalog

- [ ] 1.1 Capture reproducible synthetic format 1 controls before changing installers. Verify existing SQLite and PostgreSQL 17 catalogs, legacy file rows, encoded records, application objects and old backups against public expected values. Record fixture provenance.
- [ ] 1.2 Dispatch installation and verification by persisted format. Test unknown, mixed and partial layouts, reopening and schema registration across both SQLite adapters and PostgreSQL. Confirm no implicit conversion or optional imports on direct SQLite.
- [ ] 1.3 Document format selection and supported SQL targets in the contracts guide. Pin the key-study baseline to format 1 and run its smoke profile to prove the original A/B/C meanings survive.

## 2. Introduce format 2 under explicit test selection

- [ ] 2.1 Add shared SQLite registry and metadata DDL, integer object associations and guards. Test both adapters for explicit integer, text and composite references, immutable identities, wrong pairings, user-defined `row_id` and schema-table references.
- [ ] 2.2 Add PostgreSQL 17 identity, indexes, constraints and structural inventory. Test the exact MeldDB pin against an isolated database for sequence ownership, drift, rollback gaps, missing guards and application namespace separation.
- [ ] 2.3 Document both SQL layouts, backend types and generated-key limits. Run the example DDL and bound public-ID lookup on each adapter, including repeated integer links and existing text links.

## 3. Preserve publication and query behavior

- [ ] 3.1 Adapt finalize, publish and retries to the selected layout. Verify supplied IDs and generated UUIDv4 hex, mixed application links, caught late bulk failure, duplicate conflicts and unknown-commit inspection after reopen on all adapters.
- [ ] 3.2 Use verified integer associations for format 2 stat, find and retrieval. Test reversed allocation order, ties, cursors, user fields, batch and byte limits, snapshot isolation, invalid associations, legacy records and zero payload I/O during metadata queries.
- [ ] 3.3 Carry both keys through guarded edits and schema migration. Test dry runs, stale writes, interrupted backfill, resumption and constraint validation without changing dependent links.
- [ ] 3.4 Update retirement guards, reconciliation and cleanup. Test restrictive links of each type, tombstones, interrupted deletion and a reused SQLite key. Document transaction-scoped resolution and recovery by public ID in the lifecycle guide.

## 4. Recover both formats

- [ ] 4.1 Extend SQLite backup validation, physical restore and portable SQL export. Round-trip both formats through both adapters, checking exact key pairs, application triggers, indexes, descriptors, hashes, retirement history and next allocation.
- [ ] 4.2 Extend PostgreSQL native archive inventory and operator restore checks. Restore both formats into isolated fresh destinations, verify application relationships and next allocation, and reject unsafe sequences or damaged payloads before readiness.
- [ ] 4.3 Update backup and recovery instructions with the format matrix. Exercise the documented restore and inspection steps, including interrupted copies, incomplete artifacts and refusal of occupied targets.

## 5. Implement explicit conversion and logical transfer

- [ ] 5.1 Extend application manifests with reviewed dependencies, row verification columns and reference mappings. Test unchanged legacy manifests, omitted targets, incomplete inventories, schema-table keys, views and ambiguous shorthand. Document explicit rewrites.
- [ ] 5.2 Build bounded public-ID remapping and independent destination reconciliation. Test repeated, composite and nullable links, shuffled allocation, duplicate or missing identities, a valid-but-swapped FK permutation and resource limits.
- [ ] 5.3 Implement and document same-engine upgrade preflight with exclusive access, quiescence, recovery artifact checks and rollback-only target validation. Test both SQLite adapters and PostgreSQL 17 for deferred failures, unsupported dependencies and no persistent preflight effects.
- [ ] 5.4 Implement fresh-destination SQLite format conversion. Verify mixed text and integer links, copied payload integrity, interruption at publication, occupied destinations, unchanged source and manual cutover using the published example.
- [ ] 5.5 Implement same-engine PostgreSQL conversion with fresh coordinator and storage. Verify dry-run and actual maps are independent, native constraints hold and failures leave the source recoverable. Document destination inspection and rollback limits.
- [ ] 5.6 Integrate format-preserving SQLite-to-PostgreSQL transfer. Exercise both SQLite sources and formats with real verified payloads, target remapping and forced constraint checks. Update and run the cutover example, including mapping failure before payload transfer.

## 6. Qualify and enable the default

- [ ] 6.1 Run a bounded comparison of production format 2 against frozen format 1 for short and UUID IDs on all adapters. Record space, indexes, reads, write rates, variability and regressions separately from the archived study. Verify identical public outcomes.
- [ ] 6.2 Qualify format 2 end to end on disposable local SQLite and the pinned PostgreSQL 17 and RustFS deployment. Record exact revisions, topology, shared transaction failure, cutover, full recovery, interrupted publication, cleanup and any unqualified cases. Require passing integrated gates before switching defaults.
- [ ] 6.3 Enable format 2 for fresh catalogs. Verify format 1 reopening, recovery and transfer still preserve format. Update README, examples and release notes with the SQL compatibility warning and migration choices. Run examples under new defaults.
- [ ] 6.4 Run `uv run --frozen --extra test pytest`, `uv run --frozen --extra test ruff check .`, `uv build` and clean wheel/sdist installation smoke checks. Report skips, verify the pin and lockfile, and run `openspec validate adopt-integer-blob-primary-keys --strict`.
