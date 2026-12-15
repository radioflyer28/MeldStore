# Tasks

## 1. Define reproducible metadata fixtures

- [x] 1.1 Add a study-specific runner and profile generator under tools. Test exact smoke and full counts, the 54-treatment schedule, balanced order, deterministic IDs and permutations, and custom labeling for any subset. Document the matrix and finite budgets.
- [x] 1.2 Build the independent logical oracle and disposable format-1 control. Verify short and UUIDv4 hex populations, public-ID validation, fabricated descriptors, and zero payload access on both SQLite adapters and PostgreSQL 17.
- [x] 1.3 Implement experimental B and C fixture DDL outside the package. Verify generated keys, explicit text and opt-in integer FKs, metadata correspondence, restrictive deletes and a user field named `row_id`. Document index differences and confirm production installers still reject candidate layouts.

## 2. Check identity and transaction behavior

- [x] 2.1 Compare A with actual `Store.stat()` and `Store.find()` results. Test all layouts against the oracle for hits, misses, tied sort fields, cursor continuation, batch boundaries, complete records and no leaked physical keys. Document SQL model versus API scope.
- [x] 2.2 Exercise committed metadata publication and bulk links in explicit transactions. Inject a late invalid FK and a caught failure, reopen and verify no partial writes. Test public-ID replay, conflicting duplicates, stale edits, retirement, ID reuse and sequence gaps.
- [x] 2.3 Check all interval groups and ordering by public ID across A/B/C. Test narrow, broad, empty and touching-boundary selections plus intentionally corrupted associations. Document the fixed covering index and preparation policy.

## 3. Verify compatibility on disposable copies

- [x] 3.1 Inventory explicit, shorthand and schema-table application references. Test refusal before implicit retargeting, then verify an explicit application rewrite and format-1 conversion to B/C with unchanged source data and working schema/version guards.
- [x] 3.2 Exercise metadata-only snapshot and restore per backend. Verify public and integer identities, retired entries, versions, descriptors, incoming links, guards and safe next allocation. Document unsupported cases and limits.
- [x] 3.3 Exercise transfer from each SQLite adapter to PostgreSQL 17 with shuffled integer allocation. Reconcile every dependent row by public ID. Reject missing, duplicate or mismatched mappings, interrupted copies and occupied destinations. Record which application changes were required.

## 4. Measure and preserve evidence

- [x] 4.1 Time matched reads, publication and bulk inserts including key resolution. Record committed rates, rollback costs, plans, SQL calls, allocated database and index bytes, and effective settings. Test warm-up exclusion, unavailable metrics and comparability checks.
- [x] 4.2 Implement owned resources, bounded execution, sanitized evidence and validated clean-stop checkpoints. Test no-overwrite, interrupted workers, mismatched provenance, damaged samples, failed cleanup and safe restart. Demonstrate a stopped and resumed smoke run and document recovery limits.
- [x] 4.3 Generate paired B/A, C/B and C/A summaries with absolute values, spread, regressions and a catalog-only noise control. Use fabricated evidence to verify rejection of incomplete matrices and honest reporting of mixed or negative results.

## 5. Qualify the study and record the decision

- [x] 5.1 Run `uv run --frozen --extra test pytest` and `uv run --frozen --extra test ruff check .`. Run the documented smoke command with the PostgreSQL test group on all three adapters and report skips separately. Verify the package and lockfile remain unchanged.
- [x] 5.2 Execute the bounded full profile on disposable resources. Independently verify all 54 treatments, both fixture sizes, compatibility probes, sample counts, provenance, session boundaries and cleanup. Record incomplete evidence if any gate fails.
- [x] 5.3 Publish sanitized study evidence in the repository documentation with reproduction commands, limits and a recommendation by workload. Validate with `openspec validate evaluate-integer-blob-primary-keys --strict` and confirm the study changes no runtime contract, dependency pin or shared spec.
