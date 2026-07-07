"""``devkit notes`` - a lightweight local task/notes store.

Tasks are persisted as JSON on disk (path is configurable). The store keeps a
monotonically increasing id counter so ids are stable even after tasks are
removed. The command group exposes ``add``, ``list``, ``done``, ``remove`` and
``clear`` subcommands.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import click
from rich.table import Table

from devkit.config import Config
from devkit.console import console, print_error, print_success, print_warning
from devkit.exit_codes import ExitCode


@dataclass
class Task:
    """A single task/note entry."""

    id: int
    text: str
    done: bool = False
    priority: str = "normal"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class TaskStore:
    """A JSON-backed collection of :class:`Task` objects.

    The store is deliberately tiny and transparent: the on-disk format is a JSON
    object with a ``next_id`` counter and a ``tasks`` array, which is easy to
    inspect, back up or edit by hand.
    """

    def __init__(self, path: Path):
        self.path = path
        self.tasks: List[Task] = []
        self.next_id: int = 1
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        self.next_id = int(raw.get("next_id", 1))
        self.tasks = [Task(**item) for item in raw.get("tasks", [])]

    def save(self) -> None:
        """Persist the current state to disk, creating parent dirs as needed."""

        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "next_id": self.next_id,
            "tasks": [asdict(task) for task in self.tasks],
        }
        self.path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def add(self, text: str, priority: str = "normal") -> Task:
        """Create and store a new task, returning it."""

        task = Task(id=self.next_id, text=text, priority=priority)
        self.tasks.append(task)
        self.next_id += 1
        self.save()
        return task

    def get(self, task_id: int) -> Optional[Task]:
        """Return the task with ``task_id`` or ``None``."""

        return next((t for t in self.tasks if t.id == task_id), None)

    def complete(self, task_id: int) -> bool:
        """Mark a task complete. Returns ``False`` if it does not exist."""

        task = self.get(task_id)
        if task is None:
            return False
        task.done = True
        self.save()
        return True

    def remove(self, task_id: int) -> bool:
        """Delete a task. Returns ``False`` if it does not exist."""

        task = self.get(task_id)
        if task is None:
            return False
        self.tasks.remove(task)
        self.save()
        return True

    def clear(self, done_only: bool = False) -> int:
        """Delete tasks; returns how many were removed."""

        before = len(self.tasks)
        if done_only:
            self.tasks = [t for t in self.tasks if not t.done]
        else:
            self.tasks = []
            self.next_id = 1
        self.save()
        return before - len(self.tasks)

    def filtered(self, show_all: bool) -> List[Task]:
        """Return tasks, optionally hiding completed ones."""

        if show_all:
            return list(self.tasks)
        return [t for t in self.tasks if not t.done]


_PRIORITY_STYLES = {"high": "danger", "normal": "info", "low": "muted"}


def _render_tasks(tasks: List[Task]) -> None:
    """Render a list of tasks as a Rich table."""

    table = Table(title="Tasks", title_style="heading")
    table.add_column("ID", justify="right", style="muted")
    table.add_column("✓", justify="center")
    table.add_column("Priority")
    table.add_column("Task")

    for task in tasks:
        mark = "[success]✓[/success]" if task.done else "[muted]·[/muted]"
        style = _PRIORITY_STYLES.get(task.priority, "info")
        text = f"[strike muted]{task.text}[/strike muted]" if task.done else task.text
        table.add_row(str(task.id), mark, f"[{style}]{task.priority}[/{style}]", text)

    console.print(table)


@click.group("notes")
@click.pass_context
def notes_command(ctx: click.Context) -> None:
    """Manage a lightweight local task/notes store."""

    config: Config = ctx.obj
    ctx.obj = TaskStore(config.resolved_notes_path)


@notes_command.command("add")
@click.argument("text", nargs=-1, required=True)
@click.option(
    "--priority",
    "-p",
    type=click.Choice(["low", "normal", "high"]),
    default="normal",
    show_default=True,
)
@click.pass_obj
def notes_add(store: TaskStore, text: tuple[str, ...], priority: str) -> None:
    """Add a new task. TEXT may be several words."""

    task = store.add(" ".join(text), priority=priority)
    print_success(f"added task #{task.id}: {task.text}")


@notes_command.command("list")
@click.option("--all", "-a", "show_all", is_flag=True, help="Include completed tasks.")
@click.pass_obj
def notes_list(store: TaskStore, show_all: bool) -> None:
    """List tasks (open only unless --all is given)."""

    tasks = store.filtered(show_all)
    if not tasks:
        console.print("[muted]No tasks. Add one with[/muted] [info]devkit notes add[/info].")
        return
    _render_tasks(tasks)


@notes_command.command("done")
@click.argument("task_id", type=int)
@click.pass_obj
def notes_done(store: TaskStore, task_id: int) -> None:
    """Mark task TASK_ID as complete."""

    if not store.complete(task_id):
        print_error(f"no task with id {task_id}")
        raise SystemExit(ExitCode.NOT_FOUND)
    print_success(f"completed task #{task_id}")


@notes_command.command("remove")
@click.argument("task_id", type=int)
@click.pass_obj
def notes_remove(store: TaskStore, task_id: int) -> None:
    """Delete task TASK_ID permanently."""

    if not store.remove(task_id):
        print_error(f"no task with id {task_id}")
        raise SystemExit(ExitCode.NOT_FOUND)
    print_success(f"removed task #{task_id}")


@notes_command.command("clear")
@click.option("--done", "done_only", is_flag=True, help="Only remove completed tasks.")
@click.confirmation_option(prompt="Delete tasks from the store?")
@click.pass_obj
def notes_clear(store: TaskStore, done_only: bool) -> None:
    """Remove all tasks (or only completed ones with --done)."""

    removed = store.clear(done_only=done_only)
    if removed == 0:
        print_warning("nothing to remove.")
        return
    print_success(f"removed {removed} task(s).")


__all__ = ["notes_command", "TaskStore", "Task"]
