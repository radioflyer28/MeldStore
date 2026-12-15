"""Release-generated controls stay independent of today's format defaults."""

import sqlite3
from contextlib import closing

from tools.qualification.catalog_controls import create_control


def test_released_format_one_sqlite(tmp_path):
    create_control(tmp_path)
    archive = tmp_path / "archive"
    assert (archive / "manifest.json").is_file()
    with closing(sqlite3.connect(":memory:")) as exported:
        exported.executescript((archive / "catalog.sql").read_text(encoding="utf-8"))
        with closing(sqlite3.connect(archive / "catalog.sqlite")) as snapshot:
            for db in (snapshot, exported):
                assert db.execute("SELECT version FROM ms_format").fetchall() == [(1,)]
                assert db.execute("PRAGMA foreign_key_check").fetchall() == []
                assert db.execute("SELECT * FROM app_join ORDER BY seq").fetchall() == [
                    (1, "z-file"),
                    (2, "a-encoded"),
                    (3, "z-file"),
                ]
                assert db.execute(
                    "SELECT name FROM sqlite_master WHERE name='app_links_blob'"
                ).fetchone()
