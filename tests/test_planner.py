from __future__ import annotations

from itertools import combinations, permutations

import pytest

import cribshift.planner as planner_module
from cribshift.model import Job, Machine, Problem, Tool
from cribshift.planner import SearchLimitError, baseline_plan, optimize_plan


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


def oracle_transitions(
    current: frozenset[str],
    required: frozenset[str],
    fixed: frozenset[str],
    capacity: int,
) -> tuple[frozenset[str], ...]:
    mandatory = required | fixed
    combined = current | mandatory
    if len(combined) <= capacity:
        return (combined,)
    keep_count = capacity - len(mandatory)
    optional = sorted(current - mandatory)
    return tuple(
        mandatory | frozenset(retained)
        for retained in combinations(optional, keep_count)
    )


def oracle_rank(batch: Problem) -> tuple[int, int, tuple[str, ...]]:
    best: tuple[int, int, tuple[str, ...]] | None = None
    for ordered_jobs in permutations(batch.jobs):
        completed: set[str] = set()
        valid_order = True
        for item in ordered_jobs:
            if not item.after <= completed:
                valid_order = False
                break
            completed.add(item.id)
        if not valid_order:
            continue
        states: dict[frozenset[str], tuple[int, int]] = {
            batch.machine.loaded_tools: (0, 0)
        }
        for item in ordered_jobs:
            next_states: dict[frozenset[str], tuple[int, int]] = {}
            for current, cost in states.items():
                for after in oracle_transitions(
                    current,
                    item.tools,
                    batch.machine.fixed_tools,
                    batch.machine.magazine_capacity,
                ):
                    candidate = (
                        cost[0] + len(after - current),
                        cost[1] + len(current - after),
                    )
                    previous = next_states.get(after)
                    if previous is None or candidate < previous:
                        next_states[after] = candidate
            states = next_states
        loads, unloads = min(states.values())
        rank = (loads, unloads, tuple(item.id for item in ordered_jobs))
        if best is None or rank < best:
            best = rank
    assert best is not None
    return best


def test_optimizer_matches_an_independent_exhaustive_oracle() -> None:
    batch = problem(
        capacity=3,
        loaded={"A", "B", "C"},
        fixed=set(),
        jobs=(
            job("j1", {"D", "E"}),
            job("j2", {"A", "B"}),
            job("j3", {"D"}, {"j2"}),
            job("j4", {"C", "E"}, {"j1"}),
        ),
    )

    optimized = optimize_plan(batch)
    expected = oracle_rank(batch)

    assert (
        optimized.total_loads,
        optimized.total_unloads,
        optimized.order,
    ) == expected
    assert optimized.total_loads == 2
    assert optimized.total_loads < baseline_plan(batch).total_loads
    completed: set[str] = set()
    jobs_by_id = {item.id: item for item in batch.jobs}
    for job_id in optimized.order:
        assert jobs_by_id[job_id].after <= completed
        completed.add(job_id)


def test_optimizer_uses_job_id_order_as_the_observable_tie_break() -> None:
    batch = problem(
        capacity=2,
        loaded={"T1", "T2"},
        fixed=set(),
        jobs=(job("zulu", {"T1"}), job("alpha", {"T2"})),
    )

    optimized = optimize_plan(batch)

    assert optimized.total_loads == 0
    assert optimized.order == ("alpha", "zulu")


def test_optimizer_fails_explicitly_instead_of_switching_to_a_heuristic(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    batch = problem(
        capacity=2,
        loaded={"T1"},
        fixed=set(),
        jobs=(job("one", {"T2"}), job("two", {"T1"})),
    )
    monkeypatch.setattr(planner_module, "MAX_SEARCH_STATES", 1)

    with pytest.raises(SearchLimitError) as raised:
        optimize_plan(batch)

    assert raised.value.code == "search_limit"
    assert "after" in raised.value.repair
    assert "split" in raised.value.repair
