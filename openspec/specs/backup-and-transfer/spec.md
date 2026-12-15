# backup-and-transfer Specification

## Purpose
Defines offline, verified backup, restore, and relocation of the whole catalog-plus-payload store without automatic cutover or source deletion.

## Requirements

### Requirement: Backup captures catalog and referenced payloads
The system SHALL create an offline artifact containing the whole catalog, an application declaration, identity metadata, and every ready referenced payload verified at source and destination. For SQLite the artifact SHALL include a physical snapshot and portable SQL export. For PostgreSQL it SHALL include a PostgreSQL-native archive of the dedicated catalog database.

#### Scenario: Application SQL exists
- **WHEN** the shared catalog contains application-owned tables, triggers, indexes, and foreign keys
- **THEN** the catalog artifact preserves the supported SQL objects and data, and the SQLite SQL export represents their supported SQLite schema and data

#### Scenario: Lifecycle is unfinished
- **WHEN** publishing, migration, prepared-token, or pending-deletion work remains
- **THEN** backup refuses to create a completed artifact until the caller resolves it

### Requirement: Completed artifacts are manifest-last
The system SHALL publish a bounded, checksummed manifest only after catalog and payload copies complete successfully.

#### Scenario: Backup process exits early
- **WHEN** interruption occurs before completion
- **THEN** the destination lacks the completed manifest and is not accepted as a valid backup

### Requirement: Restore uses a fresh destination
The system SHALL validate the complete artifact and copy all payloads before publishing a fresh destination catalog, preserving public IDs, versions, keys, encodings, metadata, and application SQL.

#### Scenario: Restore destination exists
- **WHEN** the requested destination already exists or overlaps protected source paths
- **THEN** restore refuses it without overwriting or merging content

### Requirement: Transfer is a non-destructive offline copy
The system SHALL implement transfer through verified backup and restore, leave the source unchanged, and require applications to perform cutover explicitly.

#### Scenario: Transfer completes
- **WHEN** a local or S3 source is transferred to a fresh supported destination
- **THEN** the returned destination preserves logical identities and the application decides whether to switch consumers

#### Scenario: Transfer response is uncertain
- **WHEN** the final response is lost after destination publication
- **THEN** the caller inspects and validates the destination rather than retrying with overwrite

### Requirement: Provider backup is a whole-catalog foundation
When the MeldDB SQLite adapter is selected, the system SHALL use MeldDB's physical SQLite backup primitive to capture the complete shared SQL database, including MeldStore and application-owned external tables. MeldStore MUST NOT represent MeldDB's managed logical export as a complete catalog or blob-store backup; MeldStore remains responsible for its portable SQL export, payload copying, integrity verification, lifecycle checks, and manifest-last publication.

#### Scenario: Shared catalog is physically snapshotted
- **WHEN** a MeldStore catalog containing application-owned tables, indexes, triggers, foreign keys, and data is snapshotted through the MeldDB SQLite adapter
- **THEN** the detached physical snapshot contains those SQL objects and data and opens independently as a valid SQLite database

#### Scenario: Complete backup is requested
- **WHEN** a caller creates a complete MeldStore backup while using the MeldDB SQLite adapter
- **THEN** MeldStore builds the artifact from the whole-database snapshot, its own portable SQL export, and verified payload copies without substituting MeldDB's managed logical export

#### Scenario: Only the provider snapshot exists
- **WHEN** an operator takes only the MeldDB physical database backup
- **THEN** the result is identified as a catalog-only snapshot and is not represented as a complete MeldStore catalog-plus-payload backup

### Requirement: PostgreSQL recovery uses a fresh verified destination
MeldStore SHALL provide an operator-assisted recovery procedure from a completed PostgreSQL catalog-plus-payload artifact. The procedure SHALL restore to a fresh isolated database and storage prefix, validate application SQL and payload integrity, and require explicit operator cutover.

#### Scenario: PostgreSQL archive and payloads restore together
- **WHEN** the operator restores a completed PostgreSQL artifact with application-owned SQL into a fresh destination
- **THEN** the restored catalog preserves supported objects, IDs, versions, and constraints, and the operator can retrieve verified payloads before switching clients

#### Scenario: Only the database archive is available
- **WHEN** an operator supplies only the PostgreSQL database archive or payload verification fails
- **THEN** the procedure rejects the input as a complete restore and withholds destination readiness

### Requirement: Whole-store recovery preserves catalog identity
Backup and same-backend restore SHALL preserve the source catalog format, live registry keys, dependent SQL, public IDs, descriptors, versions and retirement history. Format 1 artifacts MUST be rejected. Format 2 restoration MUST verify allocator state and key correspondence before readiness. A metadata snapshot alone MUST NOT qualify whole-store recovery.

#### Scenario: A format 2 backup is restored
- **WHEN** a whole-store artifact with mixed foreign keys is restored into a fresh destination
- **THEN** the restored registry retains each key pair, all dependent joins agree and the next publication can allocate a key without collision
- **AND** verified payloads are retrievable by public ID

#### Scenario: A valid older artifact is supplied
- **WHEN** a caller supplies a complete format 1 backup from a previous release on either backend
- **THEN** restore reports an unsupported catalog format before destination changes or payload copy
- **AND** the source artifact remains unchanged even if its manifest version is also used by format 2

#### Scenario: An allocator or association is unsafe
- **WHEN** verification finds conflicting keys, a damaged association or unsafe next allocation
- **THEN** recovery withholds readiness and reports the failed check

### Requirement: Logical transfers verify every affected reference
A logical copy that generates local keys MUST reconcile every dependent row by public ID using a one-to-one mapping of live identities. It SHALL require exclusive access, fresh non-overlapping destinations, application verification, verified payloads and explicit operator cutover. It MUST preserve the source.

#### Scenario: The allocation order changes
- **WHEN** a copy changes the integers associated with public IDs, including a permutation where every old integer still exists
- **THEN** destination links resolve to the original public IDs and objects, with unchanged metadata, descriptors, versions and retirement history
- **AND** a missing, duplicate or swapped mapping prevents readiness even when foreign keys and counts pass

#### Scenario: Preflight or copy fails
- **WHEN** the destination is occupied, work is unresolved, application verification fails, payload integrity fails or copying stops before publication
- **THEN** the operation neither overwrites existing data nor marks an incomplete destination ready
- **AND** the original store remains available for recovery and no clients are switched automatically

#### Scenario: The final response is lost
- **WHEN** completion of a format 2 transfer is uncertain
- **THEN** the operator can inspect destination readiness and verify the mapping before cutover without destructive retry
