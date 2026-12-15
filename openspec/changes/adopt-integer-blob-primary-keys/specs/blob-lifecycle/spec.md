# Spec Delta

## ADDED Requirements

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
