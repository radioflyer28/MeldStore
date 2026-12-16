# MeldStore contributor guidance

## Start with the relevant contract

- Inspect Git status before editing; preserve unrelated local changes and untracked files.
- Read [MVP scope](docs/mvp.md) and the [implementation plan](docs/implementation-plan.md)
  before implementing a slice. Earlier slice sections are delivery history;
  current follow-ups are at the end of the plan.
- Use [documentation](docs/README.md), the [API Reference](docs/api-reference/README.md)
  and relevant canonical OpenSpec specs for implemented behavior.
- Before editing documentation, including README and changelog entries, read
  [documentation contributor rules](docs/AGENTS.md).

## Product invariants

- Keep the core generic. Consumer-specific aircraft, sensor, recording, track and
  truth schemas belong in examples/tests, not the library.
- Applications own domain SQL tables and constraints. All relationships use SQL;
  do not rely on MeldDB document/graph APIs or managed physical table names.
- Keep the documented relational schema usable through MeldDB and direct sqlite3.
  PostgreSQL metadata is opt-in and separately qualified.
- Use obstore for local/S3 operations, XXH3-128 for blob integrity, immutable
  payloads, explicit I/O and application-visible transaction boundaries.
- No caching policies or SHA-256 entry fingerprints in this MVP.
- Preserve stable public IDs and SQL foreign-key targets across migrations.
- Keep storage I/O outside long-lived SQL write transactions.

## Project map

| Location | Responsibility |
| --- | --- |
| `src/meldstore/` | Generic public library; exports in `__init__.py`, orchestration in `store.py`. |
| `catalog.py`, `schema.py`, `metadata.py`, `migrations.py`, `query.py` within the package | Metadata contracts, SQL adapters, declarations, queries and evolution. |
| `storage.py`, `s3.py`, `handlers.py`, `encodings.py` within the package | Payload storage and optional serialization. |
| Lifecycle, backup and `postgres_*` modules within the package | Recovery, maintenance and PostgreSQL-specific schema, coordination, archive and transfer mechanics. |
| `tests/` | Regression and failure tests; opt-in provider/deployment tests live under `tests/postgres_provider/`. |
| `examples/` | Generic workflows and separate application-owned SQL fixtures. |
| `tools/` | Packaging checks, service labs and qualification entry points. |
| `tools/qualification/` | Synthetic workloads, measurements, resource ownership and checkpoint support. |
| `docs/` | User, API and contributor navigation; historical plans and evidence. |
| `openspec/specs/`, `openspec/changes/` | Canonical contracts, active proposals/tasks and completed archives. |
| `.qualification/`, `dist/` | Ignored local run artifacts and builds; not source documentation. |

## Storage and deployment boundaries

- S3 participants use one catalog and the same persistent, path-bound coordination
  directory on one host. No distributed leases or marker adoption.
- Keep endpoint/bucket/prefix explicit and use canonical obstore configuration
  keys. Keep credentials out of catalogs, identity markers and transfer results.
- Preserve create-only multipart-copy publication, zero-byte conditional PUT and
  explicit recovery. Incomplete multipart uploads require external list/abort cleanup.
- Offline transfer requires fresh destinations, verified payloads before catalog
  publication and preserved IDs/source. Never perform automatic cutover.
- Real Docker-local RustFS or Garage qualification is authorized for the S07
  acceptance scope. Tests use explicitly designated disposable buckets/prefixes,
  loopback services and ephemeral credentials. AWS remains separately unqualified.
- Before storage/recovery changes, read the [S3 guide](docs/s3.md) and relevant
  [verification record](docs/evidence/README.md). PostgreSQL deployment limits are
  recorded in [PostgreSQL qualification](docs/postgresql-verification.md).

## Cross-repository changes

MeldStore owns blob lifecycle, handlers, application SQL layout and exact MeldDB
revision qualification. MeldDB owns provider SQL, runtime and transaction behavior.
Keep the dependency pin exact; a pin update requires consumer conformance evidence.

For changed guarantees consumed across repositories, inspect the configured
`meld-platform` workset and referenced `meld-platform-specs` store. Coordinate
shared contract changes with provider fixes and consumer adoption. Unchanged
repository responsibilities do not imply an unchanged API/failure contract.
Navigation-only documentation changes need no new shared behavior spec.

Keep the shared store local-only unless the user changes that publishing decision.
Follow the relevant OpenSpec workflow; syncing approved delta requirements into
canonical specs and archiving completed change history are distinct operations.

## Tooling and completion

Use uv for dependency management, commands and builds. Preserve the committed
lockfile unless dependency changes are in scope.

```console
uv sync --frozen --extra test
uv run --frozen --extra test python -m tools.qualification.study_environment
uv run --extra test pytest
uv run --extra test ruff check .
```

Run tests and lint before claiming a change is complete. Use frozen resolution
when needed to retain the existing lockfile. Test package build/install when
packaging changes; use `uv build` and the
[Contributor Guide](docs/contributor-guide/README.md) for applicable smoke checks.

Report optional/live skips and qualification gaps. Unit or scaffold checks do not
establish payload integrity, recovery or deployment guarantees. Before a long run,
read its harness guide, declare finite budgets and record its actual resume
capabilities; interval checkpoints do not make the full-payload harness resumable.

Preserve evidence/provenance and clean up only run-owned resources. Never commit
private Parquet inputs, generated/derived payloads, private paths, real IDs,
credentials or local handoff history. Public CI uses generated synthetic data.
MeldStore is Apache-2.0; dependencies retain their licenses. Dependency distribution
remains a separate release gate. Building or qualifying artifacts does not authorize
package publication or dependency relicensing.
