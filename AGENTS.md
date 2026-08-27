# Project: CribShift

## Product

CribShift is an offline Python CLI that turns CNC job tool requirements, the
current magazine state, fixed tools, and precedence constraints into a
minimum-load job sequence plus operator-facing load/unload sheets.

## Tech stack

- Python 3.11+
- Standard library only at runtime
- pytest, coverage, Ruff, mypy, build, and pip-audit for development gates
- Hatchling for wheel and sdist builds

## Commands

- Full gate: `uv run --no-sync --frozen python scripts/check.py`
- Focused tests: `uv run --no-sync --frozen pytest tests/test_<area>.py`
- Format: `uv run --no-sync --frozen ruff format --check .`
- Lint: `uv run --no-sync --frozen ruff check .`
- Type check: `uv run --no-sync --frozen mypy src tests scripts`
- Build: `uv build`

## Conventions

- Write a failing behavior test before production logic.
- Validate untrusted JSON once at the CLI boundary; internal functions trust
  typed, immutable dataclasses.
- Keep output deterministic: stable ordering, no timestamps, no random IDs.
- Keep runtime dependencies at zero unless the current product cannot be
  completed with the standard library.
- Use snake_case JSON fields and machine-readable diagnostic codes.
- Escape all user-supplied labels in HTML output.

## Public contract

- Exit `0`: feasible plan created.
- Exit `1`: valid input, but no feasible magazine plan exists.
- Exit `2`: invalid input, CLI misuse, or I/O failure.
- Invalid or infeasible input must not create report artifacts.

## Boundaries

- Never parse or execute G-code.
- Never calculate feeds, speeds, tool geometry, or machine safety.
- Never claim that a plan proves a physical setup is safe.
- Never commit credentials, environment files, caches, virtual environments,
  or generated build output.
- Only modify files inside this repository for this project.
