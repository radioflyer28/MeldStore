# API Reference

[Documentation](../README.md) / API Reference

This hand-maintained index maps public APIs to their detailed topic references.
It is not a generated catalog of every signature. Examples and guarantees are
documented together in the linked pages.

| API or contract | Reference |
| --- | --- |
| `BlobSchema`, scalar fields, `Index`, identifiers and version meanings | [Schema declarations and relational layout](../contracts.md) |
| `Catalog`, `Transaction`, `sql`, `sql_many` and shared application SQL | [SQL contracts](../contracts.md#explicit-sql-and-adapters), [publication composition](../local-files.md#shared-application-transaction) |
| `LocalStorage`, `Store.import_file`, `stat`, `materialize` and integrity | [Local file operations](../local-files.md) |
| `Store.export_file`, create-only destinations and copy semantics | [File export](../file-export.md) |
| `Store.find`, `Predicate`, `Order`, `FindCursor` and guarded edits | [Metadata operations](../metadata.md) |
| `MetadataMigration`, dry runs and explicit migration | [Metadata evolution](../metadata.md#explicit-metadata-migration), [PostgreSQL migration contract](../postgresql-migrations.md) |
| `Handler`, `HandlerRegistry`, `Store.prepare`, `put` and `get` | [Format handlers](../handlers.md) |
| Prepared operations, `finalize`, `publish`, deletion and reconciliation | [File publication](../local-files.md), [lifecycle](../lifecycle.md) |
| `S3Storage`, configuration, multipart publication and recovery | [S3 contract](../s3.md) |
| SQLite runtime settings, query indexes and maintenance | [SQLite contract](../sqlite.md) |
| `Catalog.connect_postgres`, binding, SQL and failure behavior | [PostgreSQL catalog](../postgresql.md), [coordination](../postgresql-coordination.md) |
| Backup, `restore_backup`, `restore_backup_to_s3` and offline transfer | [Backup and restore](../backup.md), [S3 transfer](../s3.md#offline-backup-restore-and-transfer) |
| `PostgresArchiveTools`, `restore_postgres_backup` | [PostgreSQL recovery](../postgresql-recovery.md) |
| `SQLTransferManifest`, `TableTransfer`, cutover preflight and transfer | [PostgreSQL transfer](../postgresql-transfer.md) |

The schema-contract page preserves its S01 baseline and points to later
implemented extensions. Follow the operation-specific references for current
payload, handler and recovery behavior; original MVP sketches are design records,
not callable API documentation.

See the [User Guide](../user-guide/README.md) for a recommended learning sequence.
