# Release preparation

[Documentation](README.md) / [Contributor Guide](contributor-guide/README.md)

## Published v0.2.0rc1

The owner approved [v0.2.0rc1](https://github.com/radioflyer28/MeldStore/releases/tag/v0.2.0rc1)
as a GitHub prerelease on December 17, 2026. The tag resolves to
[`2f6f232db94c5a443a839013eb532ad0d85666a3`](https://github.com/radioflyer28/MeldStore/commit/2f6f232db94c5a443a839013eb532ad0d85666a3).
The merge tree matches the clean build commit
`daf957f44ce9a6f847913d7e424919acb23ac0b3`.
All eight [merge checks](https://github.com/radioflyer28/MeldStore/actions/runs/50085275459) passed.

| GitHub asset | Bytes | SHA-256 |
| --- | ---: | --- |
| [meldstore-0.2.0rc1-py3-none-any.whl](https://github.com/radioflyer28/MeldStore/releases/download/v0.2.0rc1/meldstore-0.2.0rc1-py3-none-any.whl) | 96,967 | `7513091a6d2eab3449192f84365a975234d4231544219be53060eda62cd8f5d9` |
| [meldstore-0.2.0rc1.tar.gz](https://github.com/radioflyer28/MeldStore/releases/download/v0.2.0rc1/meldstore-0.2.0rc1.tar.gz) | 505,785 | `69b1e0e7545c4e0825b3df2c6632de78937c87c299ac0d7c55ecd65455d62b09` |

Both public downloads matched the approved artifacts byte for byte.
Fresh uv installs from the wheel URL and downloaded source archive verified
version 0.2.0rc1 and MeldDB revision `4eebe57bcb0e3c64669c32917fd79eef608976ad`.
The [release notes](user-guide/prerelease-0.2.0rc1.md) cover installation,
the format 2 compatibility break and tested scope. Distribution remains
GitHub-only.

## Prepare 0.2.0rc1

For a local rebuild, use the tagged source. Rebuilt artifacts may have different hashes.
Read the [format 2 release notes](user-guide/prerelease-0.2.0rc1.md) before
testing. Use a clean checkout with full Git history, including the release
writer and historical study commits. Follow the [contributor setup](contributor-guide/README.md)
for prerequisites. Use a fresh artifact directory for this version.

```console
uv sync --frozen --all-extras
uv run --no-sync python -m tools.qualification.study_environment
uv run --no-sync pytest -q -rs
uv run --no-sync ruff check .
uv run --no-sync python tools/postgres_lab.py --with-rustfs
uv run --no-sync python tools/s3_lab.py
uv build --out-dir dist/0.2.0rc1
uv run --no-sync python tools/package_smoke.py --dist-dir dist/0.2.0rc1
uv run --no-sync python tools/package_smoke.py --dist-dir dist/0.2.0rc1 --formats --postgres
```

Run the service checks with disposable loopback Docker resources. Record
the source commit, SHA-256 and size of each artifact outside the build
directory. Check both distributions for private files and verify the
MeldDB pin in the installed metadata. Confirm all eight CI jobs pass on
the candidate revision, including Windows and Linux on Python 3.12–3.14.

For future releases, follow the [final checkpoint](#final-release-checkpoint)
and obtain separate publication approval. PyPI requires a separate dependency
distribution decision.

## Previous GitHub release

Publication checkpoint, November 12, 2026: the owner approved and published
[v0.1.0rc3](https://github.com/radioflyer28/MeldStore/releases/tag/v0.1.0rc3)
at commit 5318f1fa05980c3af859115fef7c4a56e21d20ad. The tag and both downloaded
artifacts matched the approved source and hashes. The preparation records below
retain their historical candidate status. No PyPI release was made.

## Historical 0.1.0rc3 candidate closeout (2026-11-12)

The November checkout prepared 0.1.0rc3 with opt-in PostgreSQL metadata,
cutover and whole-store recovery. See [candidate notes](prerelease-0.1.0rc3.md) and
[qualification](postgresql-verification.md). Retain the exact MeldDB Git dependency
and GitHub-only artifact channel. Validate all eight MeldStore CI jobs (including
live PostgreSQL/RustFS), build the versioned wheel/sdist and run clean core and
postgres/all-format installs. The shared OpenSpec store is committed locally only,
as explicitly requested; no remote is configured.

Only after these checks pass and the candidate is merged should the maintainer
request approval to publish tag v0.1.0rc3 and its two artifacts. No approval for an
older candidate authorizes this publication. PyPI and multi-host coordination
remain outside this closeout.

## Historical 0.1.0rc2 checklist

This checklist is for a maintainer preparing MeldStore **0.1.0rc2**. It separates
validated local artifacts from authorization and readiness to publish them.
S09 closes out the existing MVP; it does not add PostgreSQL or distributed
coordination. The latter belong to a future milestone.

## Approved distribution

On September 24, 2026, the owner approved publishing `v0.1.0rc2` as a GitHub
prerelease with wheel and sdist after merging the MeldDB contract adoptions. The
tested MeldDB Git dependency is retained. No PyPI/TestPyPI publication is
authorized. The checklist below remains applicable to future releases.

## Current gates

- S07/S08 were fast-forwarded into `main` at `368ea9a` after fresh regression and
  successful Windows/Linux/RustFS CI for that exact commit.
- This candidate packages the MeldDB runtime/transaction and application-owned-SQL
  contract adoptions recorded in the [release notes](../CHANGELOG.md).
- The owner approved Apache-2.0 for both repositories. MeldStore now pins
  MeldDB `adfc87fb9933412e67a2d4b7de316cd6db552d9c`, which packages its license
  and the adopted public contracts.
- S09 also includes the requested persistent, verified [file export](file-export.md).
  Move semantics remain deferred.
- The 0.1.0rc2 dependency was an exact Git commit. Git is needed for a fresh
  installation; local/URL artifact installation is distinct from index release.
- GitHub tag/prerelease publication is approved for this candidate only.
  Passing CI does not authorize any additional publication.

## Reproduce candidate validation

The `0.1.0rc1` baseline passed 563 tests with 33 expected skips, clean Ruff,
versioned wheel/sdist builds, fresh core/all-format artifact installations, and
all seven Windows/Linux/RustFS CI jobs. See [S09 verification](s09-verification.md).
The `0.1.0rc2` candidate must repeat the commands below after its final source
change and pass all seven CI jobs for its exact commit before publication.

Use a patched SQLite runtime; check the [runtime policy](sqlite.md), not just
the Python version. Run from a clean source checkout. The version-specific
directory keeps previous development artifacts intact.

```console
uv sync --frozen --all-extras
uv run --frozen --all-extras pytest
uv run --frozen --extra test ruff check .
uv build --out-dir dist/0.1.0rc2
uv run --frozen python tools/package_smoke.py --dist-dir dist/0.1.0rc2
uv run --frozen python tools/package_smoke.py --dist-dir dist/0.1.0rc2 --formats
uv run --frozen --all-extras python tools/s3_lab.py
```

The directory must contain exactly the candidate wheel and source distribution,
not a mixture of versions. Smoke tests check the installed version, license
metadata/file, both metadata adapters and all optional formats. They run outside
the checkout. Source distributions include examples; wheels do not. Archive
checks reject private binary inputs, database journals, environment files,
Git internals and local handoffs. These checks complement review of the staged
diff; they are not a general secret scanner.

The RustFS command uses only generated synthetic fixtures, disposable loopback
resources and ephemeral credentials. Never supply private-data flags in CI.
The 100-file S08 reports remain prior operational evidence; packaging-only
changes do not imply a new large-data measurement.

## Resolve dependency distribution before publication

MeldDB licensing is resolved at the exact pinned revision. Fresh candidate
installations check both packages' Apache-2.0 metadata and packaged license files.

For a PyPI release, arrange an approved MeldDB release on the intended index,
replace the direct Git requirement with the tested version requirement, refresh
the lockfile without unrelated upgrades, then repeat fresh installs without
checkout-only dependency overrides. PyPI does not accept direct-URL dependency
declarations; local installers do. See the
[setuptools dependency guidance](https://setuptools.pypa.io/en/latest/userguide/dependency_management.html#direct-url-dependencies).
Do not substitute an unrelated same-named package from an index.

A GitHub-only artifact distribution can retain the tested Git requirement, but
still needs clear installation requirements and
explicit publication approval. The intended channel must be agreed before
claiming release readiness. No dependency source change or package upload is
silently implied by the release-candidate version bump.

## Final release checkpoint

1. Record the exact candidate commit, dependency revision/source and artifact
   filenames; verify the intended install path from fresh environments.
2. Require green Windows/Linux and RustFS CI for the candidate. Keep prior
   qualification scope and remaining limitations explicit in the release notes.
3. Review archive contents and the proposed Git history. Never publish private
   Parquet inputs, real identifiers, source paths, credentials or handoff history.
4. Merge the approved preparation changes without overwriting concurrent work.
5. Ask the owner to approve the version, destination and actual publication.
   Only then tag or publish; verify the published artifacts afterward.

Future candidates remain unreleased until their own verification and publication
approval gates are satisfied. GitHub approval covers only the specified
release and assets. Index publication requires separate approval.
