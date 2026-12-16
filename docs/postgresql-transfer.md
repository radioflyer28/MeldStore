# Offline SQLite to PostgreSQL cutover

[Documentation](README.md) / [User Guide](user-guide/README.md)

Current integrated status and tested limits: [PostgreSQL qualification](postgresql-verification.md).

`preflight_sqlite_to_postgres` and `transfer_sqlite_to_postgres` are explicit
offline operations. They require an exclusive source Catalog and a fresh dedicated
PostgreSQL database using `public`. Transfer additionally requires a fresh local
coordinator directory and empty explicit S3 prefix. The source remains unchanged;
the caller decides when to switch clients. PostgreSQL whole-store recovery and
integrated deployment qualification remain separate gates.

Only format 2 sources are supported. Opening a format 1 source fails before
destination setup. Use a matching release on an isolated copy to inspect it.
A same-backend restore preserves integer keys. A logical transfer allocates
new keys independently in preflight and in the final import.

## Application SQL manifest

MeldStore translates its own catalog layout and preserves public blob IDs, schema
and concurrency versions, physical descriptors, encoding declarations, completed
migration history and retirement/cleanup history. It preserves logical storage ID
and object keys while assigning a new physical catalog/coordinator binding.
It never translates application SQL automatically.

Supply `SQLTransferManifest(application, source_objects, target_objects, ddl,
tables, verify)`. The application declaration contains nonempty `id` and
`schema_revision`. Source and target inventories map exact object names to kinds.
The source inventory must enumerate every external table, explicit index, view
and trigger. SQLite implicit autoindexes are excluded. The target inventory also
includes PostgreSQL-generated primary/unique indexes, functions and sequences.
Do not use the reserved `ms_` or `sqlite_` namespaces for application objects.

`ddl` is ordered, trusted PostgreSQL SQL using native bindings/quoting. It creates
the target application schema and constraints after MeldStore's tables are loaded.
Each source application table needs exactly one `TableTransfer(source, target,
fields, transform=None, blob_references={}, verification_columns=())`. Target tables must be distinct. `fields` maps target
column names to explicit MeldStore scalar `Field` declarations. The optional
transform receives a plain source row and returns exactly the target columns.
Transforms produce SQL values: booleans are 0/1 and timestamps canonical UTC text.
Use an explicit transform for unsupported application representations.

The same strict scalar checks apply as for metadata: no implicit coercion,
nonfinite floats, out-of-range integers, embedded NUL PostgreSQL text or overlong
PostgreSQL identifiers. Metadata/application rows are bounded by explicit
`max_rows` (default 100,000, maximum 1,000,000); payload bytes are copied in chunks.
Provide application tables in their dependency order. Deferred constraints may be
used where appropriate. `verify(tx)` must explicitly return `True` after checking
the application's joins, constraints and expected values. Library verification
also checks target inventory, transferred row counts and owned SQL structure.

For a complete executable manifest with tables, a foreign-key junction, view,
index and trigger, see `tests/postgres_provider/test_transfer_postgres.py`.

### Local integer references

Always spell out the referenced columns. SQLite shorthand `REFERENCES ms_blobs`
is ambiguous across formats and rejected. Review and rewrite that DDL, plus
any views, triggers and joins. Keep text links to `ms_blobs(id)` and schema
table `id` columns unchanged. Use the registry for integer links.

For example, given an application table with a stable row number `n` and a
nullable SQLite `ref INTEGER REFERENCES ms_blobs(row_id)`, include this DDL
and mapping in the manifest, and inventory the table and target primary index.

```python
from meldstore import Integer, TableTransfer

ddl = "CREATE TABLE app_local (n BIGINT PRIMARY KEY, ref BIGINT REFERENCES ms_blobs(row_id))"
mapping = TableTransfer(
    "app_local", "app_local", {"n": Integer(), "ref": Integer()},
    blob_references={"ref": "ref"}, verification_columns=("n",),
)
```

Map **every** source integer link to its target column, including each
integer part of a composite FK. Keep each composite foreign key together in
the target DDL. Splitting a key into separate constraints loses the guarantee
that the columns identify the same blob. Select stable target verification columns
that distinguish application rows. A transform can rename an integer column
but must pass through its original value. MeldStore resolves it through the
public ID after inserting the destination registry. Missing, duplicate and
unresolved mappings fail. Nulls and repeated references retain their meaning.
Verification columns document which application fields identify a row. The
importer compares them along with every other mapped field and preserves
multiplicity, so duplicate application rows are checked too. This comparison
runs after the application callback. Independently verify application
semantics in that callback, for example by joining on `b.row_id = a.ref` and
checking `(a.n, b.id)` against the expected public IDs in order. The executable
cutover example is `test_integer_remap_and_verified_cutover` in the suite above.

## Preflight and transfer

```python
import os
from meldstore import Catalog, LocalStorage, Store
from meldstore import preflight_sqlite_to_postgres, transfer_sqlite_to_postgres

with Catalog("source.sqlite", maintenance=True) as catalog:
    source = Store(catalog, LocalStorage("source-objects"))
    report = preflight_sqlite_to_postgres(
        source, os.environ["TARGET_DSN"], manifest=application_manifest,
    )
    result = transfer_sqlite_to_postgres(
        source, os.environ["TARGET_DSN"], "new-coordinator",
        manifest=application_manifest,
        bucket=os.environ["TARGET_BUCKET"], prefix=os.environ["TARGET_PREFIX"],
        config=s3_config,
    )
    assert result["destination_ready"]
```

All source clients, application SQL writers and payload readers must stop first.
The source access gate stays exclusive through snapshot, preflight and transfer.
The PostgreSQL target must be dedicated and quiesced; do not let unbound SQL clients
write to it during cutover. The final deployment uses the cooperative protocol in
[PostgreSQL coordination](postgresql-coordination.md).

Preflight snapshots the complete source catalog, validates lifecycle/SQL integrity,
audits application mappings and values, and executes the proposed target import
inside a rollback-only transaction. Pending constraints are forced through the
public provider validation API before rollback. Successful preflight leaves no
target tables or payloads. Application callbacks may run more than once: avoid
external side effects and nondeterministic transforms. Rollback cannot undo such
effects or make arbitrary trusted application SQL safe.

Transfer repeats preflight from its own quiesced source snapshot. It checks the
target database, prefix and local path before creating destination storage. Each
referenced payload is verified at source, copied create-only under its original
key, and verified at destination. Only then are owned/application SQL and the new
binding published in one database transaction. The local identity marker alone
cannot admit a client if that transaction rolls back. The returned result includes
the new catalog ID, logical storage ID, coordinator directory and application
declaration; it never includes connection or S3 credentials.

## Interruption, cutover and rollback

An interruption can retain copied objects, staging files or local identity evidence.
Preserve that destination for inspection. It is not automatically adopted, cleared,
overwritten or resumed; retry with fresh destinations. After an uncertain final
commit, explicitly reopen the target with its existing coordinator and inspect
stable blob IDs, descriptors and application joins. Do not infer rollback or delete
potentially referenced objects from a missing response.

Successful transfer leaves the source intact and does not switch application
configuration. Verify representative target retrieval and application queries,
then explicitly point clients at the target. Before target writes begin, the
unchanged source remains the rollback option. After target writes begin, returning
to the source requires explicit data reconciliation. Keep source and target
coordinator directories separate and never run two hosts against one binding.

Historical format 1 qualification only. Live run `20261111T211144Z-bdee2e` passed 195 tests with zero skips,
including both SQLite source adapters, versioned metadata, preserved application
SQL/history, copied-byte verification, occupied targets, interrupted publication
and destination tampering. This intermediate evidence covers cutover. Native recovery and final integrated
results are recorded in the current verification record linked above.
