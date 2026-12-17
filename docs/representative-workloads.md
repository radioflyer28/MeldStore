# Representative workload qualification

[Documentation](README.md) / [Contributor Guide](contributor-guide/README.md)

This development harness implements `qualify-postgresql-representative-workloads`.
The [format 2 qualification](evidence/format-2-workload-2026-12-16.md)
passed all 103 operations on December 16 across the three adapters.
See the [earlier format 1 trials](representative-workloads-verification.md)
for the December 15 and original November measurements.

Use uv with the locked test, Arrow and PostgreSQL extras:

```powershell
uv run --frozen --extra test --extra arrow --extra postgres python tools/qualify_representative.py --profile smoke --generate-only --output .qualification/corpus-smoke
```

Output must be fresh. Generation uses only synthetic values, bounded 4,096-row
Parquet groups, no compression or dictionary encoding, and a recorded seed and
PyArrow version. Each file contains many rows and remains intact. A versioned
manifest records encoded decimal byte sizes, row counts, synthetic identities
and XXH3-128 digests. The generator validates every file before returning.

| Profile | Files | Encoded size per file | SQL relationship rows | Clients |
| --- | --- | --- | --- | --- |
| smoke | 4 | 1-4 MB | 2,000 | 1, 2 |
| representative | 100 | 100-300 MB | 300,000 | 1, 2, 4 |
| custom | explicit | explicit | explicit | 1, 2 |

The representative profile must be explicitly selected. Overrides require
`--profile custom` with `--files`, `--min-bytes`, `--max-bytes` and
`--relationships`; customized or smoke output never inherits representative
qualification. Reproducibility is scoped to the generator and dependency versions.
The manifest is written only after generation; interruption leaves an incomplete
corpus. A corpus-only result is never a completed workload report.

Generated files and raw evidence belong under ignored `.qualification/`.
Do not commit Parquet data, private source paths, credentials or real identifiers.

## Full workflow and resource preflight

The complete CLI now runs all three adapters against pinned disposable services:

```powershell
uv run --frozen --extra test --extra arrow --extra postgres python tools/qualify_representative.py --profile smoke --output .qualification/workload-smoke
uv run --frozen --extra test --extra arrow --extra postgres python tools/qualify_representative.py --profile representative --preflight-only --request-timeout-seconds 300 --output .qualification/workload-preflight
uv run --frozen --extra test --extra arrow --extra postgres python tools/qualify_representative.py --profile representative --request-timeout-seconds 300 --output .qualification/workload-full
```

Preflight inspects free bytes on PostgreSQL and RustFS mounted Docker volumes
separately from host free space. It conservatively budgets five corpus copies
on the host and four in Docker, plus reserves, and accounts for Docker backing
storage sharing the host disk. Failure does not reduce the workload. Services use
loopback endpoints, ephemeral credentials and run-owned disk-backed volumes.

`--memory-bytes` defaults to 4,000,000,000 per adapter including its concurrent
clients; `--seconds` defaults to 14,400 for the complete run; `--reserve-bytes`
defaults to 2,000,000,000 on each monitored filesystem. Generation and workload
boundaries check limits; the supervisor monitors process memory and runtime.
Service disk is checked at two-second intervals. The runner retains partial
reports on failure. No existing destination is adopted or overwritten.

To reproduce the [December 16 format 2 trial](evidence/format-2-workload-2026-12-16.md),
use a fresh output directory and allow up to six hours. Keep the host powered
and the lid open. `--keep-awake` prevents idle sleep only. After interruption,
start a new run in a fresh directory. Only the metadata interval harness
supports checkpoints.

```powershell
uv run --frozen --extra test --extra arrow --extra postgres --group postgres-test python tools/qualify_representative.py --profile representative --keep-awake --seconds 21600 --request-timeout-seconds 300 --output .qualification/format2-reproduction
```

To clean Docker resources after interruption, use the original output directory:

```powershell
uv run --frozen --extra test --extra arrow --extra postgres python tools/qualify_representative.py --cleanup --output .qualification/workload-full
```

Cleanup requires both a resource entry in the run manifest and a matching Docker
ownership label. Run it after the owning workload process has exited. Older
manifests may refer to resources created before per-run labels were added.
Inspect those resources directly before removing them. Local evidence remains
available for inspection.

## SQL fixture and operation boundaries

The fixture owns configurations and many interval associations per intact file.
All relationships use SQL foreign keys; no domain types enter the library.
Interval joins use half-open `[start, end)` semantics, normalized UTC text and
an independent generated oracle. Pagination and byte verification cover every
file. Queries cover exact boundaries and several selectivities.

Batch samples compare repeated SQL with `sql_many` at 100/1,000/10,000 parameter
sets, bounded by the profile size. Index experiments affect only disposable
application tables. Reports contain plans, index build time and write/query cost;
one API call does not imply one network round trip. The report label `start`
means the start-first index alone; `end` means an additional end-first index
exists alongside it. The optimizer can choose either index or a scan. These are
sequential observations, not controlled causal measurements of index benefit.
Metadata phases assert zero
payload I/O and instrumented writes reject storage calls in SQL write scopes.

Client admission is explicitly serialized because S3 coordinator initialization
takes an exclusive lease. After admission, independent processes execute
concurrent reads, disjoint edits and competing guarded edits. There are no
connection/transaction retries. Expected stale-version conflicts are counted
separately from successful operations and unexpected failures.

Operational phases cover dry-run/no-change, durable migration interruption and
reopen/resume, uncertain publication with explicit reopen/inspection, interrupted
backup without a completion manifest, full backup/restore, corrupt artifact and
occupied-destination rejection, and SQLite-to-PostgreSQL cutover. Every successful
copy verifies the entire payload corpus and application rows. A failed SQLite
restore may retain staging files; it must not publish a ready catalog. Source
state and payloads are verified after operational phases.

## Interpreting evidence

`report.json` is atomically replaced and starts incomplete. Each adapter runs in
a fresh process and keeps its own partial report. JSON contains exact installed
MeldDB provenance, source revision/dirty state, lock identity, service digests,
codec/client/native archive versions, actual counts and phase results.
`summary.txt` is written only after all required phases pass. A smoke success
explicitly leaves representative qualification false. Missing prerequisites or
phases fail instead of skipping.

Query latency uses five warm-up calls and at least 100 measured calls per case;
p50/p95 include units and sample counts. First-pass I/O is not labeled cold-cache.
Measurements include instrumentation overhead and are observations, not an SLA.
RSS includes per-process lifetime peaks; concurrent aggregate RSS is sampled at
50 ms intervals. Staging/catalog/archive disk is sampled at 250 ms intervals and
excludes the source corpus. Samples can miss short peaks. Client usage is not
PostgreSQL/RustFS memory usage. Unknown metrics must not be represented as zero.

Raw reports and datasets remain ignored. Review sanitized evidence before
committing a summary; no paths, credentials, private identities or payloads belong
in public artifacts. Full-scale qualification is limited to the host actually run.


### Docker volume sampling

The runner uses `du` for usage and `df` for free space. When every error
reports a disappearing file under the sampled directory, `du` gets up to
three attempts. If all three fail this way, the runner records an unavailable
sample and still checks the free-space reserve. Without a complete sample,
`sampled_service_volume_bytes` is null. A partial traversal never counts.

Other probe failures stop qualification. Check `volume_probe_failure` in
`report.json` for a supervisor or preflight failure. For a failed adapter,
look under `adapters.<adapter>.volume_probe_failure` or in that adapter's
own report. If Docker cleanup also fails, the report retains the original
probe diagnostic alongside the final error type.
The diagnostic records the service, probe, attempt number,
exit code (null without a result) and a fixed reason. Raw output, container
names and paths are excluded.

- For `permission_denied`, check access to the mounted volume.
- For `launch_failed` or `command_failed`, check Docker availability and the
  service state. For `invalid_output`, check the reported directory, mount
  and KiB units in the image's `du` or `df` output.
- For `timeout`, check the command and remaining workload budgets.

After a failed workload, the adapter skips the final `docker stats` snapshot
to preserve the original error. Otherwise this snapshot measures service
memory and CPU at the end of the variant.

Service-volume high-water counters can carry earlier observations across adapter
processes. Interpret their maximum as a shared-lab high-water observation, not
as isolated per-adapter disk usage; local variant disk measurements are separate.
Source-file fingerprints accompany the Git revision so dirty working-tree runs
identify the exact implementation used. SQL/storage call counts cover wrapped
public APIs; absent counts in uninstrumented operational phases are unavailable,
not zero. Native archive subprocess work is included in elapsed times, not
interpreted as public SQL-call counts.

See [the verification record](representative-workloads-verification.md) for
completed runs, measured follow-ups and qualification boundaries.

## Uninterrupted measurements on Windows

For a long run on Windows, add `--keep-awake` to request an idle-sleep hold for
that process only. It does not change the power plan or keep the display on,
and cannot override lid-close or explicit sleep. See Microsoft's
[SetThreadExecutionState contract](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-setthreadexecutionstate).
The hold is released on exit. Keep the machine powered and open during the run.

A separate heartbeat detects scheduling or wall-clock gaps exceeding 30 seconds.
Such a gap invalidates the run; required resource checks stop further work and
reports retain the interruption evidence. This detects disrupted measurements,
not a guaranteed diagnosis of sleep versus severe scheduling delay or clock change.
There are no automatic retries of interrupted database or blob operations.


The cutover phases pass explicit limits derived from the declared workload:
`max_entries = file_count` and
`max_rows = relationship_count + 10 * file_count + 1000`. The bounded allowance
includes blob descriptors, schema/migration state and configuration rows. The
100-file profile therefore permits at most 302,000 total metadata rows.
Both preflight and transfer use this explicit limit in place of the public
transfer API's 100,000-row default.
Reports record both limits for preflight and transfer. Separate opt-in live tests
exercise 300,000 relationships with small payloads on both SQLite adapters; those
tests are regression evidence, never a substitute for representative file sizes.
Ownership records use the same bounded Windows sharing-error replacement as
evidence reports; persistent denial still fails and preserves the prior record.


## Large-file request budgets

`--request-timeout-seconds` sets a finite, positive timeout for a complete S3
request, including response-body consumption. It defaults to 60 seconds; use
`--request-timeout-seconds 300` for the representative command above. The report
records this explicit client policy and `max_retries: 0`. The overall runtime,
memory, disk, correctness and complete-workload gates remain in force. No
database or payload operation is automatically retried.

A fifth Windows attempt hit a response-body timeout during restored payload
verification despite continuous host execution. The timeout is not limited to
connection establishment: consuming a large stream must finish within it. See
[obstore's client configuration](https://developmentseed.org/obstore/latest/api/store/config/#obstore.store.ClientConfig.timeout).
A larger declared budget is a measured deployment setting, not a throughput SLA
or a change to MeldStore's public storage defaults. Custom 100-300 MB diagnostics
remain explicitly non-representative. The full 100-file run passed separately
on Windows using the recorded 300-second setting.
