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


@pytest.mark.parametrize(
    "line",
    [
        "import httpx",
        "import requests",
        "import urllib.request",
        "import sentence_transformers",
        "import torch",
    ],
)
def test_outside_services_are_reached_only_from_services(line: str) -> None:
    assert "TID251" in ruff(f"{line}\n", "src/chatbot/core/x.py")
    assert "TID251" in ruff(f"{line}\n", "src/chatbot/web/x.py")
    assert "TID251" not in ruff(f"{line}\n", "src/chatbot/services/x.py")


@pytest.mark.parametrize(
    ("path", "line", "allowed"),
    [
        ("core/bad.py", "import chatbot.web", False),
        ("core/bad.py", "import chatbot.services", False),
        ("services/bad.py", "import chatbot.web", False),
        ("web/good.py", "import chatbot.services", True),
        ("services/good.py", "import chatbot.core", True),
    ],
)
def test_layers_point_one_way(tmp_path: Path, path: str, line: str, *, allowed: bool) -> None:
    shutil.copy(PROJECT / "pyproject.toml", tmp_path)
    shutil.copytree(PROJECT / "src", tmp_path / "src")
    (tmp_path / "src/chatbot" / path).write_text(f"{line}\n", "utf-8")
    done = subprocess.run(
        [BIN / "lint-imports", "--no-cache"],
        cwd=tmp_path,
        env={"PYTHONPATH": str(tmp_path / "src"), "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert (done.returncode == 0) is allowed, done.stdout
