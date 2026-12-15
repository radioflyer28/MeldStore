"""Keep the measured study and all its regressions on the historical installer."""

import io
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pytest

from meldstore import Catalog
from tools.qualification.key_fixture import Layout

STUDY = "38b841eaa6b1b70799c471e324285f90c8b4b2bd"


@pytest.mark.parametrize("layout", list("ABC"))
def test_new_installer_cannot_redefine_a_historical_treatment(tmp_path, layout):
    with Catalog(tmp_path / "control.db", adapter="sqlite") as db:
        with pytest.raises(ValueError, match="Historical A/B/C study requires format 1"):
            Layout(db, layout).install()
        assert not db.sql("SELECT name FROM sqlite_master WHERE name='ms_format'")


def test_frozen_study_suite():
    root = Path(__file__).resolve().parents[2]
    # The study's provenance check needs a Git root. Only disposable test
    # results are produced here. Published runs use a clean checkout at STUDY.
    scratch = root / ".qualification"
    scratch.mkdir(exist_ok=True)
    suite = "tests/qualification/test_blob_keys.py"
    archive = subprocess.check_output(
        ["git", "--no-replace-objects", "archive", "--format=zip", STUDY,
         "src/meldstore", "tools", "pyproject.toml", "uv.lock", suite],
        cwd=root,
    )
    with TemporaryDirectory(dir=scratch) as tmp:
        with ZipFile(io.BytesIO(archive)) as package:
            package.extractall(tmp)
        env = os.environ.copy()
        env.pop("PYTEST_ADDOPTS", None)
        subprocess.run(
            [sys.executable, "-I", "-c",
             "import sys, pytest; sys.path[:0] = ['src', '.']; sys.exit(pytest.main(sys.argv[1:]))",
             suite, "-q", "--tb=short"],
            cwd=tmp, env=env, check=True, timeout=180,
        )
