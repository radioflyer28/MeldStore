"""Synthetic SQL-only controls and experimental layouts. Never open user catalogs."""

import random
from dataclasses import dataclass, replace
from itertools import batched, product
from uuid import UUID

from meldstore import BlobSchema, Integer, Text, encodings, installation, lifecycle, payload_catalog
from meldstore import postgres_extensions as ext
from meldstore import postgres_schema as pg
from meldstore.schema import identifier
from tools.qualification import interval_fixture as intervals
from tools.qualification.fixture import DDL

SCHEMA = BlobSchema(
    "keys", {"label": Text(required=True), "row_id": Integer(required=True)}, handlers=("file",)
)
TABLE = SCHEMA.table_name
# Deliberate user field named row_id. Use a separate, verified free name for the FK.
INTERNAL = "_study_blob_ref"
ADAPTERS = ("sqlite", "melddb", "postgres")
LAYOUTS = ("A", "B", "C")
POPULATIONS = ("short", "uuid")
SEED = 271828
BATCH = 1000


@dataclass(frozen=True)
class Profile:
    blobs: int
    links: int
    catalog: int
    rounds: int
    warmup: int
    samples: int


PROFILES = {"smoke": Profile(4, 2000, 300, 1, 1, 3), "full": Profile(100, 300000, 10000, 3, 5, 40)}


def schedule(profile, adapters=ADAPTERS):
    rng = random.Random(SEED)
    pairs = list(product(adapters, POPULATIONS))
    offsets = {p: i % 3 for i, p in enumerate(rng.sample(pairs, len(pairs)))}
    result = []
    for r in range(profile.rounds):
        rng.shuffle(pairs)
        for pair in pairs:
            start = (offsets[pair] + r) % 3
            for layout in LAYOUTS[start:] + LAYOUTS[:start]:
                result.append(dict(adapter=pair[0], population=pair[1], layout=layout, round=r + 1))
    return result


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def identities(count, population):
    rng = random.Random(SEED)
    require(population in POPULATIONS, "Unexpected ID population")
    ids = [
        identifier(
            f"find-{i:04d}"
            if population == "short"
            else UUID(int=rng.getrandbits(128), version=4).hex
        )
        for i in range(count)
    ]
    require(len(set(ids)) == count, "Duplicate fixture ID")
    return ids


def order(count):
    result = list(range(count))
    random.Random(SEED + count).shuffle(result)
    return result


def record(i, public):
    return dict(
        id=public,
        schema_name=SCHEMA.name,
        schema_version=1,
        version=1,
        state="ready",
        token=f"token-{i}",
        storage_id="synthetic",
        object_key=f"objects/{i}",
        byte_size=0,
        digest="0" * 32,
        hash_algorithm="xxh3_128",
        handler_id="file",
        handler_version=1,
        metadata={"label": f"group-{i % 3}", "row_id": i},
    )


def fixture(profile, ids):
    sample = replace(
        intervals.PROFILES["smoke"], name="custom", files=len(ids), relationships=profile.links
    )
    manifest = intervals.manifest(sample)
    for item, public in zip(manifest["files"], ids, strict=True):
        item["id"] = public
    return sample, manifest


def candidate(sql, postgres):
    """Adapt only known fixture DDL. Drift is detected by installer and integrity probes."""
    text = pg.TEXT if postgres else "TEXT"
    integer = "BIGINT" if postgres else "INTEGER"
    pk = "BIGINT GENERATED ALWAYS AS IDENTITY" if postgres else "INTEGER"
    if sql.startswith(('CREATE TABLE "ms_blobs"', "CREATE TABLE ms_blobs ")):
        sql = sql.replace(
            f"id {text} NOT NULL PRIMARY KEY", f"row_id {pk} PRIMARY KEY, id {text} NOT NULL UNIQUE"
        )
        sql = sql.replace("UNIQUE(id,", "UNIQUE(row_id,id,").replace(
            "UNIQUE (id,", "UNIQUE (row_id,id,"
        )
    if sql.startswith(f'CREATE TABLE "{TABLE}"'):
        sql = sql.replace("(", f"({INTERNAL} {integer} NOT NULL UNIQUE, ", 1)
        sql = (
            sql.replace('FOREIGN KEY ("id",', f'FOREIGN KEY ({INTERNAL},"id",')
            .replace("FOREIGN KEY(id,", f"FOREIGN KEY({INTERNAL},id,")
            .replace("REFERENCES ms_blobs(id,", "REFERENCES ms_blobs(row_id,id,")
        )
    if sql.startswith(('CREATE TABLE "ms_objects"', "CREATE TABLE ms_objects ")):
        sql = sql.replace(
            f"blob_id {text} NOT NULL PRIMARY KEY REFERENCES ms_blobs(id)",
            f"blob_id {integer} NOT NULL PRIMARY KEY REFERENCES ms_blobs(row_id)",
        )
    sql = (
        sql.replace("o.blob_id=NEW.id", "o.blob_id=NEW.row_id")
        .replace("m.id=NEW.id", f"m.{INTERNAL}=NEW.row_id")
        .replace(
            "blob_id=OLD.blob_id AND token=OLD.token",
            "blob_id=(SELECT id FROM ms_blobs WHERE row_id=OLD.blob_id) AND token=OLD.token",
        )
    )
    if "ms_blob_identity" in sql:
        sql = sql.replace("NEW.id IS", "NEW.row_id IS DISTINCT FROM OLD.row_id OR NEW.id IS")
    return sql


def experimental(tx, postgres):
    require(INTERNAL not in SCHEMA.fields, "Fixture field collision")
    if postgres:
        for group in (
            pg.CORE,
            pg.schema_objects(SCHEMA),
            ext.PAYLOAD,
            ext.publication_guard(SCHEMA),
            ext.ENCODING,
            ext.LIFECYCLE,
            ext.retirement_guard(SCHEMA),
        ):
            pg.create(tx, [replace(obj, sql=candidate(obj.sql, True)) for obj in group])
    else:
        for group in (
            installation.CORE,
            installation._schema_objects(SCHEMA),
            payload_catalog.DDL,
            dict([payload_catalog.guard(SCHEMA)]),
            encodings.DDL,
            lifecycle.DDL,
            dict([lifecycle.schema_guard(SCHEMA)]),
        ):
            for sql in group.values():
                tx.sql(candidate(sql, False))
    b = "%s" if postgres else "?"
    tx.sql("INSERT INTO ms_format VALUES(1,1)")
    tx.sql(f"INSERT INTO ms_schemas VALUES({b},1,{b},{b})", (SCHEMA.name, TABLE, SCHEMA.definition))
    for name in ("payload", "encoding", "lifecycle"):
        tx.sql(f"INSERT INTO ms_{name}_format VALUES(1)")
    tx.sql(f"INSERT INTO ms_payload_schemas VALUES({b},1)", (SCHEMA.name,))
    tx.sql(f"INSERT INTO ms_lifecycle_schemas VALUES({b})", (SCHEMA.name,))


class Layout:
    def __init__(self, catalog, layout):
        require(layout in LAYOUTS, "Unknown layout")
        self.db = catalog
        self.layout = layout
        self.pg = catalog.adapter == "postgres"
        self.b = "%s" if self.pg else "?"
        self.key = "id" if layout == "A" else "row_id"
        self.meta = "id" if layout == "A" else INTERNAL
        self.app = "row_id" if layout == "C" else "id"

    def slots(self, n):
        return ",".join([self.b] * n)

    def install(self, links=True):
        require(
            installation.FORMAT_VERSION == 1,
            "Historical A/B/C study requires format 1. Run at the revision in docs/blob-key-study.md",
        )
        with self.db.transaction() as tx:
            if self.layout == "A":
                self.db.install_schema(SCHEMA, tx=tx)
                payload_catalog.install(SCHEMA, tx)
                encodings.install(tx)
                lifecycle.install(tx)
                lifecycle.install_schema(SCHEMA, tx)
            else:
                experimental(tx, self.pg)
            require(
                tx.sql("SELECT singleton,version FROM ms_format") == [{"singleton": 1, "version": 1}],
                "Historical fixture did not install the format 1 marker",
            )
            if links:
                tx.sql(DDL[0])
                sql = DDL[1].replace("ms_blobs(id)", f"ms_blobs({self.app})")
                if self.layout == "C":
                    sql = sql.replace(
                        "blob_id TEXT", "blob_id BIGINT" if self.pg else "blob_id INTEGER"
                    )
                tx.sql(sql)
                tx.sql(intervals.ddl("covering-start")[0])
                tx.sql_many(
                    f"INSERT INTO app_configs VALUES({self.slots(2)})",
                    [(f"config-{i}", f"configuration {i}") for i in range(3)],
                )

    def mapping(self, tx, ids):
        result = {}
        for chunk in batched(ids, 256):
            rows = tx.sql(
                f"SELECT id,{self.key} AS k FROM ms_blobs WHERE id IN ({self.slots(len(chunk))})",
                chunk,
            )
            result.update((row["id"], row["k"]) for row in rows)
        require(
            set(result) == set(ids) and len(set(result.values())) == len(ids), "Invalid ID mapping"
        )
        return result

    def publish(self, tx, records):
        tx.sql_many(
            f"INSERT INTO ms_prepared VALUES({self.slots(10)})",
            (
                (
                    r["token"],
                    r["storage_id"],
                    r["object_key"],
                    r["byte_size"],
                    r["digest"],
                    r["hash_algorithm"],
                    r["handler_id"],
                    r["handler_version"],
                    r["schema_name"],
                    r["schema_version"],
                )
                for r in records
            ),
        )
        ids = [r["id"] for r in records]
        tx.sql_many(
            f"INSERT INTO ms_blobs(id,schema_name,schema_version) VALUES({self.b},'keys',1)",
            ((i,) for i in ids),
        )
        keys = self.mapping(tx, ids) if self.layout != "A" else dict(zip(ids, ids))
        extra = "" if self.layout == "A" else f",{INTERNAL}"
        tx.sql_many(
            f"INSERT INTO {TABLE}(id,label,row_id{extra}) VALUES({self.slots(3 + bool(extra))})",
            (
                (
                    r["id"],
                    r["metadata"]["label"],
                    r["metadata"]["row_id"],
                    *((keys[r["id"]],) if extra else ()),
                )
                for r in records
            ),
        )
        tx.sql_many(
            f"INSERT INTO ms_objects VALUES({self.slots(2)})",
            ((keys[r["id"]], r["token"]) for r in records),
        )
        tx.sql("UPDATE ms_blobs SET state='ready' WHERE state='publishing'")

    def insert_links(self, tx, rows):
        if self.layout == "C":
            keys = self.mapping(tx, sorted({r[1] for r in rows}))
            rows = ((i, keys[public], config, start, end) for i, public, config, start, end in rows)
        tx.sql_many(f"INSERT INTO app_intervals VALUES({self.slots(5)})", rows)

    @property
    def interval(self):
        return (
            "SELECT b.id AS blob_id,COUNT(*) AS matches FROM app_intervals a "
            "JOIN app_configs c ON a.config_id=c.id "
            f"JOIN ms_blobs b ON b.{self.app}=a.blob_id "
            f"WHERE a.start_time<{self.b} AND a.end_time>{self.b} GROUP BY b.id ORDER BY b.id"
        )

    def select(self, *, limit=100, after=None, filtered=False):
        return (
            f"SELECT b.id,b.{self.key} AS k FROM ms_blobs b "
            f"JOIN {TABLE} m ON b.{self.key}=m.{self.meta} "
            "WHERE b.state='ready' AND b.schema_name='keys' AND b.schema_version=1 "
            "AND m.schema_version=1 "
            + ("AND m.label='group-1' " if filtered else "")
            + (f"AND (m.label>{self.b} OR (m.label={self.b} AND b.id>{self.b})) " if after else "")
            + f"ORDER BY m.label,b.id LIMIT {self.b}",
            (*((after[0], *after) if after else ()), limit),
        )

    def read(self, point=None, **page):
        with self.db.transaction(write=False) as tx:
            if point is None:
                selected = tx.sql(*self.select(**page))
            else:
                selected = tx.sql(
                    f"SELECT id,{self.key} AS k FROM ms_blobs WHERE id={self.b} AND state='ready'",
                    (point,),
                )
            result = []
            for chunk in batched(selected, 256):
                keys = tuple(r["k"] for r in chunk)
                rows = tx.sql(
                    f"""SELECT b.id,b.schema_name,b.schema_version,b.state,m.version,
                    m.label,m.row_id AS user_number,p.token,p.storage_id,p.object_key,p.byte_size,
                    p.digest,p.hash_algorithm,p.handler_id,p.handler_version
                    FROM ms_blobs b JOIN {TABLE} m ON b.{self.key}=m.{self.meta}
                    JOIN ms_objects o ON b.{self.key}=o.blob_id JOIN ms_prepared p ON p.token=o.token
                    WHERE b.{self.key} IN ({self.slots(len(keys))})""",
                    keys,
                )
                require(len(rows) == len(chunk), "Missing record")
                lookup = {r["id"]: r for r in rows}
                for item in chunk:
                    row = lookup[item["id"]]
                    row["metadata"] = dict(label=row.pop("label"), row_id=row.pop("user_number"))
                    result.append(row)
            return result


def ordered(records):
    return sorted(records, key=lambda r: (r["metadata"]["label"], r["id"]))


def cursor(row):
    return (row["metadata"]["label"], row["id"])


def verify_pages(model, records):
    from meldstore import NotFoundError
    from meldstore.query import Order
    from tools.qualification.find_fixture import sql_only_store

    expected = ordered(records)
    api = sql_only_store(model.db) if model.layout == "A" else None
    if api:
        require(api.stat(records[0]["id"]) == records[0], "Format-1 point mismatch")
        try:
            api.stat("missing")
        except NotFoundError:
            pass
        else:
            raise ValueError("False point hit")
    after = None
    api_after = None
    for chunk in batched(expected, 257):
        rows = model.read(limit=257, after=after)
        require(rows == list(chunk), "Page oracle mismatch")
        after = cursor(rows[-1])
        if api:
            actual = api.find(schema=SCHEMA, limit=257, after=api_after, order_by=[Order("label")])
            require(actual == rows, "Format-1 page differs")
            api_after = api.cursor(actual[-1], schema=SCHEMA, order_by=[Order("label")])
            require(api_after.values == after, "Cursor differs")
    require(not model.read(limit=257, after=after), "Unexpected trailing rows")
    if api:
        require(
            api.find(schema=SCHEMA, where={"label": "group-1"}, order_by=[Order("label")])
            == model.read(filtered=True),
            "Filter differs",
        )


def check_all_links(model, manifest, check=lambda: None):
    from tools.qualification.fixture import relationships

    expected = iter(relationships(manifest))
    last = -1
    while True:
        check()
        rows = model.db.sql(
            f"""SELECT a.id,b.id AS public,a.config_id,a.start_time,a.end_time
                FROM app_intervals a LEFT JOIN ms_blobs b ON a.blob_id=b.{model.app}
                WHERE a.id>{model.b} ORDER BY a.id LIMIT 5000""",
            (last,),
            write=False,
        )
        if not rows:
            require(next(expected, None) is None, "Missing relationships")
            return
        for r in rows:
            require(tuple(r.values()) == next(expected, None), "Relationship oracle mismatch")
        last = rows[-1]["id"]
