"""The qualification tool must reject ambiguous or unsafe provider evidence."""

import json
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from tools import postgres_lab
from tools.qualification import evidence, interval_evidence, provider


def origin():
    return {
        "url": provider.REPOSITORY,
        "vcs_info": {"vcs": "git", "commit_id": provider.selected_revision()},
        "private": "private-input",
    }


def installed(monkeypatch, raw):
    package = SimpleNamespace(read_text=lambda name: raw)
    monkeypatch.setattr(provider, "distribution", lambda name: package)


@pytest.mark.parametrize("source", [
    None, "private-input", "[]", '{"vcs_info":null}', "{}",
    json.dumps(dict(origin(), url="https://private-input.invalid")),
    json.dumps(dict(origin(), vcs_info={"vcs": "git", "commit_id": "0" * 40})),
    json.dumps(dict(origin(), vcs_info={"vcs": "other", "commit_id": provider.selected_revision()})),
])
@pytest.mark.parametrize("integrated", [False, True])
def test_invalid_provider_stops_before_services(monkeypatch, tmp_path, source, integrated):
    installed(monkeypatch, source)
    argv = ["postgres_lab", "--report-dir", str(tmp_path)]
    monkeypatch.setattr(sys, "argv", argv + (["--with-rustfs"] if integrated else []))
    monkeypatch.setattr(postgres_lab.subprocess, "run", lambda *a, **kw: pytest.fail("started Docker"))
    for check in (postgres_lab.main, evidence.provenance, interval_evidence.provenance):
        with pytest.raises(ValueError, match="verify installed MeldDB") as exc:
            check()
        assert "private-input" not in str(exc.value)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("ref", ["main", "abcdef0", "x" * 40, "A" * 40])
def test_requires_full_commit(tmp_path, ref):
    project = tmp_path / "pyproject.toml"
    project.write_text(f'[project]\ndependencies=["melddb @ git+{provider.REPOSITORY}@{ref}"]')
    with pytest.raises(ValueError, match="exact MeldDB"):
        provider.selected_revision(project)


@pytest.mark.parametrize("exit_code", [0, 1, None])
def test_provider_only_report_scope_and_cleanup(monkeypatch, tmp_path, exit_code):
    installed(monkeypatch, json.dumps(origin()))
    monkeypatch.setattr(sys, "argv", ["postgres_lab", "--report-dir", str(tmp_path)])
    driver = MagicMock()
    driver.conninfo.make_conninfo.return_value = "private-input"
    conn = driver.connect.return_value.__enter__.return_value
    conn.execute.return_value.fetchone.return_value = ("17",)
    monkeypatch.setitem(sys.modules, "psycopg", driver)
    monkeypatch.setattr(postgres_lab, "version", lambda name: "test")
    docker = MagicMock(return_value="test")
    docker.side_effect = lambda *args: (
        '{"5432/tcp":[{"HostIp":"127.0.0.1","HostPort":"1"}]}'
        if "ports" in str(args).lower() else "test"
    )
    monkeypatch.setattr(postgres_lab, "docker", docker)
    result = KeyboardInterrupt() if exit_code is None else SimpleNamespace(returncode=exit_code)
    run = MagicMock(side_effect=[None, result])
    monkeypatch.setattr(postgres_lab.subprocess, "run", run)
    if exit_code is None:
        with pytest.raises(KeyboardInterrupt):
            postgres_lab.main()
    else:
        assert postgres_lab.main() == exit_code
    raw = next(tmp_path.glob("*/environment.json")).read_text(encoding="utf-8")
    report = json.loads(raw)
    assert "private-input" not in raw
    assert report["provider_source"]["vcs_info"]["commit_id"] == provider.selected_revision()
    assert "deployment remains unqualified" in report["scope"]
    assert report["container_removed"] is True
    assert report["status"] == {0: "passed", 1: "failed", None: "incomplete"}[exit_code]
