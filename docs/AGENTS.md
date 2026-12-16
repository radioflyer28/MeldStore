# MeldStore documentation contributor rules

These rules apply under `docs/`; the root AGENTS.md also directs README and
changelog edits here. Repository-wide rules remain in [AGENTS.md](../AGENTS.md).

## Documentation placement

Use the [documentation index](README.md) as the entry point. Link every new topic
from the appropriate section; leave no standalone document undiscoverable.

| Content | Section |
| --- | --- |
| Installation, tutorials and task-oriented workflows | [User Guide](user-guide/README.md) |
| Public operations, arguments/results, error semantics and guarantees | [API Reference](api-reference/README.md) |
| Development, testing, architecture and release procedures | [Contributor Guide](contributor-guide/README.md) |
| Original plans, evaluations and completed design history | [Historical Plans](history/README.md) |
| Dated test results, benchmarks, artifact hashes and qualification limits | [Verification Evidence](evidence/README.md) |

Place new pages in the matching section directory. Existing topic files may stay
at their established URLs; use the indexes to organize them. If moving a page is
necessary, preserve a useful redirect/link at the old path and repair incoming
links. Keep current roadmap pointers separate from completed delivery history.

## Content rules

- Write current usage against implemented behavior. Label proposals and historical
  milestone status explicitly; neither expands a supported guarantee.
- Keep each detailed contract in one authoritative topic. Indexes link to it;
  they should not grow into competing copies.
- Use uv in installation, example, development and build instructions.
- Keep examples generic and executable, with prerequisites and fresh output
  destinations where required. Describe optional dependencies and backend limits.
- Link with repository-relative Markdown paths and valid heading anchors.
  Published docs must not contain private absolute paths, credentials, real
  identifiers, private datasets or local handoff history.
- Preserve recorded evidence, source revisions and checksum-bearing bytes.
  Add new evidence with its own provenance rather than overwriting a historical
  result. Put current procedures in guides and link to dated proof separately.
- Canonical OpenSpec specs describe observable behavior. Proposals/tasks and their
  archives retain design history; documentation navigation is not a substitute
  for the OpenSpec sync/archive workflow.

## Before finishing

1. Read the edited page as a new user: can they locate prerequisites and take the
   described action without knowledge of the current chat?
2. Verify relative links and heading anchors, navigation reachability, and affected
   example commands. Check that installation instructions match the dependency
   declaration and committed lockfile.
3. When adding packaged docs or changing packaging, check the source distribution
   includes the intended pages. A successful build is not a release qualification.
4. Follow the root test/lint requirements. Report actual checks, skips and limits;
   documentation edits do not retroactively requalify historical test evidence.

## MeldStore-specific boundaries

Keep examples and schemas generic; domain-specific SQL belongs in the separate
consumer fixtures. Distinguish direct SQLite, MeldDB SQLite and opt-in PostgreSQL
metadata from the local/S3 payload backend.

Label RustFS evidence as S3-compatible service qualification, not AWS support.
Keep single-host coordination limits explicit. Metadata-only interval experiments
do not qualify full-payload backup/restore or make that harness resumable.
Use the [evidence index](evidence/README.md) to locate the relevant dated record.

Record user-visible documentation changes under Unreleased in the root changelog,
not under an already published version. Preserve the historical MVP/design scope
while linking users to implemented operation contracts.
