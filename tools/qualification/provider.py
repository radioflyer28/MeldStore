"""Exact MeldDB identity for checkout qualification and isolated artifact checks."""

import json
import re
import tomllib
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path

REPOSITORY = "https://github.com/radioflyer28/melddb.git"


def selected_revision(project=Path(__file__).resolve().parents[2] / "pyproject.toml"):
    with project.open("rb") as stream:
        dependencies = tomllib.load(stream)["project"]["dependencies"]
    prefix = f"melddb @ git+{REPOSITORY}@"
    matches = [dep.removeprefix(prefix) for dep in dependencies if dep.startswith(prefix)]
    if len(matches) != 1 or not re.fullmatch("[0-9a-f]{40}", matches[0]):
        raise ValueError("Expected one exact MeldDB Git dependency")
    return matches[0]


def verify_provider():
    """Return only the verified commit. Never print arbitrary direct_url metadata."""
    pin = selected_revision()
    try:
        source = json.loads(distribution("melddb").read_text("direct_url.json") or "{}")
        vcs = source["vcs_info"]
        valid = (source["url"] in (REPOSITORY, REPOSITORY.removesuffix(".git"))
                 and vcs["vcs"] == "git" and vcs["commit_id"] == pin)
    except (PackageNotFoundError, KeyError, TypeError, ValueError, OSError):
        valid = False
    if not valid:
        raise ValueError("Cannot verify installed MeldDB against the selected Git revision")
    return pin
