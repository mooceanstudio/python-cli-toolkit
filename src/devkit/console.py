"""Shared Rich console helpers.

Every subcommand renders through the singletons defined here so that colour,
theming and *quiet* handling stay consistent. Errors are written to ``stderr``
which keeps ``stdout`` clean for machine-readable output (for example when
piping ``devkit convert`` results into another process).
"""

from __future__ import annotations

from rich.console import Console
from rich.theme import Theme

_THEME = Theme(
    {
        "info": "cyan",
        "success": "bold green",
        "warning": "yellow",
        "danger": "bold red",
        "muted": "dim",
        "heading": "bold magenta",
    }
)

#: Primary console for regular program output.
console = Console(theme=_THEME, highlight=False)

#: Dedicated console for diagnostics so it never pollutes ``stdout``.
err_console = Console(theme=_THEME, stderr=True, highlight=False)


def print_error(message: str) -> None:
    """Print an error message to ``stderr`` with consistent styling."""

    err_console.print(f"[danger]error:[/danger] {message}")


def print_warning(message: str) -> None:
    """Print a warning message to ``stderr`` with consistent styling."""

    err_console.print(f"[warning]warning:[/warning] {message}")


def print_success(message: str) -> None:
    """Print a success message to ``stdout`` with consistent styling."""

    console.print(f"[success]✓[/success] {message}")


__all__ = ["console", "err_console", "print_error", "print_warning", "print_success"]
