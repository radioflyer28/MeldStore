# Verification Evidence

[Documentation](../README.md) / Verification Evidence

Evidence is scoped to its recorded revision, runtime, data size and deployment.
A passing historical report does not qualify changed code or a different backend.
These are validation records, separate from usage guides and proposed plans.

## MVP milestones

| Record | Scope |
| --- | --- |
| [S01](../s01-verification.md) | Schema and relational contracts |
| [S02](../s02-verification.md) | Local file workflow |
| [S03](../s03-verification.md) | Metadata queries, edits and migration |
| [S04](../s04-verification.md) | Lifecycle and recovery |
| [S05](../s05-verification.md) | Format handlers |
| [S06](../s06-verification.md) | Backup, restore and transfer |
| [S06a](../s06a-verification.md) | SQLite runtime and concurrency |
| [S07](../s07-verification.md) | RustFS S3-compatible qualification |
| [S08](../s08-verification.md) | Consumer workloads and release gates |
| [S09](../s09-verification.md) | File export and packaging |

## Provider adoption and PostgreSQL

- [Runtime and transaction adoption](../melddb-runtime-contracts-verification.md).
- [Application-owned SQL adoption](../melddb-application-owned-sql-contract-verification.md).
- [Transaction-scoped bulk SQL adoption](../melddb-transaction-scoped-bulk-sql-verification.md).
- [PostgreSQL provider qualification](../postgresql-provider-verification.md).
- [PostgreSQL deployment qualification](../postgresql-verification.md).

## Workloads and tuning

| Verification record | Associated artifacts |
| --- | --- |
| [Representative payload workload](../representative-workloads-verification.md) | [Report](representative-workloads-2026-11-13.json), [corpus manifest](representative-corpus-2026-11-13.json), [source closeout](representative-source-closeout-2026-11-13.json) |
| [Batched record loading](../batch-find-verification.md) | [Measurements](batch-find-2026-11-14.json), [checks](batch-find-checks-2026-11-14.json) |
| [Interval query qualification](../interval-query-verification.md) | [Full report](interval-full-2026-11-20.json), [verification](interval-full-verification-2026-11-20.json), [aggregates](interval-full-aggregates-2026-11-20.json) |

Interval artifacts also include the [summary](interval-full-summary-2026-11-20.md),
[comparison tables](interval-full-tables-2026-11-20.md),
[initial smoke](interval-smoke-2026-11-16.json),
[checkpoint smoke](interval-checkpoint-smoke-2026-11-18.json),
[review smoke](interval-review-smoke-2026-11-20.json), and
[source closeout](interval-source-closeout-2026-11-20.json).

The representative record explicitly distinguishes the original 20.04 GB result
from the still-pending corrected full-payload qualification. Completed interval
metadata experiments do not close that gap. RustFS results do not qualify AWS,
full-scale Linux or multiple coordinating hosts.

Use the [Contributor Guide](../contributor-guide/README.md) for reproduction
procedures. Preserve historical reports and checksum-bearing JSON bytes.
