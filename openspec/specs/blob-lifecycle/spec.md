# blob-lifecycle Specification

## Purpose
Defines immutable blob creation, publication, recovery, retirement, and deletion without hidden cache policy or payload replacement.

## Requirements

### Requirement: Blob publication is explicit
The system SHALL prepare payload bytes outside the catalog write transaction and SHALL make a blob visible only after its metadata and application-owned references successfully commit.

#### Scenario: Shared publication succeeds
- **WHEN** a caller finalizes a prepared payload, writes application SQL, and publishes through one transaction
- **THEN** the ready blob and application references become visible together after commit

#### Scenario: Transaction rolls back
- **WHEN** publication or an application constraint fails before commit
- **THEN** no ready blob record or application reference becomes visible

### Requirement: Blob identities and payloads are immutable
The system SHALL maintain stable public blob IDs and SHALL require a new blob identity for changed payload bytes.

#### Scenario: Caller retries with an existing ID
- **WHEN** a caller retries creation using the same ID and matching committed content
- **THEN** the system allows the caller to resolve the existing outcome without creating a duplicate

#### Scenario: Existing ID describes different content
- **WHEN** a caller attempts to create different content under an existing ID
- **THEN** the system reports a conflict

### Requirement: Retirement respects SQL references
The system SHALL retire a blob through an explicit transaction, enforce application-owned restrictive references, and defer physical deletion to resumable maintenance.

#### Scenario: Referenced blob is retired
- **WHEN** an application foreign key still restricts the blob
- **THEN** retirement fails and the ready blob remains available

#### Scenario: Physical deletion fails
- **WHEN** object removal fails after successful retirement
- **THEN** cleanup remains pending and can be retried without resurrecting the blob

### Requirement: Recovery is explicit
The system SHALL report prepared, publishing, orphaned, missing, corrupt, and pending-deletion states without silently adopting or deleting uncertain objects.

#### Scenario: Publication outcome is uncertain
- **WHEN** a process loses the commit response
- **THEN** the caller can resolve state by public ID before retry or cleanup

### Requirement: Local keys share the publication outcome
Format 2 SHALL keep caller-supplied string IDs and automatic UUIDv4 hex IDs as the public identity. Local keys SHALL be usable inside the explicit publication transaction, with the same rollback, conflict and uncertainty rules as text references. A local key MUST NOT serve as a retry token or evidence of commit.

#### Scenario: A late application link fails
- **WHEN** a transaction finalizes a blob and inserts mixed text and integer links, then a bulk foreign key fails even if the caller catches the error
- **THEN** the scope cannot commit and confirmed rollback leaves no new registry entry, ready record or dependent row
- **AND** the prepared object remains subject to existing recovery rules

#### Scenario: A commit outcome is unknown
- **WHEN** publication loses its commit response after an integer was resolved
- **THEN** the handle is quarantined and recovery uses the original public ID after reopening
- **AND** matching committed content resolves to the existing identity, while conflicting content cannot overwrite it

### Requirement: Local links protect retirement
A restrictive reference to either registry key SHALL block retirement. Successful retirement MUST preserve the public tombstone and deferred cleanup regardless of later integer allocation. Applications MUST treat local keys as scoped to one catalog and live identity.

#### Scenario: Only an integer reference remains
- **WHEN** the application removes its text link but retains a restrictive integer link and tries to retire the blob
- **THEN** retirement fails atomically and the original blob remains readable

#### Scenario: All references are released
- **WHEN** retirement commits after the application removes its last restrictive reference and physical cleanup is interrupted
- **THEN** cleanup can resume using durable object coordinates and the retired public ID cannot be reused
- **AND** cleanup cannot delete an unrelated later publication
