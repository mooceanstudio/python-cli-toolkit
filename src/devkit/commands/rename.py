"""``devkit rename`` - safe, previewable bulk file renaming.

The command builds a rename *plan* from a set of transformations (regex
substitution, prefix/suffix, case folding, sequential numbering) and only
touches the filesystem when the plan is collision-free. ``--dry-run`` is the
default posture through an explicit preview so destructive mistakes are hard to
make.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence

import click
from rich.table import Table

from devkit.console import console, print_error, print_success, print_warning
from devkit.exit_codes import ExitCode


@dataclass
class RenameOp:
    """A single planned rename from ``source`` to ``target``."""

    source: Path
    target: Path

    @property
    def changed(self) -> bool:
        """Whether the operation actually changes the file name."""

        return self.source.name != self.target.name


class RenamePlanError(Exception):
    """Raised when a rename plan is invalid (for example, target collisions)."""


def _apply_transformations(
    name: str,
    index: int,
    *,
    pattern: Optional[str],
    replacement: str,
    prefix: str,
    suffix: str,
    case: Optional[str],
    number: bool,
    number_start: int,
    number_width: int,
) -> str:
    """Return the new *stem+suffix* name after applying all transformations."""

    stem = Path(name).stem
    ext = Path(name).suffix

    if pattern is not None:
        stem = re.sub(pattern, replacement, stem)

    if case == "lower":
        stem = stem.lower()
    elif case == "upper":
        stem = stem.upper()
    elif case == "snake":
        stem = re.sub(r"[\s\-]+", "_", stem.strip()).lower()
    elif case == "kebab":
        stem = re.sub(r"[\s_]+", "-", stem.strip()).lower()

    if number:
        seq = str(number_start + index).zfill(number_width)
        stem = f"{stem}_{seq}" if stem else seq

    return f"{prefix}{stem}{suffix}{ext}"


def build_plan(
    files: Sequence[Path],
    *,
    pattern: Optional[str] = None,
    replacement: str = "",
    prefix: str = "",
    suffix: str = "",
    case: Optional[str] = None,
    number: bool = False,
    number_start: int = 1,
    number_width: int = 3,
) -> List[RenameOp]:
    """Compute a rename plan for ``files`` without touching the filesystem.

    Raises:
        RenamePlanError: If the transformations produce duplicate targets or
            would collide with an unrelated existing file.
        re.error: If ``pattern`` is not a valid regular expression.
    """

    ops: List[RenameOp] = []
    ordered = sorted(files, key=lambda p: p.name)
    for index, source in enumerate(ordered):
        new_name = _apply_transformations(
            source.name,
            index,
            pattern=pattern,
            replacement=replacement,
            prefix=prefix,
            suffix=suffix,
            case=case,
            number=number,
            number_start=number_start,
            number_width=number_width,
        )
        ops.append(RenameOp(source=source, target=source.with_name(new_name)))

    _validate_plan(ops)
    return ops


def _validate_plan(ops: Sequence[RenameOp]) -> None:
    """Ensure a plan has no internal or external target collisions."""

    seen: dict[Path, Path] = {}
    sources = {op.source for op in ops}
    for op in ops:
        if op.target in seen:
            raise RenamePlanError(
                f"two files would be renamed to '{op.target.name}': "
                f"{seen[op.target].name} and {op.source.name}"
            )
        seen[op.target] = op.source
        # A collision with an existing file that is not itself being renamed.
        if op.changed and op.target.exists() and op.target not in sources:
            raise RenamePlanError(
                f"target '{op.target.name}' already exists and is not part of the batch"
            )


def _needs_staging(changed: Sequence[RenameOp]) -> bool:
    """Return ``True`` when a target reuses another operation's source name.

    Such chains and cycles (for example ``a -> b`` while ``b -> c``) cannot be
    applied by a naive sequential rename without risking data loss, so they are
    routed through temporary staging names instead.
    """

    targets = {op.target for op in changed}
    sources = {op.source for op in changed}
    return bool(targets & sources)


def apply_plan(ops: Sequence[RenameOp]) -> int:
    """Execute a validated rename plan on disk and return the number renamed.

    Operations that reuse another operation's source name are performed in two
    phases via unique temporary names so chains and cycles apply atomically
    without ever clobbering a file that is still pending a rename.

    Raises:
        OSError: If the underlying filesystem rename fails.
    """

    changed = [op for op in ops if op.changed]
    if not changed:
        return 0

    if not _needs_staging(changed):
        for op in changed:
            op.source.rename(op.target)
        return len(changed)

    staged: List[tuple[Path, Path]] = []
    for index, op in enumerate(changed):
        tmp = op.source.with_name(f".devkit-tmp-{index}-{op.target.name}")
        op.source.rename(tmp)
        staged.append((tmp, op.target))
    for tmp, target in staged:
        tmp.rename(target)
    return len(changed)


def _render_plan(ops: Sequence[RenameOp]) -> None:
    """Render the rename plan as a preview table."""

    table = Table(title="Rename plan", title_style="heading")
    table.add_column("From", style="info")
    table.add_column("", justify="center", style="muted")
    table.add_column("To", style="success")

    for op in ops:
        if op.changed:
            table.add_row(op.source.name, "→", op.target.name)
        else:
            table.add_row(op.source.name, "=", "[muted](unchanged)[/muted]")

    console.print(table)


@click.command("rename")
@click.argument(
    "files",
    nargs=-1,
    required=True,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
@click.option("--pattern", "-p", help="Regular expression matched against the file stem.")
@click.option("--replace", "-r", "replacement", default="", help="Replacement for --pattern (supports backrefs).")
@click.option("--prefix", default="", help="String prepended to each name.")
@click.option("--suffix", default="", help="String appended to each stem (before extension).")
@click.option(
    "--case",
    type=click.Choice(["lower", "upper", "snake", "kebab"]),
    help="Normalise the case/word separators of each stem.",
)
@click.option("--number", is_flag=True, help="Append a sequential counter to each name.")
@click.option("--number-start", type=int, default=1, show_default=True, help="First value for --number.")
@click.option("--number-width", type=click.IntRange(min=1), default=3, show_default=True, help="Zero-pad width for --number.")
@click.option(
    "--dry-run/--apply",
    default=True,
    show_default=True,
    help="Preview only (default) or actually rename the files.",
)
def rename_command(
    files: tuple[Path, ...],
    pattern: Optional[str],
    replacement: str,
    prefix: str,
    suffix: str,
    case: Optional[str],
    number: bool,
    number_start: int,
    number_width: int,
    dry_run: bool,
) -> None:
    """Bulk-rename FILES. Previews by default; pass --apply to commit."""

    try:
        ops = build_plan(
            files,
            pattern=pattern,
            replacement=replacement,
            prefix=prefix,
            suffix=suffix,
            case=case,
            number=number,
            number_start=number_start,
            number_width=number_width,
        )
    except re.error as exc:
        print_error(f"invalid --pattern regex: {exc}")
        raise SystemExit(ExitCode.USAGE)
    except RenamePlanError as exc:
        print_error(str(exc))
        raise SystemExit(ExitCode.CONFLICT)

    _render_plan(ops)

    changes = [op for op in ops if op.changed]
    if not changes:
        print_warning("nothing to rename; every target matched its source.")
        return

    if dry_run:
        console.print(
            f"\n[warning]Dry run:[/warning] {len(changes)} file(s) would be renamed. "
            "Re-run with [info]--apply[/info] to commit."
        )
        return

    try:
        renamed = apply_plan(ops)
    except OSError as exc:  # pragma: no cover - depends on FS permissions
        print_error(f"failed to rename files: {exc}")
        raise SystemExit(ExitCode.FAILURE)

    print_success(f"renamed {renamed} file(s).")


__all__ = ["rename_command", "build_plan", "apply_plan", "RenameOp", "RenamePlanError"]
