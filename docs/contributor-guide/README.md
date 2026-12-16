# Contributor Guide

[Documentation](../README.md) / Contributor Guide

For contributors changing MeldStore or its documentation. Read
[contributor rules](../../AGENTS.md), the [MVP scope](../mvp.md) and the
[implementation plan](../implementation-plan.md) before implementing a slice.
Keep the core generic, application relationships SQL-owned and payload I/O
outside long-lived SQL write transactions.

## Set up and validate

Use uv, Git, Python 3.12+ and a qualified SQLite runtime.
From the checkout:

```console
uv sync --frozen --extra test
uv run --frozen --extra test python -m tools.qualification.study_environment
uv run --extra test pytest
uv run --extra test ruff check .
```

For all optional handlers and packaging checks when relevant:

```console
uv run --all-extras pytest
uv build
uv run python tools/package_smoke.py
uv run python tools/package_smoke.py --formats
```

Report skipped tests and deployment gaps. A unit suite does not replace live
storage, recovery or artifact-installation qualification. Follow
[release procedures](../release.md) for artifact checks; dated candidate sections
retain their historical context. Building artifacts is separate from publishing.

## Live qualification and performance

- [S3 guide](../s3.md) and [S07 evidence](../s07-verification.md):
  explicit disposable loopback services and owned storage only.
- [PostgreSQL deployment evidence](../postgresql-verification.md) and
  [provider qualification](../postgresql-provider-verification.md):
  preserve the exact MeldDB pin and backend-specific limits.
- [Representative workload harness](../representative-workloads.md):
  generated payloads, resource budgets, complete operations and cleanup.
- [Interval experiment harness](../interval-query-tuning.md):
  metadata-only treatments with explicit checkpoint/recovery rules.
- [Measured interval guidance](../interval-query-results.md):
  application index tradeoffs, not library-wide tuning defaults.

Do not treat interval checkpoints as resumability for the full-payload harness.
Never commit generated Parquet, private inputs, credentials, local handoffs or
control files. Publish reviewed synthetic summaries with their provenance under
[Verification Evidence](../evidence/README.md).

## Contracts and documentation

Use the [canonical OpenSpec specs](../../openspec/specs/) for implemented contracts
and the [archive](../../openspec/changes/archive/) for completed change history.
Coordinate provider changes through the configured meld-platform workset/shared
store; MeldDB owns provider behavior, while MeldStore owns adoption and exact-pin
qualification. This documentation reorganization changes neither responsibility.

Follow the [scoped documentation rules](../AGENTS.md) for page placement,
navigation, examples, evidence preservation and completion checks. They also
apply to the root README and changelog. Use the [documentation index](../README.md)
as the reader's entry point and preserve existing topic URLs.

The [implementation-plan follow-ups](../implementation-plan.md#representative-postgresql-workloads-and-next-steps)
are the current roadmap entry point; earlier slice sections are delivery history.

## Catalog compatibility

Use [historical controls](../catalog-controls.md) to test rejection of format 1.
See the [format 2 evidence](../format-2-verification.md) for current coverage.
