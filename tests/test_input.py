from __future__ import annotations

import json

import pytest

from cribshift.input import InputError, parse_problem
from cribshift.model import Problem


def valid_payload() -> dict[str, object]:
    return {
        "schema_version": 1,
        "machine": {
            "magazine_capacity": 4,
            "loaded_tools": ["T1", "T4"],
            "fixed_tools": ["T4"],
        },
        "tools": [
            {"id": "T1", "label": "6 mm end mill"},
            {"id": "T2", "label": "4 mm drill"},
            {"id": "T3", "label": "Chamfer mill"},
            {"id": "T4", "label": "Touch probe"},
        ],
        "jobs": [
            {
                "id": "bracket",
                "label": "Bracket",
                "tools": ["T1", "T2"],
                "after": [],
            },
            {
                "id": "cover",
                "label": "Cover",
                "tools": ["T1", "T3"],
                "after": ["bracket"],
            },
        ],
    }


def parse(payload: dict[str, object]) -> Problem:
    return parse_problem(json.dumps(payload))


def test_parse_problem_returns_immutable_typed_model() -> None:
    problem = parse(valid_payload())

    assert problem.machine.magazine_capacity == 4
    assert problem.machine.loaded_tools == frozenset({"T1", "T4"})
    assert problem.machine.fixed_tools == frozenset({"T4"})
    assert [tool.id for tool in problem.tools] == ["T1", "T2", "T3", "T4"]
    assert problem.jobs[1].after == frozenset({"bracket"})


def test_duplicate_json_key_is_rejected_with_repair_guidance() -> None:
    raw = '{"schema_version":1,"schema_version":1,"machine":{},"tools":[],"jobs":[]}'

    with pytest.raises(InputError) as raised:
        parse_problem(raw)

    assert raised.value.code == "duplicate_key"
    assert "Remove the duplicate" in raised.value.repair


def test_unknown_job_tool_is_rejected() -> None:
    payload = valid_payload()
    jobs = payload["jobs"]
    assert isinstance(jobs, list)
    jobs[0]["tools"] = ["T99"]

    with pytest.raises(InputError) as raised:
        parse(payload)

    assert raised.value.code == "unknown_tool"
    assert "T99" in str(raised.value)


def test_dependency_cycle_is_rejected() -> None:
    payload = valid_payload()
    jobs = payload["jobs"]
    assert isinstance(jobs, list)
    jobs[0]["after"] = ["cover"]

    with pytest.raises(InputError) as raised:
        parse(payload)

    assert raised.value.code == "dependency_cycle"
    assert "after" in raised.value.repair


@pytest.mark.parametrize(
    ("field", "value", "code"),
    [
        ("id", "bad id", "invalid_id"),
        ("label", "Bracket\u001b[31m", "invalid_label"),
    ],
)
def test_tool_text_contract_rejects_ambiguous_or_terminal_control_text(
    field: str, value: str, code: str
) -> None:
    payload = valid_payload()
    tools = payload["tools"]
    assert isinstance(tools, list)
    tools[0][field] = value

    with pytest.raises(InputError) as raised:
        parse(payload)

    assert raised.value.code == code


def test_problem_limits_are_enforced_before_solver_work() -> None:
    payload = valid_payload()
    jobs = payload["jobs"]
    assert isinstance(jobs, list)
    template = jobs[0]
    jobs[:] = [
        {**template, "id": f"job-{index}", "label": f"Job {index}"}
        for index in range(13)
    ]

    with pytest.raises(InputError) as raised:
        parse(payload)

    assert raised.value.code == "too_many_jobs"
    assert "12" in raised.value.repair
