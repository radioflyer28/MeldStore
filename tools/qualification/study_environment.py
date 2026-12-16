"""Prepare the historical study cache explicitly, then run tests offline."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.qualification.catalog_controls import extract_study


def study_python(directory, *, offline):
    """Resolve only the archived lock in a disposable, separate environment."""
    directory = Path(directory)
    extract_study(directory)
    env = os.environ.copy()
    env.pop("VIRTUAL_ENV", None)
    env["UV_PROJECT_ENVIRONMENT"] = str(directory / ".venv")
    args = ["uv", "sync", "--frozen", "--no-install-project", "--extra", "test",
            "--python", sys.executable]
    if offline:
        args.extend(["--offline", "--no-python-downloads"])
    subprocess.run(args, cwd=directory, env=env, check=True, timeout=120)
    return directory / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        study_python(tmp, offline=False)
