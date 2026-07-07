"""Tests for the ``devkit token`` command and generator helpers."""

from __future__ import annotations

import re
import uuid

import pytest

from devkit.cli import cli
from devkit.commands.token import generate_batch, generate_token


def test_hex_token_length() -> None:
    token = generate_token(16, "hex")
    assert len(token) == 32  # hex doubles the byte count
    assert re.fullmatch(r"[0-9a-f]+", token)


def test_alnum_token_length() -> None:
    token = generate_token(24, "alnum")
    assert len(token) == 24
    assert token.isalnum()


def test_uuid_token_is_valid() -> None:
    token = generate_token(0, "uuid")  # length ignored for uuid
    assert uuid.UUID(token).version == 4


def test_unknown_format_raises() -> None:
    with pytest.raises(ValueError):
        generate_token(8, "nope")


def test_non_positive_length_raises() -> None:
    with pytest.raises(ValueError):
        generate_token(0, "hex")


def test_batch_produces_unique_tokens() -> None:
    tokens = generate_batch(50, 16, "hex")
    assert len(tokens) == 50
    assert len(set(tokens)) == 50  # collisions are astronomically unlikely


def test_token_command_count(runner) -> None:
    result = runner.invoke(cli, ["token", "-f", "hex", "-l", "8", "-n", "3"])
    assert result.exit_code == 0
    lines = result.output.strip().splitlines()
    assert len(lines) == 3
    assert all(len(line) == 16 for line in lines)


def test_token_command_uses_config_default(runner, tmp_path) -> None:
    cfg = tmp_path / "cfg.json"
    cfg.write_text('{"token_length": 4, "token_format": "hex"}', encoding="utf-8")
    result = runner.invoke(cli, ["--config", str(cfg), "token"])
    assert result.exit_code == 0
    assert len(result.output.strip()) == 8  # 4 bytes -> 8 hex chars
