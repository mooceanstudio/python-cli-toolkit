"""Configuration handling for the toolkit.

Configuration is resolved with a clear precedence chain so power users can
customise defaults without touching every invocation:

1. Explicit ``--config PATH`` on the command line.
2. The ``DEVKIT_CONFIG`` environment variable.
3. ``./.devkit.json`` in the current working directory (project-local).
4. ``$XDG_CONFIG_HOME/devkit/config.json`` (or ``~/.config/devkit/config.json``).

The file is plain JSON which keeps the toolkit dependency-free across every
supported Python version. Unknown keys are ignored so old config files keep
working after upgrades.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any, Dict, Optional


class ConfigError(Exception):
    """Raised when a configuration file exists but cannot be parsed."""


@dataclass
class Config:
    """Resolved runtime configuration.

    Attributes mirror the tunable defaults exposed by the subcommands. Any of
    them may be overridden per invocation by the relevant command option.
    """

    #: Default number of bytes of entropy for the token generator.
    token_length: int = 32
    #: Default output format for the token generator (``hex``/``base64``/``uuid``).
    token_format: str = "hex"
    #: Location of the on-disk notes/task store.
    notes_path: str = "~/.local/share/devkit/notes.json"
    #: Glob patterns excluded from directory statistics.
    stats_exclude: list[str] = field(
        default_factory=lambda: [".git", "__pycache__", "node_modules", ".venv"]
    )

    @property
    def resolved_notes_path(self) -> Path:
        """Return :attr:`notes_path` expanded to an absolute :class:`Path`."""

        return Path(self.notes_path).expanduser()

    def to_dict(self) -> Dict[str, Any]:
        """Serialise the configuration back to a plain dictionary."""

        return {f.name: getattr(self, f.name) for f in fields(self)}


def _candidate_paths(explicit: Optional[str]) -> list[Path]:
    """Build the ordered list of config paths to probe."""

    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    env_path = os.environ.get("DEVKIT_CONFIG")
    if env_path:
        candidates.append(Path(env_path).expanduser())
    candidates.append(Path.cwd() / ".devkit.json")
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".config"
    candidates.append(base / "devkit" / "config.json")
    return candidates


def load_config(explicit: Optional[str] = None) -> Config:
    """Load configuration from the first existing candidate file.

    Args:
        explicit: An optional path supplied via ``--config`` that takes
            precedence over every other location.

    Returns:
        A :class:`Config` populated with file values layered over the defaults.

    Raises:
        ConfigError: If an explicit path was requested but does not exist, or if
            a discovered file contains malformed JSON.
    """

    known = {f.name for f in fields(Config)}

    if explicit is not None:
        explicit_path = Path(explicit).expanduser()
        if not explicit_path.is_file():
            raise ConfigError(f"config file not found: {explicit_path}")

    for path in _candidate_paths(explicit):
        if not path.is_file():
            continue
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ConfigError(f"invalid JSON in {path}: {exc}") from exc
        if not isinstance(raw, dict):
            raise ConfigError(f"config root must be an object in {path}")
        filtered = {k: v for k, v in raw.items() if k in known}
        return Config(**filtered)

    return Config()


__all__ = ["Config", "ConfigError", "load_config"]
