# Contributing to emu32

Report bugs with the version, operating system, selected program mode, smallest source
program, and expected and actual results.

## Setup and verification

Use Python 3.11 or newer.

```bash
python -m venv .venv
python -m pip install -e ".[dev]"
```

Activate the virtual environment before installing dependencies, or use its Python
executable directly. On Windows it is .venv/Scripts/python.exe, and on Linux it is
.venv/bin/python.

## Code style

Ruff defines the Python conventions in pyproject.toml. Run the formatter and checks.

```bash
python -m ruff format .
python -m ruff check .
python scripts/check_repo_rules.py
```

Formatting changes should have their own clearly labelled commit when they alter
otherwise unrelated code. Keep functional changes small and test new parser, CPU,
debugger and security behavior.

See [VERIFICATION.md](VERIFICATION.md) for the checks performed for this version.

## Changes and documentation

Update README, FLOW, ARCHITECTURE and SECURITY whenever behavior changes. Record
non-trivial decisions and alternatives in DECISIONS and add a dated CHANGELOG entry.
Use conventional commit messages and include affected docs with the implementation.
Run the checks before pushing. Keep pushed history intact.

## Attribution and license

emu32 is created by Kareemullah and Umar. Contributions are submitted under the existing
[GPL-2.0-or-later license](LICENSE). Current project credits name the two creators.
Retain third-party copyright and license notices for the work they cover.
