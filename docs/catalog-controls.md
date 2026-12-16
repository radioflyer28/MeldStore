# Released catalog controls

The format 1 writer is MeldStore v0.1.0rc3 at Git commit
`5318f1fa05980c3af859115fef7c4a56e21d20ad`. Tests use
[the fixture helper](../tools/qualification/catalog_controls.py) to extract
only that revision's Python package from local Git history and import it
in an isolated child process. The child checks its import directory and
catalog version. A missing Git object fails setup. Use a checkout containing
the pinned release commit. CI fetches history for the two jobs that need it.

The release writer uses the test checkout's frozen uv dependencies.
The original release pinned MeldDB at
`01e27441d7512f85663c8a86986429d62a69bff9`. The current test environment
selects the provider from the development checkout. This verifies the old
writer's logical inputs under the current provider. Object names, paths, tokens,
credentials and database bytes can vary.
All catalogs, synthetic payloads and whole-store artifacts are temporary.

| Public ID | Handler | User field `row_id` | Metadata version | Application link numbers |
| --- | --- | ---: | ---: | --- |
| `z-file` | file without an encoding descriptor | 71 | 1 | 1, 3 |
| `a-encoded` | bytes with an empty descriptor | 21 after editing 20 | 2 | 2 |

The old writer checks both payloads, the edit, public ordering and the joined
rows before verifying backup payload bytes. The SQLite test also checks the
physical snapshot and a replay of the portable SQL export. The PostgreSQL 17
test uses disposable RustFS and native archive tools. Its **archive** version
is 2 even though the **catalog** version is 1.

Run from the repository root with the release commit available locally.

```console
uv run --frozen --extra test pytest tests/test_catalog_controls.py
uv run --frozen --extra test --group postgres-test python tools/postgres_lab.py --with-rustfs
```

The controls establish the origin and contents of historical inputs.
They do not promise that a later release can open or restore those inputs.
Keep the historical writer independent of new runtime installers. Format 2
tests require refusal before persistent changes using the same inputs. Leave old locations intact for their matching release.

## Frozen integer key study

The study at `38b841e` checks the provider revision in its archived lockfile.
Fetch the history containing that commit. From the checkout root, populate
the uv cache for your current Python version before running the test suite.

```console
uv run --frozen --extra test python -m tools.qualification.study_environment
uv run --frozen --extra test pytest tests/qualification/test_blob_keys.py
```

Repeat preparation after clearing the uv cache or changing interpreters.
The test creates a disposable environment offline from the archived lock
and runs the original suite with its own MeldDB dependency. A missing cached
dependency fails setup. The release writer above uses the active test environment.

## Adding a future catalog version

1. Record the last released writer commit and dependency pin before changing
   installers. Add the version to `WRITERS`. Keep earlier entries immutable.
2. Reuse the logical expectations and add the version's distinct features.
   For format 2 include both integer and string links, a user field named
   `row_id`, a retired identity and a case with reordered allocations.
3. Generate the catalog and backup in fresh temporary storage. Assert the
   marker, public reads, joins and copied bytes with the released writer.
4. Test the future reader separately according to its support policy. For
   supported upgrades check logical identity through restore and transfer.
   For a break verify refusal and unchanged sources. Never let the new
   installer generate its own historical input.
