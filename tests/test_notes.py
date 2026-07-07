"""Tests for the ``devkit notes`` command group and the task store."""

from __future__ import annotations

from pathlib import Path

import pytest

from devkit.cli import cli
from devkit.commands.notes import TaskStore


@pytest.fixture()
def store_path(tmp_path: Path) -> Path:
    return tmp_path / "notes.json"


@pytest.fixture()
def config_for_store(tmp_path: Path, store_path: Path) -> Path:
    cfg = tmp_path / "cfg.json"
    cfg.write_text(f'{{"notes_path": "{store_path}"}}', encoding="utf-8")
    return cfg


def test_store_add_and_persist(store_path: Path) -> None:
    store = TaskStore(store_path)
    task = store.add("write tests", priority="high")
    assert task.id == 1
    # A fresh store must read the same task back from disk.
    reloaded = TaskStore(store_path)
    assert len(reloaded.tasks) == 1
    assert reloaded.tasks[0].text == "write tests"
    assert reloaded.next_id == 2


def test_store_complete_and_remove(store_path: Path) -> None:
    store = TaskStore(store_path)
    store.add("one")
    store.add("two")
    assert store.complete(1) is True
    assert store.get(1).done is True
    assert store.complete(99) is False
    assert store.remove(2) is True
    assert store.remove(2) is False


def test_store_ids_are_stable_after_removal(store_path: Path) -> None:
    store = TaskStore(store_path)
    store.add("one")
    store.add("two")
    store.remove(1)
    third = store.add("three")
    assert third.id == 3  # counter never reuses ids


def test_store_clear_done_only(store_path: Path) -> None:
    store = TaskStore(store_path)
    store.add("keep")
    store.add("drop")
    store.complete(2)
    removed = store.clear(done_only=True)
    assert removed == 1
    assert [t.text for t in store.tasks] == ["keep"]


def test_notes_add_and_list(runner, config_for_store: Path) -> None:
    add = runner.invoke(
        cli, ["--config", str(config_for_store), "notes", "add", "buy", "milk"]
    )
    assert add.exit_code == 0
    listing = runner.invoke(
        cli, ["--config", str(config_for_store), "notes", "list"]
    )
    assert listing.exit_code == 0
    assert "buy milk" in listing.output


def test_notes_done_hides_from_default_list(runner, config_for_store: Path) -> None:
    runner.invoke(cli, ["--config", str(config_for_store), "notes", "add", "task one"])
    runner.invoke(cli, ["--config", str(config_for_store), "notes", "done", "1"])
    listing = runner.invoke(cli, ["--config", str(config_for_store), "notes", "list"])
    assert "No tasks" in listing.output
    all_listing = runner.invoke(
        cli, ["--config", str(config_for_store), "notes", "list", "--all"]
    )
    assert "task one" in all_listing.output


def test_notes_done_missing_id_exit_code(runner, config_for_store: Path) -> None:
    result = runner.invoke(
        cli, ["--config", str(config_for_store), "notes", "done", "42"]
    )
    assert result.exit_code == 3  # NOT_FOUND
    assert "no task with id 42" in result.stderr


def test_notes_clear_with_confirmation(runner, config_for_store: Path) -> None:
    runner.invoke(cli, ["--config", str(config_for_store), "notes", "add", "gone"])
    result = runner.invoke(
        cli, ["--config", str(config_for_store), "notes", "clear"], input="y\n"
    )
    assert result.exit_code == 0
    listing = runner.invoke(cli, ["--config", str(config_for_store), "notes", "list"])
    assert "No tasks" in listing.output
