"""Run CribShift's complete local, CI, and release acceptance gate."""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
VERSION = "0.1.0"
ARTIFACT_NAMES = {"load-sheet.csv", "plan.json", "report.html"}
README_COMMANDS = (
    "uv tool install https://github.com/KanadeK/cribshift/releases/download/"
    "v0.1.0/cribshift-0.1.0-py3-none-any.whl",
    "uv run --no-sync --frozen cribshift plan examples/demo-shop.json --out demo-plan",
    "uv run --no-sync --frozen python scripts/check.py",
)


def run(
    command: Sequence[str | Path],
    *,
    environment: dict[str, str],
    expected: int = 0,
    capture: bool = False,
) -> subprocess.CompletedProcess[str]:
    """Run one argv-only command and enforce its documented exit code."""

    rendered = shlex.join(str(part) for part in command)
    print(f"+ {rendered}", flush=True)
    completed = subprocess.run(
        [str(part) for part in command],
        cwd=ROOT,
        env=environment,
        text=True,
        capture_output=capture,
        check=False,
    )
    if capture:
        if completed.stdout:
            print(completed.stdout, end="", flush=True)
        if completed.stderr:
            print(completed.stderr, end="", file=sys.stderr, flush=True)
    if completed.returncode != expected:
        raise RuntimeError(
            f"expected exit {expected}, got {completed.returncode}: {rendered}"
        )
    return completed


def check_markdown_links() -> None:
    """Reject broken repository-local Markdown links."""

    pattern = re.compile(r"(?<!!)\[[^]]+\]\(([^)]+)\)")
    failures: list[str] = []
    for document in sorted(ROOT.rglob("*.md")):
        if any(part.startswith(".") for part in document.relative_to(ROOT).parts):
            continue
        for target in pattern.findall(document.read_text(encoding="utf-8")):
            clean = target.split("#", maxsplit=1)[0]
            if not clean or "://" in clean or clean.startswith("mailto:"):
                continue
            if not (document.parent / clean).resolve().exists():
                failures.append(f"{document.relative_to(ROOT)} -> {target}")
    if failures:
        raise RuntimeError("broken local Markdown links:\n" + "\n".join(failures))
    print("PASS: local Markdown links", flush=True)


def check_readme_commands() -> None:
    """Keep the public install, demo, and gate commands discoverable."""

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    missing = [command for command in README_COMMANDS if command not in readme]
    if missing:
        raise RuntimeError(f"README is missing command: {missing[0]}")
    print("PASS: README command contract", flush=True)


def source_console() -> Path:
    """Return the console entry point installed by the locked dev environment."""

    name = "cribshift.exe" if os.name == "nt" else "cribshift"
    console = Path(sys.executable).with_name(name)
    if not console.is_file():
        raise RuntimeError("locked environment is missing the cribshift entry point")
    return console


def check_artifact_set(output: Path) -> None:
    actual = {path.name for path in output.iterdir()}
    if actual != ARTIFACT_NAMES:
        raise RuntimeError(
            f"unexpected artifact contract in {output}: {sorted(actual)}"
        )


def check_examples(temporary: Path, environment: dict[str, str]) -> None:
    """Exercise committed success, boundary, and failure inputs through the CLI."""

    console = source_console()
    demo_output = temporary / "demo"
    boundary_output = temporary / "boundary"
    repeat_output = temporary / "demo-repeat"

    run(
        [console, "plan", EXAMPLES / "demo-shop.json", "--out", demo_output],
        environment=environment,
    )
    run(
        [
            console,
            "plan",
            EXAMPLES / "boundary-12-jobs.json",
            "--out",
            boundary_output,
        ],
        environment=environment,
    )
    run(
        [console, "plan", EXAMPLES / "demo-shop.json", "--out", repeat_output],
        environment=environment,
    )

    for output in (demo_output, boundary_output, repeat_output):
        check_artifact_set(output)
    for name in ARTIFACT_NAMES:
        if (demo_output / name).read_bytes() != (repeat_output / name).read_bytes():
            raise RuntimeError(f"repeated demo changed deterministic artifact {name}")

    demo = json.loads((demo_output / "plan.json").read_text(encoding="utf-8"))
    if demo["summary"] != {
        "baseline_tool_loads": 5,
        "loads_saved": 3,
        "optimal": True,
        "tool_loads": 2,
        "tool_unloads": 2,
    }:
        raise RuntimeError("demo no longer proves the documented 5-to-2 result")
    expected_order = [
        "stock-face",
        "bracket-rough",
        "edge-finish",
        "side-pocket",
    ]
    if demo["job_order"] != expected_order:
        raise RuntimeError("demo job order no longer matches the public contract")

    boundary = json.loads((boundary_output / "plan.json").read_text(encoding="utf-8"))
    if (
        len(boundary["steps"]) != 12
        or len(boundary["tool_catalog"]) != 20
        or boundary["machine"]["magazine_capacity"] != 12
    ):
        raise RuntimeError("boundary example did not exercise the 12/20/12 limits")
    for step in boundary["steps"]:
        if not {"T01", "T02"} <= set(step["after"]):
            raise RuntimeError("boundary plan unloaded a fixed tool")

    infeasible_output = temporary / "infeasible"
    infeasible = run(
        [
            console,
            "plan",
            EXAMPLES / "infeasible-fixed-tools.json",
            "--out",
            infeasible_output,
        ],
        environment=environment,
        expected=1,
        capture=True,
    )
    if "error[job_exceeds_capacity]" not in infeasible.stderr or "fix:" not in (
        infeasible.stderr
    ):
        raise RuntimeError("infeasible example lost its actionable diagnostic")
    if infeasible_output.exists():
        raise RuntimeError("infeasible example created artifacts")

    invalid_output = temporary / "invalid"
    invalid = run(
        [
            console,
            "plan",
            EXAMPLES / "invalid-unknown-tool.json",
            "--out",
            invalid_output,
        ],
        environment=environment,
        expected=2,
        capture=True,
    )
    if "error[unknown_tool]" not in invalid.stderr or "DRILL404" not in invalid.stderr:
        raise RuntimeError("invalid example lost its tool-specific repair evidence")
    if invalid_output.exists():
        raise RuntimeError("invalid example created artifacts")
    print("PASS: committed examples and deterministic artifact contract", flush=True)


def check_archives(wheel: Path, source: Path) -> None:
    """Verify the public package surface instead of trusting filenames alone."""

    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
        required = {
            "cribshift/__init__.py",
            "cribshift/cli.py",
            "cribshift/input.py",
            "cribshift/model.py",
            "cribshift/planner.py",
            "cribshift/py.typed",
            "cribshift/render.py",
        }
        if not required <= names:
            raise RuntimeError(f"wheel is missing {sorted(required - names)}")
        if any(name.startswith("tests/") for name in names):
            raise RuntimeError("wheel unexpectedly contains tests")
        metadata_name = next(
            name for name in names if name.endswith(".dist-info/METADATA")
        )
        entries_name = next(
            name for name in names if name.endswith(".dist-info/entry_points.txt")
        )
        metadata = archive.read(metadata_name).decode("utf-8")
        entries = archive.read(entries_name).decode("utf-8")
        if f"Version: {VERSION}" not in metadata:
            raise RuntimeError("wheel metadata has the wrong version")
        if "Requires-Dist:" in metadata:
            raise RuntimeError("wheel unexpectedly has a runtime dependency")
        if "cribshift = cribshift.cli:main" not in entries:
            raise RuntimeError("wheel console entry point is missing")
        if not any(name.endswith(".dist-info/licenses/LICENSE") for name in names):
            raise RuntimeError("wheel license file is missing")

    with tarfile.open(source, "r:gz") as archive:
        names = set(archive.getnames())
        prefix = f"cribshift-{VERSION}/"
        required = {
            f"{prefix}LICENSE",
            f"{prefix}README.md",
            f"{prefix}examples/demo-shop.json",
            f"{prefix}pyproject.toml",
            f"{prefix}src/cribshift/planner.py",
        }
        if not required <= names:
            raise RuntimeError(f"sdist is missing {sorted(required - names)}")
    print("PASS: wheel and sdist contents", flush=True)


def venv_python(environment: Path) -> Path:
    if os.name == "nt":
        return environment / "Scripts" / "python.exe"
    return environment / "bin" / "python"


def venv_console(environment: Path) -> Path:
    if os.name == "nt":
        return environment / "Scripts" / "cribshift.exe"
    return environment / "bin" / "cribshift"


def check_clean_install(
    uv: str, wheel: Path, temporary: Path, environment: dict[str, str]
) -> None:
    """Install only the built wheel and run the formal public entry point."""

    installed = temporary / "installed"
    run(
        [uv, "venv", "--python", sys.executable, installed],
        environment=environment,
    )
    python = venv_python(installed)
    console = venv_console(installed)
    run(
        [uv, "pip", "install", "--offline", "--python", python, wheel],
        environment=environment,
    )
    version = run([console, "--version"], environment=environment, capture=True)
    if version.stdout.strip() != f"cribshift {VERSION}":
        raise RuntimeError("installed console reported the wrong version")

    output = temporary / "installed-demo"
    run(
        [console, "plan", EXAMPLES / "demo-shop.json", "--out", output],
        environment=environment,
    )
    check_artifact_set(output)
    plan = json.loads((output / "plan.json").read_text(encoding="utf-8"))
    if plan["summary"]["tool_loads"] != 2 or not plan["summary"]["optimal"]:
        raise RuntimeError("installed wheel did not produce the exact demo plan")
    print("PASS: clean wheel install and installed entry point", flush=True)


def main() -> int:
    uv = shutil.which("uv")
    if uv is None:
        raise RuntimeError("uv is required; install it from https://docs.astral.sh/uv/")

    environment = os.environ.copy()
    environment.setdefault("UV_CACHE_DIR", str(ROOT / ".uv-cache"))
    with tempfile.TemporaryDirectory(prefix=".cribshift-check-", dir=ROOT) as raw:
        temporary = Path(raw)
        environment["COVERAGE_FILE"] = str(temporary / ".coverage")

        run([uv, "lock", "--check"], environment=environment)
        run(
            [
                sys.executable,
                "-m",
                "ruff",
                "format",
                "--check",
                "src",
                "tests",
                "scripts",
            ],
            environment=environment,
        )
        run(
            [sys.executable, "-m", "ruff", "check", "src", "tests", "scripts"],
            environment=environment,
        )
        run([sys.executable, "-m", "mypy"], environment=environment)
        run(
            [
                sys.executable,
                "-m",
                "coverage",
                "run",
                "--branch",
                "-m",
                "pytest",
                "-q",
                "-p",
                "no:cacheprovider",
                "--basetemp",
                temporary / "pytest",
            ],
            environment=environment,
        )
        run(
            [sys.executable, "-m", "coverage", "report", "-m"],
            environment=environment,
        )
        check_markdown_links()
        check_readme_commands()
        check_examples(temporary, environment)

        distribution = temporary / "dist"
        run([uv, "build", "--out-dir", distribution], environment=environment)
        wheels = list(distribution.glob("*.whl"))
        sources = list(distribution.glob("*.tar.gz"))
        if len(wheels) != 1 or len(sources) != 1:
            raise RuntimeError("build did not create exactly one wheel and one sdist")
        check_archives(wheels[0], sources[0])
        check_clean_install(uv, wheels[0], temporary, environment)

    print(f"CribShift {VERSION} release gate: PASS", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
