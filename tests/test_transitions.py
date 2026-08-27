from __future__ import annotations

import pytest

from cribshift.model import Job, Machine, Problem, Tool
from cribshift.planner import InfeasibleError, baseline_plan, transition_options


def job(job_id: str, tools: set[str], after: set[str] | None = None) -> Job:
    return Job(job_id, job_id.title(), frozenset(tools), frozenset(after or set()))


def problem(
    *,
    capacity: int,
    loaded: set[str],
    fixed: set[str],
    jobs: tuple[Job, ...],
) -> Problem:
    tool_ids = sorted(loaded | fixed | {tool for item in jobs for tool in item.tools})
    return Problem(
        schema_version=1,
        machine=Machine(capacity, frozenset(loaded), frozenset(fixed)),
        tools=tuple(Tool(tool_id, tool_id) for tool_id in tool_ids),
        jobs=jobs,
    )


def test_transition_retains_every_loaded_tool_when_capacity_allows() -> None:
    machine = Machine(4, frozenset({"T1", "T4"}), frozenset({"T4"}))

    transitions = transition_options(
        machine,
        machine.loaded_tools,
        job("bracket", {"T1", "T2"}),
    )

    assert transitions == (
        (
            frozenset(),
            frozenset({"T2"}),
            frozenset({"T1", "T2", "T4"}),
        ),
    )


def test_transition_lists_each_equal_cost_retention_choice() -> None:
    machine = Machine(3, frozenset({"T1", "T2", "T4"}), frozenset({"T4"}))

    transitions = transition_options(
        machine,
        machine.loaded_tools,
        job("engrave", {"T3"}),
    )

    assert transitions == (
        (
            frozenset({"T2"}),
            frozenset({"T3"}),
            frozenset({"T1", "T3", "T4"}),
        ),
        (
            frozenset({"T1"}),
            frozenset({"T3"}),
            frozenset({"T2", "T3", "T4"}),
        ),
    )


def test_baseline_uses_input_order_only_among_ready_jobs() -> None:
    batch = problem(
        capacity=2,
        loaded={"T1"},
        fixed=set(),
        jobs=(
            job("cover", {"T2"}, {"bracket"}),
            job("bracket", {"T1"}),
        ),
    )

    plan = baseline_plan(batch)

    assert plan.order == ("bracket", "cover")


def test_fixed_order_planner_keeps_the_tool_needed_by_the_next_job() -> None:
    batch = problem(
        capacity=3,
        loaded={"F", "A", "B"},
        fixed={"F"},
        jobs=(job("first", {"C"}), job("second", {"B"})),
    )

    plan = baseline_plan(batch)

    assert plan.total_loads == 1
    assert plan.total_unloads == 1
    assert plan.steps[0].after == frozenset({"F", "B", "C"})
    assert plan.steps[1].load == frozenset()


def test_fixed_tools_can_make_an_otherwise_valid_job_infeasible() -> None:
    batch = problem(
        capacity=2,
        loaded={"F"},
        fixed={"F"},
        jobs=(job("wide-cut", {"A", "B"}),),
    )

    with pytest.raises(InfeasibleError) as raised:
        baseline_plan(batch)

    assert raised.value.code == "job_exceeds_capacity"
    assert "wide-cut" in str(raised.value)
    assert "fixed_tools" in raised.value.repair
