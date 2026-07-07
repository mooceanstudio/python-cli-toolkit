"""Canonical process exit codes shared across every subcommand.

Keeping the codes in one place makes the toolkit script-friendly: callers can
branch on a stable, documented contract instead of guessing at magic numbers.
"""

from __future__ import annotations

from enum import IntEnum


class ExitCode(IntEnum):
    """Exit codes returned by the ``devkit`` command-line interface."""

    #: Command completed successfully.
    SUCCESS = 0
    #: A generic, unexpected failure occurred.
    FAILURE = 1
    #: The user supplied invalid arguments or options.
    USAGE = 2
    #: A required file or directory could not be found.
    NOT_FOUND = 3
    #: An operation was aborted because it would overwrite existing data.
    CONFLICT = 4


__all__ = ["ExitCode"]
