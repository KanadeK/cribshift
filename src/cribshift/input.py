"""Parse and validate CribShift's untrusted JSON input boundary."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Never

from cribshift.model import Job, Machine, Problem, Tool

MAX_INPUT_BYTES = 1024 * 1024
MAX_JOBS = 12
MAX_TOOLS = 20
MAX_CAPACITY = 12
MAX_LABEL_LENGTH = 120
ID_PATTERN = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}\Z")


class InputError(ValueError):
    """A stable, actionable boundary-validation failure."""

    def __init__(self, code: str, message: str, repair: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.repair = repair

    def __str__(self) -> str:
        return f"{self.code}: {self.message} Repair: {self.repair}"


def _fail(code: str, message: str, repair: str) -> Never:
    raise InputError(code, message, repair)


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            _fail(
                "duplicate_key",
                f"JSON object contains the duplicate key {key!r}.",
                f"Remove the duplicate {key!r} key and keep one value.",
            )
        result[key] = value
    return result


def _object(value: object, location: str) -> dict[str, object]:
    if not isinstance(value, dict):
        _fail(
            "invalid_type",
            f"{location} must be a JSON object.",
            f"Replace {location} with an object using the documented fields.",
        )
    return value


def _fields(value: dict[str, object], expected: set[str], location: str) -> None:
    missing = sorted(expected - value.keys())
    if missing:
        _fail(
            "missing_field",
            f"{location} is missing {missing[0]!r}.",
            f"Add the required {missing[0]!r} field.",
        )
    extra = sorted(value.keys() - expected)
    if extra:
        _fail(
            "unknown_field",
            f"{location} contains unsupported field {extra[0]!r}.",
            f"Remove {extra[0]!r}; schema version 1 rejects unknown fields.",
        )


def _integer(value: object, location: str, minimum: int, maximum: int) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        _fail(
            "invalid_type",
            f"{location} must be an integer.",
            f"Set {location} to a whole number from {minimum} through {maximum}.",
        )
    if not minimum <= value <= maximum:
        _fail(
            "invalid_range",
            f"{location} is {value}, outside {minimum}..{maximum}.",
            f"Set {location} to a value from {minimum} through {maximum}.",
        )
    return value


def _identifier(value: object, location: str) -> str:
    if not isinstance(value, str) or ID_PATTERN.fullmatch(value) is None:
        _fail(
            "invalid_id",
            f"{location} must be a 1-64 character ASCII identifier.",
            f"Use a value such as 'T1' or 'job-1' for {location}.",
        )
    return value


def _label(value: object, location: str) -> str:
    if not isinstance(value, str) or not value.strip():
        _fail(
            "invalid_label",
            f"{location} must be a non-empty string.",
            f"Provide a human-readable label for {location}.",
        )
    if len(value) > MAX_LABEL_LENGTH:
        _fail(
            "invalid_label",
            f"{location} exceeds {MAX_LABEL_LENGTH} characters.",
            f"Shorten {location} to {MAX_LABEL_LENGTH} characters or fewer.",
        )
    if any(ord(character) < 32 or 127 <= ord(character) <= 159 for character in value):
        _fail(
            "invalid_label",
            f"{location} contains a terminal control character.",
            f"Remove control characters from {location}.",
        )
    return value


def _list(value: object, location: str) -> list[object]:
    if not isinstance(value, list):
        _fail(
            "invalid_type",
            f"{location} must be a JSON array.",
            f"Replace {location} with an array.",
        )
    return value


def _id_list(value: object, location: str, *, allow_empty: bool) -> frozenset[str]:
    items = _list(value, location)
    if not allow_empty and not items:
        _fail(
            "empty_list",
            f"{location} must contain at least one tool ID.",
            f"Add the tool IDs required by {location}.",
        )
    parsed = [
        _identifier(item, f"{location}[{index}]") for index, item in enumerate(items)
    ]
    if len(set(parsed)) != len(parsed):
        _fail(
            "duplicate_id",
            f"{location} contains a duplicate ID.",
            f"List each ID only once in {location}.",
        )
    return frozenset(parsed)


def _parse_tools(value: object) -> tuple[Tool, ...]:
    items = _list(value, "tools")
    if not 1 <= len(items) <= MAX_TOOLS:
        code = "too_many_tools" if len(items) > MAX_TOOLS else "empty_tools"
        _fail(
            code,
            f"tools contains {len(items)} entries; schema version 1 allows "
            f"1-{MAX_TOOLS}.",
            f"Provide between 1 and {MAX_TOOLS} unique tools.",
        )
    tools: list[Tool] = []
    seen: set[str] = set()
    for index, raw_tool in enumerate(items):
        location = f"tools[{index}]"
        data = _object(raw_tool, location)
        _fields(data, {"id", "label"}, location)
        tool_id = _identifier(data["id"], f"{location}.id")
        if tool_id in seen:
            _fail(
                "duplicate_tool",
                f"Tool ID {tool_id!r} appears more than once.",
                "Give every tool a unique id.",
            )
        seen.add(tool_id)
        tools.append(Tool(tool_id, _label(data["label"], f"{location}.label")))
    return tuple(tools)


def _parse_jobs(value: object) -> tuple[Job, ...]:
    items = _list(value, "jobs")
    if not 1 <= len(items) <= MAX_JOBS:
        code = "too_many_jobs" if len(items) > MAX_JOBS else "empty_jobs"
        _fail(
            code,
            f"jobs contains {len(items)} entries; schema version 1 allows "
            f"1-{MAX_JOBS}.",
            f"Split the batch so each input contains no more than {MAX_JOBS} jobs.",
        )
    jobs: list[Job] = []
    seen: set[str] = set()
    for index, raw_job in enumerate(items):
        location = f"jobs[{index}]"
        data = _object(raw_job, location)
        _fields(data, {"id", "label", "tools", "after"}, location)
        job_id = _identifier(data["id"], f"{location}.id")
        if job_id in seen:
            _fail(
                "duplicate_job",
                f"Job ID {job_id!r} appears more than once.",
                "Give every job a unique id.",
            )
        seen.add(job_id)
        jobs.append(
            Job(
                id=job_id,
                label=_label(data["label"], f"{location}.label"),
                tools=_id_list(data["tools"], f"{location}.tools", allow_empty=False),
                after=_id_list(data["after"], f"{location}.after", allow_empty=True),
            )
        )
    return tuple(jobs)


def _known_references(problem: Problem) -> None:
    tool_ids = {tool.id for tool in problem.tools}
    job_ids = {job.id for job in problem.jobs}
    for location, references in (
        ("machine.loaded_tools", problem.machine.loaded_tools),
        ("machine.fixed_tools", problem.machine.fixed_tools),
    ):
        _known_ids(references, tool_ids, location, "unknown_tool")
    for job in problem.jobs:
        _known_ids(job.tools, tool_ids, f"job {job.id!r}.tools", "unknown_tool")
        _known_ids(job.after, job_ids, f"job {job.id!r}.after", "unknown_job")
        if job.id in job.after:
            _fail(
                "self_dependency",
                f"Job {job.id!r} lists itself in after.",
                f"Remove {job.id!r} from that job's after list.",
            )


def _known_ids(
    references: Iterable[str], known: set[str], location: str, code: str
) -> None:
    unknown = sorted(set(references) - known)
    if unknown:
        _fail(
            code,
            f"{location} references unknown ID {unknown[0]!r}.",
            f"Define {unknown[0]!r} or remove it from {location}.",
        )


def _acyclic(jobs: tuple[Job, ...]) -> None:
    dependencies = {job.id: job.after for job in jobs}
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(job_id: str) -> None:
        if job_id in visited:
            return
        if job_id in visiting:
            _fail(
                "dependency_cycle",
                f"The job dependency graph contains a cycle through {job_id!r}.",
                "Edit the jobs' after lists so every dependency chain ends.",
            )
        visiting.add(job_id)
        for predecessor in sorted(dependencies[job_id]):
            visit(predecessor)
        visiting.remove(job_id)
        visited.add(job_id)

    for job in jobs:
        visit(job.id)


def parse_problem(raw: str) -> Problem:
    """Parse one UTF-8 JSON document into a validated planning problem."""

    try:
        size = len(raw.encode("utf-8"))
    except UnicodeEncodeError:
        _fail(
            "invalid_encoding",
            "Input contains an invalid Unicode surrogate.",
            "Save the document as valid UTF-8 JSON.",
        )
    if size > MAX_INPUT_BYTES:
        _fail(
            "input_too_large",
            f"Input is {size} bytes; the limit is {MAX_INPUT_BYTES}.",
            "Split the batch or remove unrelated data from the JSON file.",
        )
    try:
        decoded = json.loads(raw, object_pairs_hook=_unique_object)
    except json.JSONDecodeError as error:
        _fail(
            "invalid_json",
            f"JSON syntax error at line {error.lineno}, column {error.colno}.",
            "Fix the JSON syntax and run CribShift again.",
        )
    except RecursionError:
        _fail(
            "invalid_json",
            "JSON nesting is too deep.",
            "Use the flat schema shown in the CribShift documentation.",
        )

    root = _object(decoded, "document")
    _fields(root, {"schema_version", "machine", "tools", "jobs"}, "document")
    if root["schema_version"] != 1 or isinstance(root["schema_version"], bool):
        _fail(
            "unsupported_schema",
            f"schema_version {root['schema_version']!r} is not supported.",
            "Set schema_version to 1.",
        )

    machine_data = _object(root["machine"], "machine")
    _fields(
        machine_data,
        {"magazine_capacity", "loaded_tools", "fixed_tools"},
        "machine",
    )
    machine = Machine(
        magazine_capacity=_integer(
            machine_data["magazine_capacity"],
            "machine.magazine_capacity",
            1,
            MAX_CAPACITY,
        ),
        loaded_tools=_id_list(
            machine_data["loaded_tools"], "machine.loaded_tools", allow_empty=True
        ),
        fixed_tools=_id_list(
            machine_data["fixed_tools"], "machine.fixed_tools", allow_empty=True
        ),
    )
    if len(machine.loaded_tools) > machine.magazine_capacity:
        _fail(
            "magazine_over_capacity",
            "machine.loaded_tools exceeds magazine_capacity.",
            "Remove tools from loaded_tools or increase magazine_capacity.",
        )
    if not machine.fixed_tools <= machine.loaded_tools:
        _fail(
            "fixed_tool_not_loaded",
            "Every fixed tool must also appear in loaded_tools.",
            "Add fixed tools to loaded_tools or remove them from fixed_tools.",
        )

    problem = Problem(
        schema_version=1,
        machine=machine,
        tools=_parse_tools(root["tools"]),
        jobs=_parse_jobs(root["jobs"]),
    )
    _known_references(problem)
    _acyclic(problem.jobs)
    return problem


def load_problem(path: Path) -> Problem:
    """Read a bounded UTF-8 file and return its validated problem."""

    raw = path.read_bytes()
    if len(raw) > MAX_INPUT_BYTES:
        _fail(
            "input_too_large",
            f"Input is {len(raw)} bytes; the limit is {MAX_INPUT_BYTES}.",
            "Split the batch or remove unrelated data from the JSON file.",
        )
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        _fail(
            "invalid_encoding",
            "Input is not valid UTF-8.",
            "Save the document as UTF-8 JSON and run CribShift again.",
        )
    return parse_problem(text)
