# Spec Delta

## MODIFIED Requirements

### Requirement: Adapter-independent catalog compatibility
The system SHALL retain identical ordinary SQL catalog formats and application-owned relationships across adapters. Direct SQLite usage SHALL not import MeldDB or optional format packages. Neither an adapter switch nor a dependency upgrade SHALL migrate catalog schema, change IDs, rewrite payloads or alter backup format. Catalog conversion MUST be explicit. Application and blob publication SQL SHALL retain one shared transaction, with payload I/O outside long-lived write scopes.

#### Scenario: Catalog reopens under the other adapter
- **WHEN** a catalog populated with application foreign keys under one adapter is reopened with the other
- **THEN** schema, IDs, metadata, guarded versions and relational constraints remain usable without conversion

#### Scenario: Existing payload is exported after adoption
- **WHEN** an existing blob is exported after the dependency update
- **THEN** its recorded size and XXH3-128 integrity checks still apply, existing destinations are not overwritten, and neither payload nor catalog format is changed

#### Scenario: Independent direct adapter
- **WHEN** MeldDB and optional format imports are blocked and direct SQLite is selected
- **THEN** catalog creation, read/write transactions, outcome handling and maintenance remain usable independently

#### Scenario: Format 1 remains in service
- **WHEN** either SQLite adapter opens, writes, registers a schema in or backs up a valid format 1 catalog
- **THEN** the text primary key and existing application relationships remain usable in format 1 without implicit conversion

## ADDED Requirements

### Requirement: New catalogs offer two explicit registry targets
New SQLite catalogs SHALL default to format 2 with a database-generated integer primary key `ms_blobs(row_id)` and a unique non-null text key `ms_blobs(id)`. Both SHALL be immutable. Applications own the choice of explicit target. Guidance SHALL recommend the integer for new catalog-local links and the text key for portable references.

#### Scenario: Application resolves a local reference
- **WHEN** a caller queries the registry by public ID in the transaction that finalized a new blob
- **THEN** ordinary SQL returns exactly one local key usable by dependent inserts before commit
- **AND** explicit text and integer references resolve to the same blob after reopening under the other adapter

#### Scenario: Invalid catalog layout
- **WHEN** the format is unknown, the version disagrees with the installed structures or a required identity constraint is missing
- **THEN** the affected operation fails without guessing the format, repairing DDL or publishing data

### Requirement: Metadata preserves public identity across internal integer joins
Format 2 SHALL associate live objects and metadata by registry integer while preserving the schema table's text primary key and existing public foreign-key targets. It MUST enforce agreement between the integer, public ID, schema and schema version. It SHALL preserve user fields, public record shapes, guarded edits, ordering and cursor semantics.

#### Scenario: A user field shares the registry key name
- **WHEN** a schema declares a field named `row_id` and a page spans several batches with tied sort values
- **THEN** that field retains its application value, public ID breaks ties and continuation returns each selected record once without exposing internal keys or fetching payloads

#### Scenario: A relationship is inconsistent
- **WHEN** a write mixes two valid identities, changes either registry key or attaches metadata to the wrong version
- **THEN** the transaction cannot commit the mismatch

#### Scenario: Schema migration resumes
- **WHEN** a versioned metadata migration resumes after a committed batch
- **THEN** the same two keys and dependent rows survive, with correct versions and no duplicate transformation

### Requirement: Catalog conversion requires reviewed dependencies
Format 1 to 2 conversion SHALL require an explicit offline operation and an application inventory covering foreign keys, indexes, views, triggers and affected SQL. It MUST refuse missing or ambiguous mappings, unsupported objects and unreviewed shorthand references. It MUST NOT infer a change of target from column type or rewrite application SQL implicitly.

#### Scenario: A relationship omits its target column
- **WHEN** the old definition uses `REFERENCES ms_blobs` or the original target intent cannot be established
- **THEN** preflight blocks conversion until the application supplies reviewed explicit target DDL and a verified mapping

#### Scenario: An application keeps text references
- **WHEN** reviewed definitions reference the public ID or a schema table's text key
- **THEN** conversion preserves those targets and values while converting only explicitly selected application links to integers
