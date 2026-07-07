"""Tests for the ``devkit convert`` command and its conversion helpers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from devkit.cli import cli
from devkit.commands.convert import (
    ConversionError,
    csv_to_json,
    json_to_csv,
    parse_json,
)


def test_json_to_csv_union_of_keys() -> None:
    records = [{"a": 1, "b": 2}, {"a": 3, "c": 4}]
    csv_text = json_to_csv(records)
    header = csv_text.splitlines()[0]
    assert header == "a,b,c"
    assert "1,2," in csv_text
    assert "3,,4" in csv_text


def test_json_to_csv_serialises_nested() -> None:
    records = [{"tags": ["x", "y"], "flag": True, "n": None}]
    csv_text = json_to_csv(records)
    # The nested list is JSON-encoded into a single cell; reading it back
    # yields the compact JSON representation.
    row = csv_to_json(csv_text)[0]
    assert row["tags"] == '["x","y"]'
    assert row["flag"] == "true"
    assert row["n"] == ""


def test_csv_to_json_roundtrip() -> None:
    records = [{"name": "Ada", "role": "eng"}, {"name": "Linus", "role": "eng"}]
    csv_text = json_to_csv(records)
    back = csv_to_json(csv_text)
    assert back == records


def test_parse_json_wraps_single_object() -> None:
    assert parse_json('{"a": 1}') == [{"a": 1}]


def test_parse_json_rejects_scalar() -> None:
    with pytest.raises(ConversionError):
        parse_json("42")


def test_json_to_csv_rejects_non_objects() -> None:
    with pytest.raises(ConversionError):
        json_to_csv([1, 2, 3])


def test_convert_file_json_to_csv(runner, tmp_path: Path) -> None:
    src = tmp_path / "data.json"
    src.write_text(json.dumps([{"a": 1, "b": 2}]), encoding="utf-8")
    out = tmp_path / "data.csv"
    result = runner.invoke(cli, ["convert", str(src), "-o", str(out)])
    assert result.exit_code == 0
    assert out.read_text(encoding="utf-8").splitlines()[0] == "a,b"


def test_convert_stdin_to_stdout(runner) -> None:
    result = runner.invoke(
        cli, ["convert", "--from", "json", "--to", "csv"], input='[{"x": 1}]'
    )
    assert result.exit_code == 0
    assert "x" in result.output
    assert "1" in result.output


def test_convert_same_format_errors(runner, tmp_path: Path) -> None:
    src = tmp_path / "data.json"
    src.write_text("[]", encoding="utf-8")
    result = runner.invoke(cli, ["convert", str(src), "--to", "json"])
    assert result.exit_code == 2
    assert "identical" in result.stderr


def test_convert_invalid_json(runner, tmp_path: Path) -> None:
    src = tmp_path / "bad.json"
    src.write_text("{not json", encoding="utf-8")
    result = runner.invoke(cli, ["convert", str(src), "--to", "csv"])
    assert result.exit_code == 2
    assert "invalid JSON" in result.stderr
