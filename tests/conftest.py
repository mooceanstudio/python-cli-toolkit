"""Shared pytest fixtures for the devkit test-suite."""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner


@pytest.fixture()
def runner() -> CliRunner:
    """Return a Click :class:`CliRunner`.

    Click 8.2+ always captures ``stdout`` and ``stderr`` separately, so tests
    can assert on ``result.stderr`` for diagnostics without extra configuration.
    """

    return CliRunner()


@pytest.fixture()
def sample_tree(tmp_path: Path) -> Path:
    """Create a small directory tree used by the stats tests."""

    (tmp_path / "a.py").write_text("print('hi')\n", encoding="utf-8")
    (tmp_path / "b.py").write_text("x = 1\n" * 100, encoding="utf-8")
    (tmp_path / "readme.md").write_text("# hello\n", encoding="utf-8")
    sub = tmp_path / "pkg"
    sub.mkdir()
    (sub / "c.py").write_text("y = 2\n", encoding="utf-8")
    (sub / "data.bin").write_bytes(b"\x00" * 2048)
    excluded = tmp_path / "__pycache__"
    excluded.mkdir()
    (excluded / "junk.pyc").write_bytes(b"\x00" * 999)
    return tmp_path
