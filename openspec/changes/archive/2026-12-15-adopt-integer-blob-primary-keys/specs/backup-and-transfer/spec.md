# Spec Delta

## ADDED Requirements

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
