"""Tests for the ``devkit rename`` command and its planning logic."""

from __future__ import annotations

from pathlib import Path

import pytest

from devkit.cli import cli
from devkit.commands.rename import RenameOp, RenamePlanError, apply_plan, build_plan


def _make_files(tmp_path: Path, *names: str) -> list[Path]:
    paths = []
    for name in names:
        p = tmp_path / name
        p.write_text("x", encoding="utf-8")
        paths.append(p)
    return paths


def test_build_plan_regex(tmp_path: Path) -> None:
    files = _make_files(tmp_path, "IMG_1.jpg", "IMG_2.jpg")
    plan = build_plan(files, pattern="IMG", replacement="photo")
    targets = sorted(op.target.name for op in plan)
    assert targets == ["photo_1.jpg", "photo_2.jpg"]


def test_build_plan_numbering_and_prefix(tmp_path: Path) -> None:
    files = _make_files(tmp_path, "b.txt", "a.txt")
    plan = build_plan(files, prefix="doc-", number=True, number_width=2)
    # Sorted by name, so a.txt -> index 0, b.txt -> index 1.
    by_source = {op.source.name: op.target.name for op in plan}
    assert by_source["a.txt"] == "doc-a_01.txt"
    assert by_source["b.txt"] == "doc-b_02.txt"


def test_build_plan_case_snake(tmp_path: Path) -> None:
    files = _make_files(tmp_path, "My File Name.md")
    plan = build_plan(files, case="snake")
    assert plan[0].target.name == "my_file_name.md"


def test_build_plan_detects_collision(tmp_path: Path) -> None:
    files = _make_files(tmp_path, "a.txt", "b.txt")
    with pytest.raises(RenamePlanError):
        # Collapsing both stems to a constant collides.
        build_plan(files, pattern=".*", replacement="same")


def test_dry_run_does_not_touch_disk(runner, tmp_path: Path) -> None:
    files = _make_files(tmp_path, "old.txt")
    result = runner.invoke(cli, ["rename", str(files[0]), "--prefix", "new-"])
    assert result.exit_code == 0
    assert "Dry run" in result.output
    assert (tmp_path / "old.txt").exists()
    assert not (tmp_path / "new-old.txt").exists()


def test_apply_renames_on_disk(runner, tmp_path: Path) -> None:
    files = _make_files(tmp_path, "old.txt")
    result = runner.invoke(
        cli, ["rename", str(files[0]), "--prefix", "new-", "--apply"]
    )
    assert result.exit_code == 0
    assert not (tmp_path / "old.txt").exists()
    assert (tmp_path / "new-old.txt").exists()


def test_invalid_regex_is_usage_error(runner, tmp_path: Path) -> None:
    files = _make_files(tmp_path, "x.txt")
    result = runner.invoke(cli, ["rename", str(files[0]), "--pattern", "([a-z"])
    assert result.exit_code == 2
    assert "invalid --pattern" in result.stderr


def test_apply_plan_handles_cyclic_swap_without_data_loss(tmp_path: Path) -> None:
    # a.txt <-> b.txt is a cycle: a naive sequential rename would clobber one of
    # them. apply_plan must stage through temporaries and preserve both files.
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("content-A", encoding="utf-8")
    b.write_text("content-B", encoding="utf-8")

    ops = [RenameOp(source=a, target=b), RenameOp(source=b, target=a)]
    assert apply_plan(ops) == 2

    # Contents swapped, and no stray temporary files were left behind.
    assert a.read_text(encoding="utf-8") == "content-B"
    assert b.read_text(encoding="utf-8") == "content-A"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.txt", "b.txt"]


def test_apply_plan_handles_chain_rename(tmp_path: Path) -> None:
    # a -> b while b -> c: b is both a target and a source (a chain).
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("A", encoding="utf-8")
    b.write_text("B", encoding="utf-8")

    ops = [
        RenameOp(source=a, target=b),
        RenameOp(source=b, target=tmp_path / "c.txt"),
    ]
    assert apply_plan(ops) == 2
    assert (tmp_path / "b.txt").read_text(encoding="utf-8") == "A"
    assert (tmp_path / "c.txt").read_text(encoding="utf-8") == "B"
    assert not (tmp_path / "a.txt").exists()


def test_collision_exit_code(runner, tmp_path: Path) -> None:
    files = _make_files(tmp_path, "a.txt", "b.txt")
    result = runner.invoke(
        cli,
        ["rename", str(files[0]), str(files[1]), "--pattern", ".*", "--replace", "same"],
    )
    assert result.exit_code == 4  # CONFLICT
