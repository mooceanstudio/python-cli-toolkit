"""Tests for the root CLI group, help output and config handling."""

from __future__ import annotations

from pathlib import Path

from devkit import __version__
from devkit.cli import cli
from devkit.config import Config, ConfigError, load_config


def test_version_flag(runner) -> None:
    result = runner.invoke(cli, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_root_help_lists_all_commands(runner) -> None:
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    for command in ("stats", "rename", "convert", "token", "notes"):
        assert command in result.output


def test_every_command_has_help(runner) -> None:
    for command in ("stats", "rename", "convert", "token", "notes"):
        result = runner.invoke(cli, [command, "--help"])
        assert result.exit_code == 0
        assert "Usage:" in result.output


def test_unknown_command_is_usage_error(runner) -> None:
    result = runner.invoke(cli, ["frobnicate"])
    assert result.exit_code == 2


def test_missing_config_file_errors(runner) -> None:
    result = runner.invoke(cli, ["--config", "/no/such/config.json", "token"])
    assert result.exit_code == 2
    assert "config file not found" in result.stderr


def test_load_config_defaults() -> None:
    cfg = load_config("/definitely/missing" if False else None)  # defaults path
    assert isinstance(cfg, Config)
    assert cfg.token_length == 32


def test_load_config_reads_file(tmp_path: Path) -> None:
    cfg_file = tmp_path / "c.json"
    cfg_file.write_text('{"token_length": 7, "unknown_key": 1}', encoding="utf-8")
    cfg = load_config(str(cfg_file))
    assert cfg.token_length == 7  # known key applied, unknown ignored


def test_load_config_invalid_json(tmp_path: Path) -> None:
    cfg_file = tmp_path / "c.json"
    cfg_file.write_text("{broken", encoding="utf-8")
    try:
        load_config(str(cfg_file))
    except ConfigError as exc:
        assert "invalid JSON" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected ConfigError")
