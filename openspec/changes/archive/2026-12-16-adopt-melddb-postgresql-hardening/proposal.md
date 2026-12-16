## Why

MeldStore still uses the MeldDB revision that triggered Psycopg JSON loader
warnings during format 2 qualification. The PostgreSQL lab starts services before
its pytest fixture checks whether the installed provider matches the selected commit.

## What Changes

- Adopt the exact MeldDB commit `4eebe57bcb0e3c64669c32917fd79eef608976ad`,
  including the loader correction and managed PostgreSQL inspection changes.
- Require the installed Git revision to match the selected dependency before
  starting PostgreSQL qualification. Keep package and workload checks aligned.
- Requalify fresh format 2 stores, application SQL, cutover and recovery.
  Record the new evidence separately from earlier results.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `postgresql-metadata` requires the PostgreSQL qualification harness to reject
  missing or mismatched provider provenance before it starts services.

## Impact

MeldStore dependency metadata, uv lockfile, qualification tools, tests and
evidence change. The public blob API, catalog layout, and application-owned
SQL checks stay intact. The shared metadata-provider contract already requires
exact-revision qualification. The provider changes preserve the SQL, transaction
and failure guarantees consumed here. No shared store edits are planned.
This work excludes publication and full-scale workload claims.
