"""Keep the measured study and all its regressions on the historical installer."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from meldstore import Catalog
from tools.qualification.catalog_controls import extract_study
from tools.qualification.key_fixture import Layout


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
    with TemporaryDirectory(dir=scratch) as tmp:
        extract_study(tmp)
        env = os.environ.copy()
        env.pop("PYTEST_ADDOPTS", None)
        subprocess.run(
            [sys.executable, "-I", "-c",
             "import sys, pytest; sys.path[:0] = ['src', '.']; sys.exit(pytest.main(sys.argv[1:]))",
             suite, "-q", "--tb=short"],
            cwd=tmp, env=env, check=True, timeout=180,
        )
