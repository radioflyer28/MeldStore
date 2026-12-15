# Blob key study

See the [measured results and recommendation](evidence/blob-keys-2026-12-15.md)
for the completed three-round comparison. The [released catalog controls](catalog-controls.md)
exercise historical stores and backups separately from this metadata study.

This development runner uses disposable SQL metadata only. No catalog created
by the study contains usable payloads. A uses the format-1 installer. B and C
use separate test DDL with a generated integer in the registry, object links
and metadata joins. The public text ID and the metadata table's primary key
stay unique. An extra unique metadata integer and a composite foreign key
bind both identifiers to the same schema and version. The fixture retains a
user field named `row_id`. Only C changes the application reference to integer.

A round covers direct SQLite, MeldDB SQLite and MeldDB PostgreSQL 17, short
caller IDs and deterministic UUIDv4 hex IDs, and all three layouts. A fixed
seed shuffles the groups and rotates A/B/C order across rounds. Each treatment
uses fresh relationship and catalog fixtures.

| Profile | Blobs / links | Separate catalog | Rounds | Warm-up / timed reads |
| --- | --- | --- | --- | --- |
| smoke | 4 / 2,000 | 300 | 1 | 1 / 3 |
| full | 100 / 300,000 | 10,000 | 3 | 5 / 40 |

Full means 54 treatments. Adapter subsets are custom. Publication and link
inserts commit in batches of at most 1,000 rows. The single loopback PostgreSQL
17 service has a 2 GiB limit. Preserve 2 GB free on host and service storage.
The runner checks a 4 GB client memory limit and a finite session deadline.
The timed model uses a single read snapshot, ordered selection and joined
record assembly in chunks of 256. It returns public text IDs and metadata
with a public ID tie breaker. A separate format-1 control checks actual
`Store.stat()`, `Store.find()` and cursors against the generated records.
Experimental timings cover SQL and record assembly only. Store admission,
payload lifecycle I/O and production API timing remain separate.

## Compatibility checks

Small copies exercise implicit, explicit and schema-table SQL dependencies,
retirement, guarded writes, transaction failure and reopen. The probe inventories
the fixture's original DDL because PostgreSQL resolves shorthand at creation.
It refuses bare references before explicitly rewriting them on a disposable copy.
SQLite catalog snapshots and PostgreSQL 17 custom dumps are restored to empty
databases. A separate logical copy rebinds each link by public ID, in a different
allocation order, and verifies every dependent row and next allocation.
This proves only the listed fixture conversions. Arbitrary application SQL,
whole-store backups, payload recovery and production cutover require separate
qualification. Physical integer values can change across logical transfers.

## Measurements

Each commit includes key lookup, insertion and constraints. Generation of input
values is outside the timer. Record assembly and public ID ordering are timed.
A separate successful batch is deliberately rolled back and excluded from the
committed rates. Every timed read is checked after timing. Both fixtures are
analyzed. The application covering index is fixed at start time, end time,
configuration and blob reference. The four strict-overlap windows and six
boundary checks match the interval study. Every link is reconciled by public ID.
SQLite allocation uses page counts, plus dbstat where available, with separate
WAL bytes. PostgreSQL uses database size and per-relation sizes. Its shared WAL
cannot be attributed to one database.

## Frozen study baseline

The historical implementation is commit `38b841eaa6b1b70799c471e324285f90c8b4b2bd`.
Use a clean, separate checkout at that revision for A/B/C measurements and
its own frozen uv environment. The A installer and the DDL used to build
B and C come from that checkout. Check `git rev-parse HEAD` before running
the smoke commands below. Use a new output directory. For offline verification
of the full report, pass the path to `report.json` in the evidence directory
of the checkout that contains the published results. Keep `summary.json`
beside it. The evidence was committed after the measured code.

The development runner checks the installer and persisted marker so a new
catalog format cannot silently replace the baseline. After the format break,
run historical fixture tests from the measured checkout too. A new comparison
of production format 2 needs its own results and provenance.

## Run and verify

Run from the repository root with uv and Docker. Each output must be new.
The following smoke example tests a clean pause and resume.

```console
uv run --frozen --extra test --group postgres-test python -m tools.qualify_blob_keys --profile smoke --output .qualification/keys-smoke-a --pause-after 3
uv run --frozen --extra test --group postgres-test python -m tools.qualify_blob_keys --profile smoke --resume-from .qualification/keys-smoke-a/report.json --output .qualification/keys-smoke-b
uv run --frozen --extra test --group postgres-test python -m tools.qualify_blob_keys --verify .qualification/keys-smoke-b/report.json
uv run --frozen --extra test --group postgres-test python -m tools.qualify_blob_keys --profile full --seconds 21600 --output .qualification/keys-full
```

Default session budget is 1,800 seconds, maximum 21,600. Checks run between
operations. In-flight statements or cleanup can outlast a deadline. The
service has a one-minute statement timeout and a free-space check. On Windows,
`--keep-awake` can hold idle sleep. Lid closure can still interrupt the run.

To stop, create an empty `PAUSE` in the current output directory. The session
checkpoints each treatment and pauses after the next complete A/B/C group.
Wait for `paused` and a clean exit. Supply the original profile, adapter list
and unchanged source environment with `--resume-from` and a new output path.
Only a verified clean pause can resume. Interruption, failed cleanup, changes
to sources, runtime or service, and digest mismatches preclude reuse. Preserve
failed output and restart from scratch. Use only reports from trusted runs.
A digest detects accidental changes and cannot prove authorship.

The report includes settings, plans, raw seconds, public SQL call counts,
sample counts and checksums of the input and expected output. The summary
retains per-round absolute values, median paired ratios and extrema. Compare
B/A for internal changes, C/B for application changes and C/A for total cost.
Lower latency and bytes are favorable. Higher committed rows per second are
favorable. A range spanning 1 or movement similar to B versus C in the
catalog-only fixture warrants a fresh run before making a recommendation.
The benchmark is single-client and warm. No score changes a production default.
