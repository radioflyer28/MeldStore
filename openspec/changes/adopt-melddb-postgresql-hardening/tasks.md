# Tasks

## 1. Protect historical controls

- [x] 1.1 Reproduce the archived study's dependency check and prepare an isolated, frozen test environment from the archived project and lockfile. Document the preparation step and include it in CI without network access from the test itself.
- [x] 1.2 Verify the historical study runs against its original provider, the released writer still produces format 1 controls, and current installs continue to refuse those stores and backups.

## 2. Adopt and verify the provider

- [x] 2.1 Update the exact MeldDB dependency and uv lock to the proposed revision. Check the lock diff for unrelated changes and confirm a frozen all-extras install.
- [x] 2.2 Align package, representative and interval checks with the checkout pin. Test missing and mismatched provider metadata and rejection of incompatible resume evidence.
- [x] 2.3 Validate provider identity before either PostgreSQL lab mode starts services. Test failure before Docker, sanitized errors, accurate passing scope and unsuccessful or interrupted runs. Retain the pytest fixture checks.
- [x] 2.4 Exercise repeated PostgreSQL connections, JSON decoding and absence of the Psycopg closure warning. Confirm MeldStore's own checks still reject damaged application-owned catalog structures.

## 3. Qualify the exact checkout

- [ ] 3.1 Run frozen uv tests and Ruff including direct SQLite and MeldDB SQLite, format 2 key integrity and historical controls. Record skips explicitly.
- [x] 3.2 Run the disposable PostgreSQL 17 and RustFS deployment suite and S3 lab. Verify transaction rollback, interrupted publication, offline cutover, native restore, integrity checks and no-overwrite failures.
- [ ] 3.3 Run bounded synthetic representative smoke and interval pause/resume smoke on the new revision. Verify the recorded provider and clean source provenance.
- [ ] 3.4 Build with uv and smoke-test isolated wheel and sdist installs for core, formats and PostgreSQL, verifying the dependency and installed commit.
- [ ] 3.5 Record scoped evidence and limitations in a new linked verification record, update the unreleased changelog and refresh the provider follow-ups in the implementation plan. Distinguish the released writer from the frozen study in the catalog controls guide and validate the change strictly. Preserve all dated evidence.

## Workflow follow-up

- Sync the reviewed delta into the MeldStore specification before archiving.
- Schedule a separate full format 2 workload trial before making scale claims.
