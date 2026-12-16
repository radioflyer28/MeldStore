# Full catalog format 2 workload, December 16, 2026

[Verification evidence](README.md) / [Workload guide](../representative-workloads.md)

**All 103 operations passed** in 10,184.6 seconds (2 h 49 min 45 s).
This qualifies the measured single-host Windows 11 deployment with PostgreSQL
17.11 and RustFS 1.0.0-rc.6. The [machine-readable results](representative-workloads-2026-12-16.json)
include query plans, client measurements, operation details and service pins.

## Inputs and scope

- Clean MeldStore merge `f82184190edc4c63e2f373b3b9bb63405dbb1c55`
  and MeldDB `4eebe57bcb0e3c64669c32917fd79eef608976ad`.
- Python 3.13.15, SQLite 3.53.1, Psycopg 3.3.8, PyArrow 23.0.1 and obstore 0.11.1.
- The generated [corpus manifest](representative-corpus-2026-11-13.json)
  matched the earlier trial exactly. Each adapter used 100 intact Parquet
  files totaling 20,038,514,268 bytes, ranging from 103,161,284 to 297,494,487
  bytes. The fixture linked 300,000 application rows using portable public
  text IDs. The catalog uses integer primary keys internally. See the
  [format 2 tests](../format-2-verification.md) for integer application references.
- Local and Docker free space reserves were 2 GB each. The run had a six-hour
  deadline, a 4 GB client memory budget, a 300-second whole-request timeout
  and zero automatic S3 retries. The maximum observed heartbeat gap was
  1.018 seconds against the 30-second limit.

## Measurements

Times are seconds. Totals include checks outside the individually timed phases.

| Catalog | Passed | Total | Import | Backup | Restore | PostgreSQL cutover |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct SQLite | 35 | 3,777.5 | 378.7 | 313.7 | 887.0 | 767.0 |
| MeldDB SQLite | 35 | 3,660.2 | 384.0 | 288.2 | 827.2 | 724.4 |
| MeldDB PostgreSQL | 33 | 2,310.2 | 374.9 | 282.2 | 909.5 | N/A |

All three adapters completed the query and batch matrices, 1/2/4-client
runs, rollback and uncertain publication recovery, interrupted migration
and backup, full restore, and rejection of corrupt and occupied destinations.
Each SQLite source also passed preflight and transfer into a fresh PostgreSQL
destination with explicit limits of 100 entries and 302,000 metadata rows.
The run rechecked source payloads after these operations.

A first attempt stopped during MeldDB SQLite import when the Docker volume
sampler failed. The runner did not retain the underlying diagnostic. That
attempt is excluded from the results. The successful run started from fresh
services and data with unchanged code and limits. It recorded no unavailable
volume samples. Neither run retained any of its five Docker resources.

## Independent verification

The post-run check validated the operation matrices and all 57 source
fingerprints, the Git revisions, the clean checkout and frozen lock identity.
It reread all source files and verified sizes, XXH3-128 hashes, row counts
and ordinal sequences. All three archive manifests marked catalog format 2
and matched the expected public IDs, lengths and hashes. The PostgreSQL
archive recorded 100 distinct positive local integer keys. The report's
XXH3-128 digest is `31ee781f1d9593b928ff9a66a30db0d8`.

Use a fresh destination and keep the host powered and open. A failed full
run requires a new invocation. The interval checkpoint mechanism applies
only to the metadata harness.

```powershell
uv run --frozen --extra test --extra arrow --extra postgres --group postgres-test python tools/qualify_representative.py --profile representative --keep-awake --seconds 21600 --request-timeout-seconds 300 --output .qualification/format2-reproduction
```

This run covers a single coordinating host and loopback services. AWS,
multiple hosts and full-scale Linux remain unqualified. Differences from the
[format 1 trial](../representative-workloads-verification.md) cannot be
attributed to the key layout alone. The provider and the catalog both changed.
