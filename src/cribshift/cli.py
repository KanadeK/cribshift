"""CribShift command-line interface."""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from cribshift import __version__
from cribshift.input import InputError, load_problem
from cribshift.planner import (
    InfeasibleError,
    PlanningError,
    SearchLimitError,
    baseline_plan,
    optimize_plan,
)
from cribshift.render import render_artifacts


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cribshift",
        description="Plan exact minimum-load CNC tool-magazine job sequences.",
    )
    parser.add_argument("--version", action="store_true", help="show the version")
    commands = parser.add_subparsers(dest="command")
    plan = commands.add_parser("plan", help="build a load plan from batch JSON")
    plan.add_argument("input", type=Path, help="versioned batch JSON file")
    plan.add_argument("--out", type=Path, required=True, help="artifact directory")
    return parser


def _error(error: InputError | PlanningError, exit_code: int) -> int:
    print(f"error[{error.code}]: {error.message}", file=sys.stderr)
    print(f"fix: {error.repair}", file=sys.stderr)
    return exit_code


def _write_artifacts(output: Path, artifacts: dict[str, bytes]) -> None:
    if output.exists() and not output.is_dir():
        raise NotADirectoryError(f"output path is not a directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix=f".{output.name}-", dir=output.parent
    ) as temporary:
        staged = Path(temporary)
        for name, content in artifacts.items():
            (staged / name).write_bytes(content)
        output.mkdir(exist_ok=True)
        for name in artifacts:
            os.replace(staged / name, output / name)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return its documented process exit code."""

    parser = _parser()
    arguments = parser.parse_args(argv)
    if arguments.version:
        print(f"cribshift {__version__}")
        return 0
    if arguments.command is None:
        parser.error("a command is required")

    input_path: Path = arguments.input
    output_path: Path = arguments.out
    try:
        problem = load_problem(input_path)
        baseline = baseline_plan(problem)
        optimized = optimize_plan(problem)
        artifacts = render_artifacts(problem, optimized, baseline)
        _write_artifacts(output_path, artifacts)
    except InputError as error:
        return _error(error, 2)
    except InfeasibleError as error:
        return _error(error, 1)
    except SearchLimitError as error:
        return _error(error, 2)
    except OSError as error:
        failed_path = error.filename or input_path
        reason = error.strerror or "filesystem operation failed"
        print(f"error[io_error]: {failed_path}: {reason}", file=sys.stderr)
        print(
            "fix: Check the input and output paths and filesystem permissions.",
            file=sys.stderr,
        )
        return 2

    print(f"Created {len(artifacts)} artifacts in {output_path}")
    return 0
