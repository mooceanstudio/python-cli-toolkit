# devkit — Python CLI Toolkit

[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![Built with Click](https://img.shields.io/badge/CLI-Click%208-orange.svg)](https://click.palletsprojects.com/)
[![Rich output](https://img.shields.io/badge/output-Rich-purple.svg)](https://rich.readthedocs.io/)
[![Tests](https://img.shields.io/badge/tests-51%20passing-brightgreen.svg)](#testing)
[![Coverage](https://img.shields.io/badge/coverage-92%25-brightgreen.svg)](#testing)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](#license)

A feature-rich, **pip-installable** command-line toolkit that bundles the little
developer-productivity utilities you reach for every day into a single, polished
binary. Built with [Click](https://click.palletsprojects.com/) for ergonomic
argument parsing and [Rich](https://rich.readthedocs.io/) for beautiful coloured
output — packaged, tested, and ready to drop into any workflow.

```
$ devkit --help
Usage: devkit [OPTIONS] COMMAND [ARGS]...

  devkit - a feature-rich developer productivity toolkit.

Commands:
  convert  Convert SOURCE between JSON and CSV.
  notes    Manage a lightweight local task/notes store.
  rename   Bulk-rename FILES (previews by default).
  stats    Summarise file counts and sizes under DIRECTORY.
  token    Generate secure random token(s) using the system CSPRNG.
```

---

## Why it stands out

- **One binary, five focused tools** — no more scattered shell snippets.
- **Safe by default** — the bulk renamer previews every change and refuses to
  proceed on a collision; destructive `notes clear` asks for confirmation.
- **Script-friendly** — machine-readable payloads go to `stdout`, diagnostics to
  `stderr`, and every command returns a **documented, stable exit code**.
- **Configurable** — layer defaults from a JSON config file discovered via a
  clear precedence chain, or override per invocation.
- **Genuinely tested** — 51 `pytest` cases driven through Click's `CliRunner`,
  covering happy paths, edge cases and exit codes (92% line/branch coverage).

---

## Features at a glance

| Command  | What it does                                                        | Highlights                                             |
| -------- | ------------------------------------------------------------------- | ------------------------------------------------------ |
| `stats`  | Recursively summarise a directory tree                              | Per-extension size table, share %, largest-files list  |
| `rename` | Bulk-rename files with regex / prefix / suffix / case / numbering   | `--dry-run` preview by default, collision detection    |
| `convert`| Convert between JSON and CSV                                        | Auto-detects direction, stdin/stdout piping, nesting   |
| `token`  | Generate cryptographically secure tokens                           | `hex` / `base64` / `urlsafe` / `alnum` / `uuid`, batch |
| `notes`  | A local task/notes store persisted as JSON                         | Add, list, complete, remove, clear, priorities         |

---

## Tech stack

- **Python 3.9+** — pure standard library plus two well-known dependencies.
- **[Click 8](https://click.palletsprojects.com/)** — command groups, options,
  validation, shell-friendly help.
- **[Rich](https://rich.readthedocs.io/)** — themed tables and coloured output.
- **[pytest](https://docs.pytest.org/) + pytest-cov** — the test and coverage
  harness.
- **setuptools / `pyproject.toml`** — PEP 621 packaging with a `console_scripts`
  entry point (`devkit`).

---

## Installation

The toolkit installs like any standard Python package.

```bash
# 1. Clone
git clone https://github.com/mooceanstudio/python-cli-toolkit.git
cd python-cli-toolkit

# 2. Create an isolated environment
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 3. Install (editable + dev extras for running the tests)
pip install -e ".[dev]"

# 4. Verify
devkit --version
```

The install exposes a `devkit` executable on your `PATH`. You can also run it
without installing the script via `python -m devkit`.

---

## Usage

Every command supports `-h/--help`, and the root command accepts a global
`--config PATH`.

### `devkit stats` — directory statistics

```bash
devkit stats ./src --top 10 --exclude "*.min.js"
```

```
         Directory report: proj
┏━━━━━━━━━━━┳━━━━━━━┳━━━━━━━━━┳━━━━━━━━┓
┃ Extension ┃ Files ┃    Size ┃  Share ┃
┡━━━━━━━━━━━╇━━━━━━━╇━━━━━━━━━╇━━━━━━━━┩
│ .bin      │     1 │ 2.9 KiB │  99.5% │
│ .py       │     1 │     9 B │   0.3% │
│ .md       │     1 │     6 B │   0.2% │
└───────────┴───────┴─────────┴────────┘
Totals: 3 files, 1 dirs, 2.9 KiB
```

### `devkit rename` — safe bulk renaming

Previews by default; add `--apply` to commit.

```bash
# Preview: normalise names to snake_case and add a zero-padded counter
devkit rename *.JPG --case snake --number --number-width 3

# Regex substitution on the file stem (supports back-references)
devkit rename IMG_*.jpg --pattern "IMG_(\d+)" --replace "photo_\1" --apply
```

```
              Rename plan
┏━━━━━━━━━━━━━━━━┳━━━┳━━━━━━━━━━━━━━━━┓
┃ From           ┃   ┃ To             ┃
┡━━━━━━━━━━━━━━━━╇━━━╇━━━━━━━━━━━━━━━━┩
│ My Photo 1.JPG │ → │ my_photo_1.JPG │
│ My Photo 2.JPG │ → │ my_photo_2.JPG │
└────────────────┴───┴────────────────┘

Dry run: 2 file(s) would be renamed. Re-run with --apply to commit.
```

Transformations run in a fixed order — regex → case fold → sequential number →
prefix/suffix — and the plan is aborted (exit code `4`) if two files would land
on the same name or clobber an unrelated existing file.

### `devkit convert` — JSON ⇄ CSV

Direction is inferred from file extensions, or forced with `--from`/`--to`.
Reads `stdin` and writes `stdout` when no paths are given, so it composes in
pipelines.

```bash
# File to file
devkit convert people.json --to csv -o people.csv

# Pipe JSON in, get CSV out
echo '[{"name":"Ada","lang":"py"}]' | devkit convert --from json --to csv
```

```
name,lang,extra
Ada,py,
Lin,c,true
```

Nested values are JSON-encoded into a single cell and the CSV header is the
union of all record keys, so heterogeneous rows convert losslessly.

### `devkit token` — secure token generator

All randomness comes from Python's `secrets` CSPRNG.

```bash
devkit token                                  # 32-byte hex token (config default)
devkit token --format uuid                     # random UUID4
devkit token --format urlsafe --length 24      # URL-safe token
devkit token --format alnum --length 16 -n 5   # five 16-char alphanumeric tokens
```

### `devkit notes` — local task store

A tiny, transparent JSON-backed to-do list.

```bash
devkit notes add "Ship the release" --priority high
devkit notes add "Reply to client email"
devkit notes list            # open tasks only
devkit notes done 1          # mark complete
devkit notes list --all      # include completed
devkit notes remove 2
devkit notes clear --done    # drop completed tasks (asks to confirm)
```

```
                    Tasks
┏━━━━┳━━━┳━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━┓
┃ ID ┃ ✓ ┃ Priority ┃ Task                  ┃
┡━━━━╇━━━╇━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━┩
│  1 │ ✓ │ high     │ Ship the release      │
│  2 │ · │ normal   │ Reply to client email │
└────┴───┴──────────┴───────────────────────┘
```

---

## Configuration

`devkit` resolves configuration from the first of these that exists:

1. `--config PATH` on the command line
2. the `DEVKIT_CONFIG` environment variable
3. `./.devkit.json` (project-local)
4. `$XDG_CONFIG_HOME/devkit/config.json` (or `~/.config/devkit/config.json`)

Copy [`config.example.json`](config.example.json) to get started:

```json
{
  "token_length": 32,
  "token_format": "hex",
  "notes_path": "~/.local/share/devkit/notes.json",
  "stats_exclude": [".git", "__pycache__", "node_modules", ".venv", "dist"]
}
```

Unknown keys are ignored, so config files stay forward-compatible across
upgrades.

---

## Exit codes

Commands return stable, documented exit codes so they slot cleanly into scripts:

| Code | Name        | Meaning                                        |
| ---- | ----------- | ---------------------------------------------- |
| `0`  | `SUCCESS`   | Command completed successfully                 |
| `1`  | `FAILURE`   | A generic, unexpected failure                  |
| `2`  | `USAGE`     | Invalid arguments/options or malformed input   |
| `3`  | `NOT_FOUND` | A required file, directory or task was missing |
| `4`  | `CONFLICT`  | Aborted to avoid overwriting existing data     |

---

## Testing

The suite runs entirely offline and exercises the CLI through Click's
`CliRunner` as well as the underlying helpers.

```bash
pip install -e ".[dev]"
pytest                 # run everything
pytest --cov           # with a coverage report
```

Expected result:

```
51 passed
TOTAL coverage 92%
```

---

## Project structure

```
python-cli-toolkit/
├── pyproject.toml            # PEP 621 packaging + console_scripts entry point
├── config.example.json       # sample configuration
├── README.md
├── LICENSE
├── src/
│   └── devkit/
│       ├── __init__.py
│       ├── __main__.py       # enables `python -m devkit`
│       ├── cli.py            # root Click group, wires up subcommands + config
│       ├── config.py         # JSON config discovery + precedence
│       ├── console.py        # shared Rich consoles and helpers
│       ├── exit_codes.py     # canonical process exit codes
│       └── commands/
│           ├── stats.py      # directory statistics
│           ├── rename.py     # bulk renamer with dry-run
│           ├── convert.py    # JSON/CSV converter
│           ├── token.py      # secure token generator
│           └── notes.py      # local task/notes store
└── tests/
    ├── conftest.py           # shared fixtures
    ├── test_cli.py
    ├── test_stats.py
    ├── test_rename.py
    ├── test_convert.py
    ├── test_token.py
    └── test_notes.py
```

---

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 mooceanstudio.
