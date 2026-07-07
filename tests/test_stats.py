"""Tests for the ``devkit stats`` command and its scanner."""

from __future__ import annotations

from pathlib import Path

from devkit.cli import cli
from devkit.commands.stats import human_size, scan_directory


def test_scan_counts_files_and_dirs(sample_tree: Path) -> None:
    report = scan_directory(sample_tree, exclude=["__pycache__"])
    assert report.total_files == 5
    assert report.total_dirs == 1
    assert ".py" in report.by_extension
    assert report.by_extension[".py"].count == 3


def test_scan_respects_exclude(sample_tree: Path) -> None:
    report = scan_directory(sample_tree, exclude=["__pycache__"])
    assert ".pyc" not in report.by_extension
    # Without the exclude the compiled file should show up.
    report_all = scan_directory(sample_tree, exclude=[])
    assert ".pyc" in report_all.by_extension


def test_scan_reports_largest(sample_tree: Path) -> None:
    report = scan_directory(sample_tree, exclude=["__pycache__"], top_n=1)
    assert len(report.largest) == 1
    assert report.largest[0][0].name == "data.bin"


def test_human_size_units() -> None:
    assert human_size(512) == "512 B"
    assert human_size(1024) == "1.0 KiB"
    assert human_size(1024 * 1024) == "1.0 MiB"


def test_stats_command_output(runner, sample_tree: Path) -> None:
    result = runner.invoke(cli, ["stats", str(sample_tree)])
    assert result.exit_code == 0
    assert "Directory report" in result.output
    assert ".py" in result.output


def test_stats_command_empty_dir(runner, tmp_path: Path) -> None:
    result = runner.invoke(cli, ["stats", str(tmp_path)])
    assert result.exit_code == 0
    assert "No files found" in result.output


def test_stats_missing_dir_is_usage_error(runner, tmp_path: Path) -> None:
    result = runner.invoke(cli, ["stats", str(tmp_path / "nope")])
    assert result.exit_code == 2  # Click validates existence -> usage error
