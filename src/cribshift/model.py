"""Immutable domain models used after input validation."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Tool:
    """A logical tool required by one or more jobs."""

    id: str
    label: str


@dataclass(frozen=True, slots=True)
class Job:
    """One reorderable CNC job and its explicit dependencies."""

    id: str
    label: str
    tools: frozenset[str]
    after: frozenset[str]


@dataclass(frozen=True, slots=True)
class Machine:
    """The magazine state at the start of the planned batch."""

    magazine_capacity: int
    loaded_tools: frozenset[str]
    fixed_tools: frozenset[str]


@dataclass(frozen=True, slots=True)
class Problem:
    """A completely validated CribShift planning problem."""

    schema_version: int
    machine: Machine
    tools: tuple[Tool, ...]
    jobs: tuple[Job, ...]
