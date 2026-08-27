"""Deterministic tool-magazine transitions and fixed-order planning."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

from cribshift.model import Job, Machine, Problem

TransitionOption = tuple[frozenset[str], frozenset[str], frozenset[str]]


class InfeasibleError(RuntimeError):
    """A valid problem that cannot fit one or more jobs in the magazine."""

    def __init__(self, code: str, message: str, repair: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.repair = repair

    def __str__(self) -> str:
        return f"{self.code}: {self.message} Repair: {self.repair}"


@dataclass(frozen=True, slots=True)
class PlanStep:
    """One job and the magazine transition immediately before it."""

    index: int
    job_id: str
    before: frozenset[str]
    unload: frozenset[str]
    load: frozenset[str]
    after: frozenset[str]


@dataclass(frozen=True, slots=True)
class Plan:
    """A complete deterministic plan for one job order."""

    order: tuple[str, ...]
    steps: tuple[PlanStep, ...]
    total_loads: int
    total_unloads: int


@dataclass(frozen=True, slots=True)
class _Candidate:
    loads: int
    unloads: int
    steps: tuple[PlanStep, ...]
    magazine_signature: tuple[tuple[str, ...], ...]

    @property
    def rank(self) -> tuple[int, int, tuple[tuple[str, ...], ...]]:
        return self.loads, self.unloads, self.magazine_signature


def transition_options(
    machine: Machine, current: frozenset[str], job: Job
) -> tuple[TransitionOption, ...]:
    """Return every minimum-immediate-change state that can run ``job``."""

    mandatory = job.tools | machine.fixed_tools
    load = mandatory - current
    combined = current | mandatory
    if len(combined) <= machine.magazine_capacity:
        return ((frozenset(), load, combined),)

    optional = sorted(current - mandatory)
    retained_count = machine.magazine_capacity - len(mandatory)
    options: list[TransitionOption] = []
    for retained_items in combinations(optional, retained_count):
        after = mandatory | frozenset(retained_items)
        options.append((current - after, load, after))
    return tuple(options)


def _assert_feasible(problem: Problem) -> None:
    capacity = problem.machine.magazine_capacity
    fixed = problem.machine.fixed_tools
    for job in problem.jobs:
        mandatory = job.tools | fixed
        if len(mandatory) > capacity:
            overflow = len(mandatory) - capacity
            raise InfeasibleError(
                "job_exceeds_capacity",
                f"Job {job.id!r} needs {len(mandatory)} simultaneous magazine "
                f"slots, but capacity is {capacity}.",
                f"Free {overflow} slot(s) by removing tools from fixed_tools, "
                "split the job, or plan it on a larger magazine.",
            )


def _baseline_order(problem: Problem) -> tuple[str, ...]:
    completed: set[str] = set()
    order: list[str] = []
    while len(order) < len(problem.jobs):
        ready = next(
            job
            for job in problem.jobs
            if job.id not in completed and job.after <= completed
        )
        order.append(ready.id)
        completed.add(ready.id)
    return tuple(order)


def _extend_candidate(
    candidate: _Candidate,
    index: int,
    job: Job,
    before: frozenset[str],
    option: TransitionOption,
) -> _Candidate:
    unload, load, after = option
    step = PlanStep(
        index=index,
        job_id=job.id,
        before=before,
        unload=unload,
        load=load,
        after=after,
    )
    return _Candidate(
        loads=candidate.loads + len(load),
        unloads=candidate.unloads + len(unload),
        steps=(*candidate.steps, step),
        magazine_signature=(*candidate.magazine_signature, tuple(sorted(after))),
    )


def _plan_order(problem: Problem, order: tuple[str, ...]) -> Plan:
    jobs_by_id = {job.id: job for job in problem.jobs}
    initial = problem.machine.loaded_tools
    candidates: dict[frozenset[str], _Candidate] = {initial: _Candidate(0, 0, (), ())}

    for index, job_id in enumerate(order, start=1):
        job = jobs_by_id[job_id]
        next_candidates: dict[frozenset[str], _Candidate] = {}
        for before, candidate in candidates.items():
            for option in transition_options(problem.machine, before, job):
                extended = _extend_candidate(candidate, index, job, before, option)
                after = option[2]
                previous = next_candidates.get(after)
                if previous is None or extended.rank < previous.rank:
                    next_candidates[after] = extended
        candidates = next_candidates

    winner = min(candidates.values(), key=lambda candidate: candidate.rank)
    return Plan(
        order=order,
        steps=winner.steps,
        total_loads=winner.loads,
        total_unloads=winner.unloads,
    )


def baseline_plan(problem: Problem) -> Plan:
    """Plan the stable input-order baseline with optimal magazine retention."""

    _assert_feasible(problem)
    return _plan_order(problem, _baseline_order(problem))
