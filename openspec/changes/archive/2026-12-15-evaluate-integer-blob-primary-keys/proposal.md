# Proposal

## Why

MeldStore repeats its public text ID in catalog joins and indexes, but the measured
workload has just 100 blobs and 300,000 application references. We need to know
whether database-generated integer keys help inside the catalog alone, how much
additional benefit comes from changing those application references, and what
each choice costs in compatibility.

## What Changes

- Add a bounded, metadata-only comparison of the current text layout (A),
  private integer keys with text application references (B), and integer keys
  with opt-in integer application references (C).
- Compare short caller IDs and UUIDv4 hex IDs on direct SQLite, MeldDB SQLite
  and MeldDB PostgreSQL 17. Keep a unique immutable public text `id` throughout.
- Measure storage, write throughput, public-ID lookup, paginated record loading
  and interval joins. Verify equivalent results and SQL transaction behavior.
- Exercise migration, restore and cross-backend mapping on disposable fixtures.
  Document shorthand foreign keys, retired IDs and safe allocation after import.
- Publish reproducible evidence and a recommendation that can retain format 1.
  Adoption of either candidate requires a separate decision and migration plan.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `representative-workload-qualification` gains controlled blob-key comparisons,
  compatibility probes and criteria for reporting a complete study.

## Impact

Work is confined to MeldStore qualification tools, tests and documentation.
Existing catalogs, SQL targets, Python APIs, payloads, handlers and release
behavior remain unchanged. The study uses existing public SQL interfaces and
requires no MeldDB revision, dependency or shared contract change.
