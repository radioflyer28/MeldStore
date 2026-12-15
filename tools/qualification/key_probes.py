"""Small correctness cases on owned databases, separate from all timed work."""

from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from meldstore import (
    Catalog,
    ConstraintError,
    SchemaConflictError,
    TransactionError,
    ValidationError,
)
from meldstore.schema import identifier
from tools.qualification.key_fixture import (
    INTERNAL,
    SCHEMA,
    TABLE,
    Layout,
    identities,
    order,
    record,
    require,
    verify_pages,
)


@contextmanager
def rejected(error=ConstraintError):
    try:
        yield
    except error:
        return
    raise AssertionError(f"Expected {error.__name__}")


@contextmanager
def database(root, service, adapter):
    if adapter == "postgres":
        with service.database() as dsn:
            yield dsn
    else:
        with TemporaryDirectory(dir=root, prefix="key-") as folder:
            yield Path(folder) / "study.db"


def connect(adapter, target):
    if adapter == "postgres":
        return Catalog.connect_postgres(target)
    return Catalog(target, adapter=adapter, maintenance=True)


def retire(model, tx, public):
    b = model.b
    key = model.mapping(tx, [public])[public]
    tx.sql(
        f"""INSERT INTO ms_retired SELECT m.id,o.token,m.schema_name,m.schema_version,m.version
        FROM {TABLE} m JOIN ms_objects o ON o.blob_id=m.{model.meta} WHERE m.id={b}""",
        (public,),
    )
    tx.sql(
        f"""INSERT INTO ms_gc(storage_id,object_key,token,blob_id,reason)
        SELECT p.storage_id,p.object_key,p.token,r.blob_id,'retired'
        FROM ms_retired r JOIN ms_prepared p ON p.token=r.token WHERE r.blob_id={b}""",
        (public,),
    )
    tx.sql(f"UPDATE ms_blobs SET state='pending_delete' WHERE id={b}", (public,))
    tx.sql(f"DELETE FROM {TABLE} WHERE id={b}", (public,))
    tx.sql(f"DELETE FROM ms_objects WHERE blob_id={b}", (key,))
    tx.sql(f"DELETE FROM ms_blobs WHERE id={b}", (public,))


def replay(model, proposed):
    found = model.read(point=proposed["id"])
    require(found == [proposed], "Public ID conflicts with prior publication")
    return found[0]


def checks(model, public):
    db, b = model.db, model.b
    with rejected():
        db.sql(f"UPDATE ms_blobs SET id='altered' WHERE id={b}", (public,))
    with rejected():
        db.sql(f"UPDATE {TABLE} SET schema_version=2,version=version+1 WHERE id={b}", (public,))
    with rejected():
        db.sql(
            f"INSERT INTO ms_blobs(id,schema_name,schema_version) VALUES({b},'keys',1)", (public,)
        )
    with rejected():
        db.sql("INSERT INTO ms_blobs(id,schema_name,schema_version) VALUES('gone','keys',1)")
    with rejected():
        with db.transaction() as tx:
            retire(model, tx, public)
    if model.layout != "A":
        with rejected():
            value = "DEFAULT" if model.pg else "row_id+10000"
            db.sql(f"UPDATE ms_blobs SET row_id={value} WHERE id={b}", (public,))
        with rejected():
            with db.transaction() as tx:
                tx.sql(
                    "INSERT INTO ms_blobs(id,schema_name,schema_version) VALUES('wrong','keys',1)"
                )
                wrong = model.mapping(tx, ["wrong"])["wrong"]
                tx.sql(
                    f"UPDATE {TABLE} SET {INTERNAL}={b},version=version+1 WHERE id={b}",
                    (wrong, public),
                )
        with rejected(SchemaConflictError):
            db.install_schema(SCHEMA)


def references(shorthand=False):
    # Keep source DDL. PostgreSQL normalizes an omitted target to its PK.
    return [
        ("app_explicit", "ms_blobs(id)"),
        ("app_note", TABLE + "(id)"),
        ("app_short", "ms_blobs" if shorthand else "ms_blobs(id)"),
    ]


def incoming(model, public, *, shorthand=False):
    with model.db.transaction() as tx:
        for name, target in references(shorthand):
            tx.sql(f"CREATE TABLE {name}(ref TEXT REFERENCES {target} ON DELETE RESTRICT)")
            tx.sql(f"INSERT INTO {name} VALUES({model.b})", (public,))


def inventory(model, source_ddl):
    found = {}
    for name, target in source_ddl:
        if model.pg:
            rows = model.db.sql(
                """SELECT p.relname AS parent,a.attname AS col
                FROM pg_constraint c JOIN pg_class p ON p.oid=c.confrelid
                JOIN pg_attribute a ON a.attrelid=p.oid AND a.attnum=c.confkey[1]
                WHERE c.conrelid=%s::regclass AND c.contype='f'""",
                (name,),
                write=False,
            )
        else:
            rows = model.db.sql(
                'SELECT "table" AS parent,"to" AS col FROM pragma_foreign_key_list(?)',
                (name,),
                write=False,
            )
        require(len(rows) == 1 and rows[0]["parent"] == target.split("(")[0], "Missing incoming FK")
        if "(" not in target or rows[0]["col"] is None:
            raise ValueError("Explicit application FK rewrite required")
        require(rows[0]["col"] == "id", "Wrong target")
        found[name] = target
    return found


def logical(model):
    db = model.db

    def rows(sql):
        return db.sql(sql, write=False)

    return dict(
        blobs=model.read(limit=1000),
        links=rows(f"""SELECT a.id,b.id AS blob_id,a.config_id,a.start_time,a.end_time
            FROM app_intervals a LEFT JOIN ms_blobs b ON b.{model.app}=a.blob_id ORDER BY a.id"""),
        refs={name: rows(f"SELECT ref FROM {name} ORDER BY ref") for name, _ in references()},
        descriptors=rows("SELECT * FROM ms_prepared ORDER BY token"),
        retired=rows("SELECT * FROM ms_retired ORDER BY blob_id"),
        cleanup=rows("SELECT * FROM ms_gc ORDER BY object_key"),
        configs=rows("SELECT * FROM app_configs ORDER BY id"),
    )


def sequence(model):
    return model.db.sql(f"SELECT id,{model.key} AS k FROM ms_blobs ORDER BY id", write=False)


def probe_source(model):
    db, b = model.db, model.b
    model.install()
    ids = identities(4, "uuid")
    records = [record(i, ids[i]) for i in order(4)]
    public = records[0]["id"]
    for bad in ("", "a" * 129, "bad\x00key"):
        with rejected(ValidationError):
            identifier(bad)
    with db.transaction() as tx:
        model.publish(tx, records)
        model.insert_links(
            tx, [(i, row["id"], "config-1", "a", "b") for i, row in enumerate(records)]
        )
    verify_pages(model, records)
    require(replay(model, records[0]) == records[0], "Replay changed the record")
    with rejected(ValueError):
        replay(model, dict(records[0], token="different"))
    if model.pg and model.layout != "A":
        with rejected(InterruptedError):
            with db.transaction() as tx:
                model.publish(tx, [record(41, "unused")])
                skipped = model.mapping(tx, ["unused"])["unused"]
                raise InterruptedError

    incoming(model, public, shorthand=model.layout == "A")
    if model.layout == "A":
        with rejected(ValueError):
            inventory(model, references(True))
        # Explicitly rewrite the application-owned dependency on this disposable copy.
        with db.transaction() as tx:
            tx.sql("CREATE TABLE replacement(ref TEXT REFERENCES ms_blobs(id) ON DELETE RESTRICT)")
            tx.sql("INSERT INTO replacement SELECT ref FROM app_short")
            tx.sql("DROP TABLE app_short")
            tx.sql("ALTER TABLE replacement RENAME TO app_short")
    inventory(model, references())
    with db.transaction() as tx:
        model.publish(tx, [record(10, "gone")])
        old = model.mapping(tx, ["gone"])["gone"]
        retire(model, tx, "gone")
    with db.transaction() as tx:
        model.publish(tx, [record(11, "after-delete")])
        new = model.mapping(tx, ["after-delete"])["after-delete"]
    if model.layout != "A" and model.pg:
        require(old > skipped and new > old, "Generator failed to advance after rollback")
    if model.layout != "A" and not model.pg:
        require(new == old, "Expected SQLite rowid reuse")
    require(not model.read(point="gone"), "Retired ID resurrected")
    checks(model, public)
    edit = f"UPDATE {TABLE} SET version=version+1 WHERE id={b} AND version=1 RETURNING version"
    require(
        db.sql(edit, (public,)) == [{"version": 2}] and not db.sql(edit, (public,)), "Stale edit"
    )
    state = logical(model)
    with rejected(TransactionError):
        with db.transaction() as tx:
            model.publish(tx, [record(12, "rollback")])
            key = model.mapping(tx, ["rollback"])["rollback"] if model.layout == "C" else "rollback"
            try:
                tx.sql_many(
                    f"INSERT INTO app_intervals VALUES({model.slots(5)})",
                    [(21, key, "config-0", "a", "b"), (22, key, "missing-config", "a", "b")],
                )
            except ConstraintError:
                pass
    return state


def check_map(pairs, expected):
    require(
        len(pairs) == len(expected) == len(set(k for _, k in pairs)) and dict(pairs) == expected,
        "Unresolved public identity mapping",
    )


def convert(state, model, *, interrupt=False):
    db, b = model.db, model.b
    occupied = (
        "SELECT 1 FROM pg_tables WHERE schemaname=current_schema()"
        if model.pg
        else "SELECT 1 FROM sqlite_master WHERE type='table'"
    )
    require(not db.sql(occupied, write=False), "Occupied destination")
    model.install()
    records = sorted(state["blobs"], key=lambda r: r["id"], reverse=True)
    with db.transaction() as tx:
        model.publish(tx, records)
        if interrupt:
            raise InterruptedError("Simulated interrupted conversion")
        ids = [r["id"] for r in records]
        keys = model.mapping(tx, ids)
        check_map(
            list(keys.items()),
            {r["id"]: r["k"] for r in tx.sql(f"SELECT id,{model.key} AS k FROM ms_blobs")},
        )
        for r in records:
            for _ in range(1, r["version"]):
                tx.sql(f"UPDATE {TABLE} SET version=version+1 WHERE id={b}", (r["id"],))
        for table in ("ms_prepared", "ms_retired", "ms_gc"):
            source = {"ms_prepared": "descriptors", "ms_retired": "retired", "ms_gc": "cleanup"}[
                table
            ]
            for row in state[source]:
                if table == "ms_prepared" and row["token"] in {r["token"] for r in records}:
                    continue
                tx.sql(f"INSERT INTO {table} VALUES({model.slots(len(row))})", tuple(row.values()))
        model.insert_links(tx, [tuple(r.values()) for r in state["links"]])
    incoming(model, state["refs"]["app_explicit"][0]["ref"])
    inventory(model, references())
    require(logical(model) == state, "Remapped state differs")


def verify_target(model, state):
    require(logical(model) == state, "Copied records or relationships differ")
    public = state["refs"]["app_explicit"][0]["ref"]
    inventory(model, references())
    checks(model, public)
    with model.db.transaction() as tx:
        before = {r["key"] for r in tx.sql(f"SELECT {model.key} AS key FROM ms_blobs")}
        model.publish(tx, [record(50, "next")])
        require(model.mapping(tx, ["next"])["next"] not in before, "Generator collision")
    require(model.read(point="next") == [record(50, "next")], "New insertion differs")


def probe(root, service, adapter, layout):
    with database(root, service, adapter) as source:
        with connect(adapter, source) as db:
            state = probe_source(Layout(db, layout))
        with connect(adapter, source) as db:
            model = Layout(db, layout)
            require(logical(model) == state, "Caught error committed partial state")
            original = sequence(model)
            with database(root, service, adapter) as restored:
                if model.pg:
                    with TemporaryDirectory(dir=root) as folder:
                        dump = Path(folder) / "catalog.dump"
                        with db.transaction(write=False) as tx:
                            snapshot = tx.sql("SELECT pg_export_snapshot() AS snapshot")[0][
                                "snapshot"
                            ]
                            service.tools(source).dump(dump, snapshot)
                        service.tools(restored).restore(dump)
                else:
                    db.snapshot(restored)
                with connect(adapter, restored) as target:
                    clone = Layout(target, layout)
                    require(sequence(clone) == original, "Physical mapping changed on restore")
                    verify_target(clone, state)
            targets = [(adapter, "B"), (adapter, "C")] if layout == "A" else []
            if service and not model.pg:
                targets.append(("postgres", layout))
            for backend, variant in targets:
                with database(root, service, backend) as dest, connect(backend, dest) as target:
                    other = Layout(target, variant)
                    convert(state, other)
                    if variant != "A" and layout != "A":
                        require(
                            sequence(other) != original, "Transfer did not exercise reallocation"
                        )
                    with rejected(ValueError):
                        convert(state, other)
                    verify_target(other, state)
            with database(root, service, adapter) as dest, connect(adapter, dest) as target:
                with rejected(InterruptedError):
                    convert(state, Layout(target, layout), interrupt=True)
                require(
                    not target.sql("SELECT id FROM ms_blobs"), "Interrupted copy published rows"
                )
            require(logical(model) == state and sequence(model) == original, "Source changed")
    return {
        "adapter": adapter,
        "layout": layout,
        "reopen": True,
        "restore": True,
        "interruption": True,
        "conversions": [list(t) for t in targets],
    }
