# postgresql-metadata Specification

## Purpose

Define the PostgreSQL metadata deployment for MeldStore and the verified offline transition from an embedded SQLite catalog.

## Requirements

### Requirement: PostgreSQL catalog selection is explicit
MeldStore SHALL offer an opt-in PostgreSQL catalog through MeldDB with explicit connection and coordination configuration. It SHALL preserve both SQLite catalog adapters and keep connection secrets out of persistent metadata, artifacts, and operation diagnostics.

#### Scenario: PostgreSQL configuration is unusable
- **WHEN** the optional dependency is missing, the server is unavailable, or catalog identity validation fails
- **THEN** opening fails without choosing another backend or performing payload I/O

### Requirement: PostgreSQL catalog SQL remains application-owned
MeldStore SHALL expose ordinary SQL metadata in PostgreSQL format 2 with a generated 64-bit identity primary key `ms_blobs(row_id)`, stable `ms_blobs(id)` references and the same local and public identity guarantees as SQLite. Applications SHALL own their schema and migrations. The catalog SHALL preserve public schema, query and guarded-edit behavior, including bounded pagination, normalized UTC timestamps and monotonic metadata versions.

#### Scenario: Metadata-only query or edit uses PostgreSQL
- **WHEN** a caller filters, pages, or conditionally updates metadata
- **THEN** results and conflicts follow the documented catalog contract without reading or rewriting payloads

#### Scenario: Versioned metadata backfill is interrupted
- **WHEN** an application-provided transformation is interrupted after a committed batch
- **THEN** the catalog resumes at durable progress and preserves public IDs, application references, and completed changes

#### Scenario: A PostgreSQL identity allocation rolls back
- **WHEN** a write allocates an identity but fails before commit and a later publication succeeds
- **THEN** a sequence gap is permitted and the successful public ID maps to exactly one immutable local key with valid object, metadata and application references

#### Scenario: A catalog is reopened
- **WHEN** a PostgreSQL catalog is opened
- **THEN** only a verified format 2 catalog permits normal use and a format 1 catalog is rejected before binding storage or changing SQL objects
- **AND** a format 2 catalog with a missing or wrongly owned identity sequence fails validation

### Requirement: PostgreSQL transactions preserve publication atomicity
MeldStore SHALL compose catalog and application SQL in one explicit transaction through MeldDB's public interface. It SHALL enforce read-only scopes, reject caller control of transaction and connection state, and preserve the shared `sql_many` result and rollback contract.

#### Scenario: Bulk application write violates a foreign key
- **WHEN** application inserts share a transaction with blob publication metadata and one bulk row fails
- **THEN** all SQL changes roll back, no blob becomes ready, and no partial bulk success is reported

#### Scenario: Read scope attempts a write
- **WHEN** a caller attempts persistent mutation or bulk execution in a read-only transaction
- **THEN** the operation fails and the transaction cannot commit

### Requirement: PostgreSQL uncertain publication requires inspection
MeldStore SHALL quarantine a catalog handle after an unresolved transaction outcome and require explicit reopen and inspection by stable blob ID before retry or cleanup. It SHALL retain the established prepare, finalize, and publish boundary, with verified payload I/O outside SQL write scopes.

#### Scenario: Publication commit response is lost
- **WHEN** the coordinator loses the commit response after staging a verified object
- **THEN** it can reopen and distinguish durable publication from incomplete work without overwriting the object, reporting false success, or collecting a potentially referenced object

### Requirement: SQLite cutover uses a fresh verified destination
MeldStore SHALL provide offline cutover from a quiesced SQLite store to an explicitly selected fresh PostgreSQL catalog and fresh S3 prefix. It SHALL verify payloads and preserve logical blob IDs, object keys, descriptors, metadata and lifecycle history. Applications SHALL provide destination SQL definitions and a verified transfer for their data and constraints.

#### Scenario: Application relationships survive cutover
- **WHEN** a quiesced store with application-owned foreign keys and junction rows is transferred
- **THEN** the destination returns the same IDs, metadata, relationships, and verified payload bytes before the operator explicitly switches clients

#### Scenario: Transfer fails or the target is already occupied
- **WHEN** migration is interrupted, payload integrity fails, an application mapping is missing, or the target is occupied
- **THEN** MeldStore leaves the source available for recovery, neither overwrites an occupied target nor marks an incomplete destination ready, and reports how to inspect an uncertain outcome

#### Scenario: A manifest declares local keys
- **WHEN** a format 2 SQLite source has repeated or nullable integer references and destination identities are generated in different order
- **THEN** the declared application mapping resolves each non-null reference via the original public ID, preserves nulls and separately verifies text links
- **AND** preflight and actual import each build and validate their own destination mapping

#### Scenario: A dry run detects an omitted or incorrect mapping
- **WHEN** a manifest omits an affected foreign key, a dependent row resolves to another public ID or deferred constraint validation fails
- **THEN** preflight rejects the mapping before payload transfer and rolls back all destination DDL and data

#### Scenario: An old SQLite catalog is supplied
- **WHEN** a caller requests cutover or preflight with a format 1 SQLite source
- **THEN** the operation refuses the source before destination writes or payload transfer and leaves it unchanged

### Requirement: PostgreSQL deployment claims require integrated evidence
MeldStore SHALL name the PostgreSQL version, exact MeldDB revision, S3-compatible service, and coordinator model actually qualified. It SHALL require an integrated transaction, cutover, backup, and interrupted-publication recovery run before claiming support for that deployment.

#### Scenario: Upstream PostgreSQL proof passes
- **WHEN** MeldDB passes its PostgreSQL suite but the MeldStore deployment gates remain open
- **THEN** MeldStore still reports the deployment as unqualified

### Requirement: PostgreSQL qualification verifies the selected provider

MeldStore's PostgreSQL qualification runner SHALL verify that the installed
MeldDB Git commit matches the exact revision selected for this checkout before
starting disposable services. It MUST reject missing, invalid or mismatched
revision evidence without qualifying the deployment. It SHALL report the
verified revision alongside the scope actually exercised.

#### Scenario: Installed provider cannot be verified

- **WHEN** provider-only or integrated qualification starts with missing or malformed Git provenance or a different commit
- **THEN** the runner fails before starting PostgreSQL or object storage
- **AND** it reports a provider identity error without exposing connection details or claiming success

#### Scenario: Exact revision is installed

- **WHEN** the verified commit matches and a provider-only transaction test passes
- **THEN** the report identifies that revision and limits the result to the provider and catalog tests

#### Scenario: Integrated run is interrupted

- **WHEN** the revision matches but an integrated test fails during publication recovery, integrity verification or refusal to overwrite an occupied destination
- **THEN** the runner withholds a passing deployment result even if the explicit transaction tests succeeded
