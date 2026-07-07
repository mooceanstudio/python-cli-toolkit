"""Top-level Click application wiring every subcommand together.

The root group is responsible for loading configuration and stashing it on the
Click context object so subcommands can pull shared defaults via
``@click.pass_obj``.
"""

from __future__ import annotations

from typing import Optional

import click

from devkit import __version__
from devkit.commands.convert import convert_command
from devkit.commands.notes import notes_command
from devkit.commands.rename import rename_command
from devkit.commands.stats import stats_command
from devkit.commands.token import token_command
from devkit.config import ConfigError, load_config
from devkit.console import print_error
from devkit.exit_codes import ExitCode

_EPILOG = """\
\b
Examples:
  devkit stats ./src --top 10
  devkit rename *.jpeg --pattern IMG --replace photo --apply
  devkit convert data.json --to csv -o data.csv
  devkit token --format urlsafe --length 24
  devkit notes add "Ship the release" --priority high

Run 'devkit COMMAND --help' for command-specific options.
"""


@click.group(
    context_settings={"help_option_names": ["-h", "--help"]},
    epilog=_EPILOG,
)
@click.version_option(__version__, "-V", "--version", prog_name="devkit")
@click.option(
    "--config",
    "config_path",
    type=click.Path(dir_okay=False),
    default=None,
    metavar="PATH",
    help="Path to a JSON config file (overrides auto-discovery).",
)
@click.pass_context
def cli(ctx: click.Context, config_path: Optional[str]) -> None:
    """devkit - a feature-rich developer productivity toolkit.

    A collection of fast, scriptable utilities for everyday development chores:
    directory statistics, bulk renaming, JSON/CSV conversion, secure token
    generation and a local task store.
    """

    try:
        ctx.obj = load_config(config_path)
    except ConfigError as exc:
        print_error(str(exc))
        raise SystemExit(ExitCode.USAGE)


cli.add_command(stats_command)
cli.add_command(rename_command)
cli.add_command(convert_command)
cli.add_command(token_command)
cli.add_command(notes_command)


def main() -> None:
    """Console-script entry point declared in ``pyproject.toml``."""

    cli()  # pylint: disable=no-value-for-parameter


if __name__ == "__main__":  # pragma: no cover
    main()
