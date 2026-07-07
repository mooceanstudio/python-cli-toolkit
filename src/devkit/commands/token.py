"""``devkit token`` - generate cryptographically secure random tokens.

All randomness is sourced from :mod:`secrets`, the standard library's
CSPRNG-backed module, making the output suitable for API keys, session ids and
password seeds. Multiple encodings are supported and tokens can be produced in
batches.
"""

from __future__ import annotations

import base64
import secrets
import string
import uuid
from typing import List

import click

from devkit.config import Config
from devkit.console import console, print_error
from devkit.exit_codes import ExitCode

_ALPHANUMERIC = string.ascii_letters + string.digits


def generate_token(length: int, fmt: str) -> str:
    """Return a single secure token.

    Args:
        length: Number of random bytes of entropy (for ``hex``/``base64``) or
            characters (for ``alnum``). Ignored for ``uuid``.
        fmt: One of ``hex``, ``base64``, ``urlsafe``, ``alnum`` or ``uuid``.

    Raises:
        ValueError: If ``length`` is not positive or ``fmt`` is unknown.
    """

    if fmt == "uuid":
        return str(uuid.uuid4())
    if length <= 0:
        raise ValueError("length must be a positive integer")
    if fmt == "hex":
        return secrets.token_hex(length)
    if fmt == "base64":
        return base64.b64encode(secrets.token_bytes(length)).decode("ascii")
    if fmt == "urlsafe":
        return secrets.token_urlsafe(length)
    if fmt == "alnum":
        return "".join(secrets.choice(_ALPHANUMERIC) for _ in range(length))
    raise ValueError(f"unknown token format: {fmt}")


def generate_batch(count: int, length: int, fmt: str) -> List[str]:
    """Generate ``count`` independent tokens."""

    return [generate_token(length, fmt) for _ in range(count)]


@click.command("token")
@click.option(
    "--length",
    "-l",
    type=click.IntRange(min=1),
    default=None,
    help="Bytes of entropy / characters (config default when omitted).",
)
@click.option(
    "--format",
    "-f",
    "fmt",
    type=click.Choice(["hex", "base64", "urlsafe", "alnum", "uuid"]),
    default=None,
    help="Token encoding (config default when omitted).",
)
@click.option("--count", "-n", type=click.IntRange(min=1), default=1, show_default=True, help="How many tokens to emit.")
@click.pass_obj
def token_command(config: Config, length: int | None, fmt: str | None, count: int) -> None:
    """Generate secure random token(s) using the system CSPRNG."""

    resolved_length = length if length is not None else config.token_length
    resolved_fmt = fmt if fmt is not None else config.token_format

    try:
        tokens = generate_batch(count, resolved_length, resolved_fmt)
    except ValueError as exc:
        print_error(str(exc))
        raise SystemExit(ExitCode.USAGE)

    for token in tokens:
        # Plain echo keeps tokens copy-paste clean and free of ANSI codes.
        click.echo(token)


__all__ = ["token_command", "generate_token", "generate_batch"]
