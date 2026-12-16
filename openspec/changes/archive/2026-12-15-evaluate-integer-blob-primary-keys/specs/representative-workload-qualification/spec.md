# Spec Delta

## ADDED Requirements

### Requirement: Blob key comparisons isolate the source of a gain
The study SHALL compare a text baseline (A), generated integer catalog keys with text application references (B), and the same integer catalog with opt-in integer application references (C). Every layout SHALL retain an immutable unique public text ID. The study MUST use disposable metadata fixtures without changing production catalogs, public APIs or payload storage.

#### Scenario: A full comparison is requested
- **WHEN** the runner evaluates the full profile
- **THEN** it compares all three layouts for short caller IDs and UUIDv4 hex IDs on direct SQLite, MeldDB SQLite and MeldDB PostgreSQL 17
- **AND** paired cases use identical logical inputs, including 100 blobs and 300,000 application references, with matching index policies and statistics preparation

#### Scenario: A reduced run completes
- **WHEN** a smoke or custom run succeeds
- **THEN** the report identifies its actual scope and cannot confer full key comparison or payload qualification

#### Scenario: A case attempts storage access
- **WHEN** an experimental read or write attempts payload I/O
- **THEN** the case fails and cannot contribute a successful result

### Requirement: Key layouts preserve observable identity and explicit transactions
The runner SHALL check results against an independent public-ID oracle. It MUST verify point reads, ordered pages and cursors, grouped interval counts, metadata versions, immutable identity, restricted deletion and rollback of related rows. It SHALL distinguish measurements of experimental SQL from production API timings.

#### Scenario: Physical allocation order differs from public order
- **WHEN** a page contains ties or spans multiple record batches and generated keys sort differently from public IDs
- **THEN** the public results, order and continuation match the oracle without leaking integer keys, duplicates or omissions

#### Scenario: A relationship fails in a shared transaction
- **WHEN** a caller inserts blob metadata and application links in one explicit transaction and a later reference is invalid
- **THEN** the transaction cannot commit partial changes and reopening confirms the original logical state

#### Scenario: A reference or public identity is protected
- **WHEN** a case tries to delete a referenced blob, change its identity, bind metadata to the wrong blob or reuse a retired public ID
- **THEN** the operation fails without corrupting existing references

### Requirement: Key portability evidence accounts for dependent SQL
The study SHALL test metadata migration, restore and SQLite-to-PostgreSQL transfer on isolated fixtures. It MUST verify public IDs, versions, descriptors, constraints and application references after each operation. It SHALL identify implicit primary-key references separately from explicit public-ID references and disclose any required application changes.

#### Scenario: The primary key changes
- **WHEN** a source application uses both an explicit reference to the text ID and a reference with the target column omitted
- **THEN** the probe verifies the explicit text target and reports the shorthand dependency before conversion
- **AND** it refuses silent retargeting and verifies the explicit rewrite on a separate fixture

#### Scenario: A target assigns different integers
- **WHEN** candidate metadata is copied into a fresh catalog with a different allocation order
- **THEN** every dependent row resolves to the same public ID and new inserts cannot collide with restored rows
- **AND** preserving or remapping application integers is identified explicitly, with missing or inconsistent mappings rejected

### Requirement: Key study conclusions require reproducible evidence
The runner SHALL record paired latency distributions, committed write rates, rollback costs, plans, database and index allocation, and provenance for every required case. It SHALL separate catalog gains from application changes and report regressions, variability and unavailable metrics. Completion MUST require the declared matrix, integrity checks and verified cleanup within finite budgets.

#### Scenario: A candidate improves one workload
- **WHEN** integer application links improve broad joins but public lookups or writes regress
- **THEN** the report compares B against A and C against both B and A by adapter and ID population, retaining conflicting results and migration costs

#### Scenario: A destination is occupied
- **WHEN** a run would overwrite evidence, reuse an existing database or overlap protected resources
- **THEN** it refuses before mutation and leaves existing resources intact

#### Scenario: Execution is interrupted
- **WHEN** execution stops mid-case, a budget expires, evidence fails integrity checks or cleanup cannot be verified
- **THEN** the run remains incomplete or failed and partial samples cannot support a completed comparison
- **AND** a retry uses fresh owned resources and preserves prior evidence
