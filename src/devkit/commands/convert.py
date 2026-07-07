"""``devkit convert`` - convert between JSON and CSV.

Supports JSON (an array of flat objects) to CSV and back. The conversion
direction is inferred from file extensions but can be forced with ``--from`` and
``--to``. Output goes to ``stdout`` by default so results compose cleanly in
shell pipelines, or to a file via ``--output``.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import click

from devkit.console import console, print_error, print_success
from devkit.exit_codes import ExitCode

Row = Dict[str, Any]


class ConversionError(Exception):
    """Raised when input data cannot be converted to the requested format."""


def json_to_csv(records: List[Row]) -> str:
    """Serialise a list of flat dictionaries to CSV text.

    The header is the union of every record's keys, preserving first-seen order
    so the output is deterministic. Missing values render as empty cells.
    """

    if not records:
        return ""
    if not all(isinstance(row, dict) for row in records):
        raise ConversionError("JSON must be an array of objects to become CSV")

    fieldnames: List[str] = []
    for row in records:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for row in records:
        writer.writerow(
            {
                key: _stringify(value)
                for key, value in row.items()
                if key in fieldnames
            }
        )
    return buffer.getvalue()


def _stringify(value: Any) -> str:
    """Represent a scalar or nested value as a CSV-safe string."""

    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return str(value)


def csv_to_json(text: str) -> List[Row]:
    """Parse CSV text into a list of dictionaries keyed by the header row."""

    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        return []
    return [dict(row) for row in reader]


def parse_json(text: str) -> List[Row]:
    """Parse JSON text into a list of records.

    A single object is wrapped into a one-element list so the two formats round
    trip predictably.
    """

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ConversionError(f"invalid JSON: {exc}") from exc
    if isinstance(data, dict):
        return [data]
    if isinstance(data, list):
        return data
    raise ConversionError("top-level JSON must be an object or an array")


def _infer_format(path: Optional[Path], explicit: Optional[str], role: str) -> str:
    """Determine a data format from an explicit flag or a file extension."""

    if explicit:
        return explicit
    if path is not None:
        suffix = path.suffix.lower().lstrip(".")
        if suffix in {"json", "csv"}:
            return suffix
    raise ConversionError(
        f"could not infer {role} format; pass --{role} json|csv explicitly"
    )


@click.command("convert")
@click.argument(
    "source",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    required=False,
)
@click.option("--from", "from_fmt", type=click.Choice(["json", "csv"]), help="Force input format.")
@click.option("--to", "to_fmt", type=click.Choice(["json", "csv"]), help="Force output format.")
@click.option(
    "--output",
    "-o",
    type=click.Path(dir_okay=False, path_type=Path),
    help="Write to a file instead of stdout.",
)
@click.option("--indent", type=click.IntRange(min=0), default=2, show_default=True, help="JSON indentation.")
def convert_command(
    source: Optional[Path],
    from_fmt: Optional[str],
    to_fmt: Optional[str],
    output: Optional[Path],
    indent: int,
) -> None:
    """Convert SOURCE between JSON and CSV (reads stdin when SOURCE is omitted)."""

    if source is not None:
        text = source.read_text(encoding="utf-8")
    else:
        text = click.get_text_stream("stdin").read()

    try:
        src_fmt = _infer_format(source, from_fmt, "from")
        if to_fmt:
            dst_fmt = to_fmt
        else:
            dst_fmt = _infer_format(output, None, "to") if output else (
                "csv" if src_fmt == "json" else "json"
            )

        if src_fmt == dst_fmt:
            raise ConversionError("input and output formats are identical; nothing to do")

        if src_fmt == "json":
            records = parse_json(text)
            result = json_to_csv(records)
        else:
            records = csv_to_json(text)
            result = json.dumps(records, indent=indent, ensure_ascii=False)
    except ConversionError as exc:
        print_error(str(exc))
        raise SystemExit(ExitCode.USAGE)

    if output is not None:
        output.write_text(result, encoding="utf-8")
        print_success(f"wrote {len(records)} record(s) to {output}")
    else:
        # Use click.echo so the payload stays unstyled and pipe-friendly.
        click.echo(result, nl=not result.endswith("\n"))


__all__ = [
    "convert_command",
    "json_to_csv",
    "csv_to_json",
    "parse_json",
    "ConversionError",
]
