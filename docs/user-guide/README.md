# User Guide

[Documentation](../README.md) / User Guide

For application authors: build a generic blob workflow, then choose deployment
and recovery procedures.

## First workflow

1. For format 2, [install the 0.2.0rc1 prerelease](prerelease-0.2.0rc1.md)
   or [set up a checkout](../contributor-guide/README.md) with fresh storage.
   Keep format 1 catalogs separate with [0.1.0rc3](../prerelease-0.1.0rc3.md).
2. [Declare scalar metadata](../contracts.md#schema-declarations), then
   [import and retrieve a file](../local-files.md#import-and-retrieve).
3. [Export a persistent copy](../file-export.md).
   Move semantics remain deferred.
4. [Find records, paginate and edit metadata](../metadata.md).
5. [Store structured values](../handlers.md) with a built-in or custom handler.
6. Run the [generic dataset example](../consumers.md#start-with-the-generic-dataset-catalog)
   to compose blob publication with application-owned SQL relationships.

The [synthetic cUAS example](../consumers.md#separate-synthetic-sql-integration-fixture)
is an application fixture, not a built-in schema or required domain model.

## Choose a deployment

| Deployment concern | Guide |
| --- | --- |
| Local files | [Local storage](../local-files.md) |
| SQLite catalog configuration and concurrency | [SQLite settings](../sqlite.md) |
| S3-compatible payloads and single-host coordination | [S3 storage](../s3.md) |
| Opt-in PostgreSQL catalog | [PostgreSQL connections](../postgresql.md) |
| PostgreSQL/S3 initialization and external SQL participants | [Coordination](../postgresql-coordination.md) |

## Operate and recover

- [Lifecycle and recovery](../lifecycle.md): uncertain outcomes, retirement,
  reconciliation and exclusive maintenance.
- [Metadata evolution](../metadata.md#explicit-metadata-migration) and
  [PostgreSQL migrations](../postgresql-migrations.md).
- [Backup, restore and local transfer](../backup.md).
- [PostgreSQL whole-store recovery](../postgresql-recovery.md).
- [Offline SQLite-to-PostgreSQL transfer](../postgresql-transfer.md).

Use the [API Reference](../api-reference/README.md) for detailed contracts and
[Verification Evidence](../evidence/README.md) for tested deployment limits.
