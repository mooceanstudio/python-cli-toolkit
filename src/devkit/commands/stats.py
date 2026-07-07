"""``devkit stats`` - summarise the contents of a directory tree.

The command walks a directory, aggregates file counts and byte totals per file
extension, and renders a sorted Rich table. It is intentionally read-only and
never follows symlinks out of the tree, making it safe to run anywhere.
"""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List

import click
from rich.table import Table

from devkit.config import Config
from devkit.console import console, print_error
from devkit.exit_codes import ExitCode


@dataclass
class ExtensionStat:
    """Accumulated statistics for a single file extension."""

    extension: str
    count: int = 0
    size: int = 0


@dataclass
class DirectoryReport:
    """The full result of scanning a directory tree."""

    root: Path
    total_files: int = 0
    total_dirs: int = 0
    total_size: int = 0
    by_extension: Dict[str, ExtensionStat] = field(default_factory=dict)
    largest: List[tuple[Path, int]] = field(default_factory=list)


def _is_excluded(path: Path, patterns: Iterable[str]) -> bool:
    """Return ``True`` when any path component matches an exclude pattern."""

    return any(
        fnmatch.fnmatch(part, pattern) for part in path.parts for pattern in patterns
    )


def scan_directory(
    root: Path, exclude: Iterable[str], top_n: int = 5
) -> DirectoryReport:
    """Recursively collect statistics for ``root``.

    Args:
        root: Directory to scan.
        exclude: Glob patterns; any path whose components match are skipped.
        top_n: How many of the largest files to retain in the report.

    Returns:
        A populated :class:`DirectoryReport`.
    """

    patterns = list(exclude)
    report = DirectoryReport(root=root)
    largest: List[tuple[Path, int]] = []

    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if _is_excluded(relative, patterns):
            continue
        if path.is_symlink():
            # Count the link itself but never traverse or size its target.
            continue
        if path.is_dir():
            report.total_dirs += 1
            continue
        if not path.is_file():
            continue

        try:
            size = path.stat().st_size
        except OSError:
            continue

        report.total_files += 1
        report.total_size += size

        suffix = path.suffix.lower() or "(no ext)"
        stat = report.by_extension.setdefault(suffix, ExtensionStat(suffix))
        stat.count += 1
        stat.size += size

        largest.append((path, size))

    largest.sort(key=lambda item: item[1], reverse=True)
    report.largest = largest[:top_n]
    return report


def human_size(num_bytes: int) -> str:
    """Format a byte count using binary (IEC) units, e.g. ``1.5 MiB``."""

    value = float(num_bytes)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024.0 or unit == "TiB":
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024.0
    return f"{value:.1f} PiB"  # pragma: no cover - astronomically large trees


def _render(report: DirectoryReport, top_n: int) -> None:
    """Render a :class:`DirectoryReport` to the shared console."""

    table = Table(title=f"Directory report: {report.root}", title_style="heading")
    table.add_column("Extension", style="info", no_wrap=True)
    table.add_column("Files", justify="right")
    table.add_column("Size", justify="right", style="success")
    table.add_column("Share", justify="right", style="muted")

    ordered = sorted(
        report.by_extension.values(), key=lambda s: s.size, reverse=True
    )
    for stat in ordered:
        share = (stat.size / report.total_size * 100) if report.total_size else 0.0
        table.add_row(
            stat.extension,
            str(stat.count),
            human_size(stat.size),
            f"{share:5.1f}%",
        )

    console.print(table)
    console.print(
        f"[muted]Totals:[/muted] {report.total_files} files, "
        f"{report.total_dirs} dirs, [success]{human_size(report.total_size)}[/success]"
    )

    if report.largest:
        console.print(f"\n[heading]Largest {min(top_n, len(report.largest))} files[/heading]")
        for path, size in report.largest:
            rel = path.relative_to(report.root)
            console.print(f"  [success]{human_size(size):>10}[/success]  {rel}")


@click.command("stats")
@click.argument(
    "directory",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=".",
)
@click.option(
    "--exclude",
    "-e",
    multiple=True,
    help="Glob pattern to exclude (repeatable). Overrides config defaults.",
)
@click.option(
    "--top",
    "-t",
    "top_n",
    type=click.IntRange(min=0),
    default=5,
    show_default=True,
    help="Show the N largest files.",
)
@click.pass_obj
def stats_command(config: Config, directory: Path, exclude: tuple[str, ...], top_n: int) -> None:
    """Summarise file counts and sizes under DIRECTORY (defaults to '.')."""

    patterns = list(exclude) if exclude else list(config.stats_exclude)
    try:
        report = scan_directory(directory, patterns, top_n=top_n)
    except OSError as exc:
        print_error(f"could not scan {directory}: {exc}")
        raise SystemExit(ExitCode.FAILURE)

    if report.total_files == 0:
        console.print(f"[warning]No files found under {directory}.[/warning]")
        return

    _render(report, top_n)


__all__ = [
    "stats_command",
    "scan_directory",
    "human_size",
    "DirectoryReport",
    "ExtensionStat",
]
