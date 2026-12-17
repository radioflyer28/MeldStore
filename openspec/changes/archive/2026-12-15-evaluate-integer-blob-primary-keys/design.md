# Design

## Context

Format 1 documents `ms_blobs.id` as a text primary key and exposes schema
tables with their own text `id`. Metadata references the unique triple
`(id, schema_name, schema_version)`. Object links, retirement, retries and
application foreign keys also use the public identity. The installers verify
the actual layout. A change to the primary key would affect existing SQL even
if `store.put()` kept the same signature.

The interval fixture already uses numeric primary keys for interval rows.
The repeated value of interest is their blob foreign key. See
[the proposal](proposal.md), [SQL contract](../../../../docs/contracts.md)
and [interval results](../../../../docs/interval-query-results.md).

## Goals / Non-Goals

Measure the separate effect of changing live catalog joins and changing
high-volume application references. Preserve public behavior as the correctness
standard. Keep the experiment in qualification tools and tests. Use ordinary
transaction-owned SQL on each adapter. Do not add a runtime layout switch,
change installers or weaken schema checks. No payload files, S3 service,
handler work, released migration, dependency change or provider feature is needed.

## Decisions

### Model one logical workload three ways

| Layout | Blob key and internal joins | Application interval reference |
| --- | --- | --- |
| A | Format 1 text `id` | Text to `ms_blobs(id)` |
| B | Generated `row_id`, unique public `id` | Text to `ms_blobs(id)` |
| C | Same catalog as B | Integer to `ms_blobs(row_id)` |

Use database-generated `INTEGER PRIMARY KEY` on SQLite and
`BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY` on PostgreSQL. SQLite's
ordinary rowid tables already have an integer storage key. Naming it alone
does not remove the public ID index. Retain its full cost. Allow allocation
gaps and test SQLite reuse after deleting the highest row. No external
identity, cursor or retired record may depend on integer permanence.

Keep the immutable public `id` nonempty and unique. Replay identical short
caller IDs and seeded UUIDv4 hex values across layouts, including public ID
validation and binary ordering. Supplying an ID stays optional on `put` and
`import_file`. Explicit finalization still takes a public ID for replay.
Avoid nullable public IDs or separate aliases because both would change how
callers resolve uncertain outcomes.

In B and C, use the integer in live object links and metadata joins.
Retain the schema table's public `id` and enforce correspondence with a
single composite FK covering the integer, public ID, schema name and version
against a matching unique key. Keep the schema table's text primary key and
a unique integer reference. Include all extra indexes in measurements.
Use a collision-free internal column name and test a user field named
`row_id`. Retain public IDs for tombstones and recovery after removal.
Keep prepared tokens, encodings, object keys and XXH3-128 descriptors unchanged.
C also verifies the text application target on a separate compatibility fixture.

### Make paired comparisons reproducible

Use a dedicated runner with the existing fixture generators, resource ownership,
no-payload guard and interval oracle where compatible. Keep old evidence and
checkpoint formats untouched. Each full round crosses three adapters, two ID
populations and three layouts. Run three rounds, giving 54 treatments. Each
treatment has two separate fresh fixtures.

| Fixture | Full | Smoke | Purpose |
| --- | --- | --- | --- |
| Relationship-heavy | 100 blobs, 300,000 links | 4 blobs, 2,000 links | Joins and application index costs |
| Catalog-heavy | 10,000 blobs, no application links | 300 blobs, no links | Catalog costs and multi-batch pages |

Smoke runs one round. A subset is custom. Group A/B/C by adapter, ID population
and round, rotating their order from a recorded seed. Use the same insertion
permutation within each group, independent of public sort order. Keep the
interval primary key, configuration, timestamps, fan-out and batch sizes fixed.
Use one analyzed covering index on start, end, configuration and the selected
blob reference. Record the exact DDL, plans, effective settings and statistics.
This confines conclusions to that index policy. Do not combine adapters or
interpret warm runs as cold-cache measurements.

### Measure the cost of returning the same data

- Time equivalent SQL paths for A/B/C. Cross-check A separately against actual
  format-1 `Store.find()` and point reads with fabricated descriptors. Report
  public API timings separately. Candidate paths model equivalent SQL and
  record assembly without changing production validation.
- Include public-ID resolution, generated-key retrieval and dependent writes
  within measured publication work. Report committed rates separately from
  failed or rolled-back writes. Use equal transaction and batch sizes. Include
  bulk relationship writes and the cost of mapping public IDs to integers.
- Compare point hits/misses, filtered and ordered pages including 256/257 and
  1,000 records, and the four strict-overlap interval queries. Check touching
  boundaries and empty results. Preserve the selection snapshot, public-ID
  tie breaker and cursor, including when grouping by integer then projecting
  public IDs. Verify every result against the independent generator.
- Use five warm-ups and 40 measured reads per case per full round, one and
  three for smoke. Retain raw samples, p50/p95, throughput, SQL calls, total
  allocation and table/index breakdowns. Record unavailable metrics with
  reasons. Separate log space and database space. A missing cost cannot
  support a savings claim.

### Protect the evidence

Require explicit full selection and finite time, space, row, batch and service
limits before launch. Reserve fresh owned paths and PostgreSQL namespaces.
Use versioned sanitized reports with source, lockfile, runtime, service and
fixture fingerprints. Verify case membership, sample counts, results and
cleanup independently. Save validated treatment boundaries and stop cleanly
between treatments. Reuse checkpoint mechanics only with a distinct study
identity and matching inputs. Reject damaged, live or interrupted prefixes.
Restart unverified work in fresh resources and retain the original evidence.
Disclose session boundaries and rerun any split comparison group together.

### Decide from paired results

Report B/A for private keys, C/B for application adoption and C/A for the
total effect, with per-round absolute values, ratios and spread. Compare
B and C on the catalog-only fixture as a noise control. Recheck gains that
change direction across rounds or are comparable to control variation.
Retain A by default when gains are inconclusive or offset by costs. Recommend
a separate B proposal only for reproducible catalog benefits. Consider C
independently if application gains justify an additional stable SQL contract.
Any failed correctness check disqualifies that candidate. A valid negative
result completes the study. No measured outcome authorizes adoption.

## Risks / Trade-offs

- An extra unique index can erase join savings. Count it in both writes and space.
- Generated integers can be reused or reassigned. Resolve retry and deletion
  status by public ID and reject stale associations.
- Experimental SQL can drift from production. Keep baseline parity checks
  and report model limitations alongside results.
- A long run can stop between cases. Preserve validated evidence and never
  infer a successful run from a partial matrix.

## Migration Plan

Exercise conversions only on disposable copies. Inventory explicit and
shorthand application FKs first. A bare `REFERENCES ms_blobs` follows the
primary key. Refuse automatic conversion, then verify an application-owned
rewrite to `REFERENCES ms_blobs(id)` before moving rows. Test both incoming
metadata references and the schema/version guard. Preserve live and retired
public IDs, descriptors, versions and guarded edits.

Restore same-backend metadata snapshots into empty targets, checking integer
preservation and the next generated value. For both SQLite sources, exercise
PostgreSQL 17 transfer with deliberately different key allocation. Rebuild
links through a checked one-to-one public-ID mapping, fail closed on ambiguity
and compare all dependent rows by public ID. Test interrupted copies and
refuse occupied destinations. These probes establish metadata feasibility
only. Rollback discards owned candidates and leaves the source intact.
A future production change would need separate catalog versioning, legacy
reader handling, application coordination and whole-store qualification.
