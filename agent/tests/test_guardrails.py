"""Each of our own lint rules fires on a bad sample and stays quiet on an allowed one."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT = Path(__file__).parent.parent
BIN = Path(sys.executable).parent


def ruff(code: str, path: str) -> str:
    done = subprocess.run(
        [BIN / "ruff", "check", "--select=TID251", f"--stdin-filename={path}", "-"],
        input=code,
        cwd=PROJECT,
        capture_output=True,
        text=True,
        check=False,
    )
    return done.stdout


@pytest.mark.parametrize("name", ["httpx", "httpx2", "requests", "urllib.request", "sqlite3"])
def test_outside_services_and_the_database_are_reached_only_from_services(name: str) -> None:
    line = f"import {name}\n"
    for folder in ("core", "tools", "web"):
        assert "TID251" in ruff(line, f"src/agent/{folder}/x.py")
    assert "TID251" not in ruff(line, "src/agent/services/x.py")


@pytest.mark.parametrize(
    ("path", "line", "allowed"),
    [
        ("core/bad.py", "import agent.services.files", False),
        ("services/bad.py", "import agent.web", False),
        ("tools/bad.py", "import agent.services.payments", False),
        ("services/bad.py", "import agent.services.payments", False),
        ("services/research.py", "import agent.services.orders", False),
        ("web/good.py", "import agent.services.payments", True),
        ("tools/good.py", "import agent.services.orders", True),
    ],
)
def test_who_may_import_what(tmp_path: Path, path: str, line: str, *, allowed: bool) -> None:
    shutil.copy(PROJECT / "pyproject.toml", tmp_path)
    shutil.copytree(PROJECT / "src", tmp_path / "src")
    with (tmp_path / "src/agent" / path).open("a") as file:
        file.write(f"\n{line}\n")
    done = subprocess.run(
        [BIN / "lint-imports", "--no-cache"],
        cwd=tmp_path,
        env={"PYTHONPATH": str(tmp_path / "src"), "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert (done.returncode == 0) is allowed, done.stdout
