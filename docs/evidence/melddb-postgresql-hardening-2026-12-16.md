# MeldDB PostgreSQL provider adoption, 2026-12-16

[Verification evidence](README.md) / [PostgreSQL metadata](../postgresql.md)

The development checkout selects MeldDB
`4eebe57bcb0e3c64669c32917fd79eef608976ad` in both the project and uv
lock. This revision includes the Psycopg JSON decoder fix and inspection
of MeldDB-managed structures. MeldStore continues to check its own SQL
catalog. The shared SQL and transaction guarantees are unchanged.

## Scope

The synthetic workload and interval reports record clean MeldStore commit
`2f31d86e8408736e8fd5c05d5a975fb2c4013913`. The live integration suites
ran on the implementation working tree before that commit. The local suite
rerun spanned the commit. The installed provider was the same throughout.
Only the two MeldDB references changed in the lockfile. The clean checkout
reported lockfile XXH3-128 `4ae305c6d2db7d76b1440cc8d1b34a89`.

This was a Windows run with Python 3.13.15, SQLite 3.53.1, Psycopg 3.3.8,
PostgreSQL 17.11 and RustFS 1.0.0-rc.6. Disposable loopback services used
ephemeral credentials and a single coordinating host. The image pins were

- `postgres:17@sha256:67f41722b7a8cbdb868a44a4995c846eddfdc2973bccb291ce937dce88ad5675`
- `rustfs/rustfs:1.0.0-rc.6@sha256:97171b3d72cd47dc81000f92ea84de25608bfc35a94c965501afaeb5d99f6035`

## Results

| Check | Result |
| --- | --- |
| All extras, excluding dedicated PostgreSQL and S3 suites | 1,071 passed, 12 skipped. Seven symlink cases lacked Windows permissions. Five live cases ran separately. |
| Provider and deployment lab | 289 passed with no skips. Run `20261216T191143Z-1ea161` verified the Git commit, repeated JSON and JSONB decoding without the Psycopg closure warning, application catalog drift, rollback, interrupted publication, cutover and native restore. |
| RustFS lab | 27 passed plus outage, conditional publication, multipart and 32/256 MiB transfer probes. |
| Synthetic payload smoke | Four files, 10,350,345 bytes and 2,000 application links per adapter. Direct SQLite and MeldDB SQLite each passed 34 operations. PostgreSQL passed 32. |
| Interval metadata smoke | Paused after 12 of 24 treatments, resumed at 13 and completed all 24 across two sessions. |
| Live workload tests | Five passed separately. Both SQLite sources passed preflight and PostgreSQL cutover with four small files, 300,000 links and a 301,040-row allowance. |
| Build and installation | Both wheel and sdist passed core and all-format plus PostgreSQL installs in fresh environments. Each verified the declared dependency and installed Git revision. |

Ruff and the frozen lockfile check passed. In a separate test-only environment,
28 provider and compatibility tests passed without optional extras.

The original local run found 23 failures in recovery tests using November
evidence. The tests now replay the original provider selection in the fixture.
A separate regression confirms that current recovery refuses the older
checkpoint before cleanup. The original evidence files are unchanged.
The [historical key study](../catalog-controls.md#frozen-integer-key-study)
runs offline with its archived lockfile.

The smoke report passed a second check of the corpus, operation matrix,
clean source fingerprints and exact provider. The interval reports passed
checkpoint and completion validation, including equality of the first 12
treatments across sessions. Post-run inspection found none of the nine
containers and volumes listed in the three run ownership records.

These runs overlapped other tests on the same host. They establish correctness
at smoke scale. The [earlier full payload trial](../representative-workloads-verification.md)
used format 1. The format 2 full trial, Linux CI for this revision, AWS and
multi-host operation remain outside this evidence. Local packages still use
the old prerelease version string. No artifacts were published.

## Reproduction

Use the implementation revision above with full Git history, Docker and uv.
Choose fresh output directories. Each smoke session has a 900-second budget.
The interval harness can resume from a verified pause. An interrupted payload
trial needs a fresh run.

```powershell
uv sync --frozen --all-extras
uv run --no-sync python -m tools.qualification.study_environment
uv run --no-sync ruff check .
uv run --no-sync pytest -q -rs --ignore=tests/postgres_provider --ignore=tests/test_s3.py
uv run --no-sync python tools/postgres_lab.py --with-rustfs
uv run --no-sync python tools/s3_lab.py
uv run --no-sync python tools/qualify_representative.py --profile smoke --seconds 900 --output .qualification/provider-smoke
uv run --no-sync python tools/qualify_intervals.py --profile smoke --pause-after 12 --seconds 900 --output .qualification/provider-paused
uv run --no-sync python tools/qualify_intervals.py --resume-from .qualification/provider-paused/report.json --seconds 900 --output .qualification/provider-resumed
$previous = $env:MELDSTORE_WORKLOAD_LIVE
try {
    $env:MELDSTORE_WORKLOAD_LIVE = '1'
    uv run --no-sync pytest tests/qualification/test_live_workload.py -q
} finally {
    $env:MELDSTORE_WORKLOAD_LIVE = $previous
}
uv build --out-dir .qualification/provider-dist
uv run --no-sync python tools/package_smoke.py --dist-dir .qualification/provider-dist
uv run --no-sync python tools/package_smoke.py --dist-dir .qualification/provider-dist --formats --postgres
```
