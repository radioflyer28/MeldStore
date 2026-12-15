# Spec Delta

## MODIFIED Requirements

### Requirement: PostgreSQL catalog SQL remains application-owned
MeldStore SHALL expose ordinary SQL metadata and the stable `ms_blobs(id)` reference target in both formats. New PostgreSQL catalogs SHALL default to format 2 with a generated 64-bit identity primary key `ms_blobs(row_id)` and the same public and local identity guarantees as SQLite. Applications SHALL retain ownership of their schema and migrations. The PostgreSQL catalog SHALL preserve public schema, query, and guarded-edit behavior, including bounded pagination, normalized UTC timestamps, and monotonic metadata versions.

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
- **WHEN** a valid format 1 or 2 PostgreSQL catalog is opened
- **THEN** registration and normal operations retain its format without automatic conversion
- **AND** a format 2 catalog with a missing or wrongly owned identity sequence fails validation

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

#### Scenario: A format 1 cutover keeps the original layout
- **WHEN** a caller uses an existing valid format 1 transfer manifest without requesting conversion
- **THEN** the destination preserves the original format and public references without requiring new mapping declarations
