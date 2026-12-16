# Design

## Context

The development catalog is format 2. The released format 1 writer and the
pre-adoption key study at `38b841e` serve different purposes. The study
executes archived code through the current interpreter and checks the old
provider revision in its own provenance function.

## Goals / Non-Goals

Keep one selected dependency across this checkout's qualification entry
points and preserve the independent historical baseline. Keep the provider
selection out of normal store operations. Leave the publication channel,
application tables and supported deployment boundaries unchanged.

## Decisions

1. Use the exact merge commit for MeldDB PR #4. It includes the connection
   loader fix in PR #3. PR #2 is documentation only. Following a moving
   branch would make workload provenance and artifact installs ambiguous.
2. Use the exact MeldDB Git dependency from the checkout's `pyproject.toml`
   for tooling. Validate a full Git commit and expected repository, then
   compare against installed distribution metadata. Record only safe
   repository and revision fields. Retain the independent pytest fixture's
   imported-module and source checks. An installed package version alone
   cannot distinguish these revisions. Keep this in tooling so installing
   the library does not require access to a source checkout.
3. Run the historical study in an isolated environment prepared from its
   archived lockfile. Prepare dependencies explicitly before offline tests,
   including in CI. Keep the historical guard, archived sources and recorded
   evidence intact. Substituting the current revision or bypassing a check
   would invalidate the comparison. Keep the release writer separate.
4. Verify repeated connections with JSON and JSONB and capture the specific
   Psycopg closure warning. Retain application-owned structural validation.
   MeldDB's managed inspection may succeed when no managed schema exists.
   Relying on it for MeldStore tables would miss damaged catalog structure.
   The shared contract already covers exact provider qualification, caller
   transaction ownership, rollback-only validation and uncertain outcomes.

## Risks / Trade-offs

- A stale lockfile or shadowed checkout can give misleading results. Check
  frozen installs, fresh wheel and sdist environments and negative cases.
- Resuming older intervals can mix dependency versions. Require matching
  provenance and start fresh after a dependency change.
- Smoke runs bound test cost. Report them separately from full-payload trials
  and keep prior format 1 and format 2 measurements tied to their revisions.

## Migration Plan

Change the selected commit, lock and active guards together. Qualify locally
and in CI before adoption. Roll back by reverting the dependency and tooling
together and recreating the frozen environment. No catalog conversion or
payload rewrite is involved.
