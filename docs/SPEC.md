# Spec: CribShift v0.1.0

## Assumptions

1. The target user is a small-shop CNC programmer or operator preparing one
   batch on one machine with a finite automatic tool magazine.
2. The user already reviewed tool identities and job requirements; CribShift
   does not infer them from G-code.
3. A tool load is the primary optimization cost. Unloads are reported and used
   as a deterministic secondary cost.
4. Jobs may be reordered only when their explicit `after` constraints allow it.
5. The v0.1.0 exact solver is intentionally bounded to small batches so an
   `optimal` result means exact within the declared model, not heuristic.
6. The user's autonomous authorization permits routine product decisions, so
   there are no open questions blocking implementation.

## Objective

Build an offline CLI that accepts a versioned JSON batch, validates it, computes
an exact minimum-load precedence-valid job sequence, and writes deterministic
JSON, CSV, and script-free HTML artifacts. A user must be able to demonstrate
the value in under 60 seconds with a bundled example.

## Input contract

```json
{
  "schema_version": 1,
  "machine": {
    "magazine_capacity": 4,
    "loaded_tools": ["T1", "T4"],
    "fixed_tools": ["T4"]
  },
  "tools": [
    {"id": "T1", "label": "6 mm end mill"},
    {"id": "T2", "label": "4 mm drill"}
  ],
  "jobs": [
    {"id": "bracket", "label": "Bracket", "tools": ["T1", "T2"], "after": []}
  ]
}
```

Boundary limits:

- UTF-8 JSON, at most 1 MiB.
- Exactly schema version `1`; duplicate JSON object keys are invalid.
- 1-12 jobs, 1-20 tools, magazine capacity 1-12.
- IDs are unique ASCII identifiers matching `[A-Za-z][A-Za-z0-9_.-]{0,63}`.
- Labels are non-empty strings of at most 120 Unicode characters and cannot
  contain terminal control characters.
- `loaded_tools` and `fixed_tools` contain known unique tool IDs;
  `fixed_tools` is a subset of `loaded_tools`.
- Every job references known unique tools and known unique predecessor jobs.
- Self-dependencies and dependency cycles are invalid.

## Feasibility model

- Every fixed tool remains in the magazine for the whole plan.
- Before a job runs, all of its required tools must be loaded.
- Other loaded tools may remain when capacity permits.
- Tools are never preloaded merely for a future job; doing so cannot reduce the
  number of loads and would make operator sheets less direct.
- A valid batch is infeasible when a job's required tools plus fixed tools
  exceed magazine capacity.

## Optimization contract

The exact solver explores reachable `(completed jobs, magazine state)` pairs
under precedence constraints, with a hard v0.1.0 budget of 50,000 unique search
states. It fails explicitly with repair guidance when a dense batch exceeds that
budget; it never silently substitutes a heuristic. Accepted plans are ranked by:

1. fewest tool loads;
2. fewest tool unloads;
3. lexicographically smallest job ID sequence;
4. lexicographically smallest magazine-state sequence.

The report also computes a deterministic baseline: repeatedly choose the first
ready job in input order and make locally minimal transitions. The comparison
is evidence for the example, not part of optimality.

## Commands

```text
cribshift plan INPUT.json --out OUTPUT_DIR
cribshift --version
```

Exit codes:

- `0`: feasible plan and all artifacts written.
- `1`: structurally infeasible valid batch; diagnostics printed and no artifacts
  created.
- `2`: invalid input, exact-search budget exceeded, CLI misuse, or I/O failure;
  repair guidance is printed. Validation and search failures occur before any
  output write; a filesystem failure can interrupt an update to an existing
  output directory.

## Outputs

- `plan.json`: versioned machine-readable result, objective totals, baseline,
  job order, magazine states, and transition steps.
- `load-sheet.csv`: one operator-readable row per job with before/unload/load/
  after tool IDs.
- `report.html`: standalone, script-free report with escaped user labels,
  summary, comparison, and the complete transition table.

All output is deterministic and contains no timestamp, random ID, absolute
input path, or telemetry.

## Project structure

```text
src/cribshift/       Runtime package and CLI
tests/               Unit and integration behavior tests
examples/            Success, boundary, infeasible, and invalid inputs
docs/                Research, specification, troubleshooting, release notes
scripts/check.py     Single local and CI acceptance gate
tasks/               Plan and progress checklist
.github/workflows/   CI and tag-triggered Release automation
```

## Code style

```python
@dataclass(frozen=True, slots=True)
class Job:
    id: str
    label: str
    tools: frozenset[str]
    after: frozenset[str]
```

Use immutable typed models, small pure functions, explicit domain exceptions,
and stable sorted serialization. Validate only at external boundaries.

## Testing strategy

- Unit tests: validation, transitions, precedence, tie-breaking, renderers.
- Independent oracle test: enumerate a small batch's valid orders and magazine
  choices to prove the solver's optimum.
- Integration tests: installed console entry point, success artifacts, boundary
  case, infeasible exit `1`, invalid exit `2`, and no-artifact guarantees.
- Release gate: format, lint, strict types, tests with branch coverage, examples,
  deterministic rerun, wheel/sdist build, package inspection, clean wheel
  install, and installed CLI run.

## Threat model

The only trust boundary is a local untrusted JSON file plus CLI paths. Assets are
availability, filesystem integrity, and trustworthy reports. Abuse cases are
oversized or deeply malformed JSON, duplicate keys, control characters, HTML
injection through labels, path/type errors, and state explosion. Mitigations are
the input size and problem bounds above, a 50,000-state search budget, boundary
validation, HTML escaping, no shell execution, no network/runtime dependencies,
and fail-fast diagnostics.

## Boundaries

- Always: preserve determinism, validate external input once, escape HTML,
  retain complete failure-path tests, run the full gate before release.
- Routine autonomous decisions: development dependencies, CI details, report
  styling, fixture wording, and internal module layout within this spec.
- Never: execute G-code, access a controller, calculate machining parameters,
  silently fall back to a heuristic, swallow errors, or claim physical safety.

## Success criteria

1. The demo input produces a provably optimal plan and three inspectable
   artifacts in under 60 seconds after install.
2. Boundary and invalid examples exercise documented exit codes and repair text.
3. `scripts/check.py` proves the complete local release gate and is the command
   CI executes.
4. A clean environment installs the built wheel and runs the official command.
5. README covers problem, users, install, 60-second quick start, input/output,
   limits, and troubleshooting.
6. GitHub repository, CI, annotated `v0.1.0` tag, non-draft Release, assets,
   public access, remote clean install, contributor identity, and Gmail delivery
   satisfy the controlling goal's Definition of Done.

## Known v0.1.0 limitations

- One machine and one tool magazine.
- At most 12 jobs, 20 tools, and 12 magazine pockets.
- At most 50,000 unique exact-search states; add genuine `after` constraints or
  split a dense batch when this budget is exceeded.
- Tool loads are treated as equal cost; no per-tool loading time or pocket
  position cost.
- No due dates, setup families, parallel machines, tool life, duplicate physical
  copies, G-code parsing, feeds/speeds, geometry, or controller integration.
- An optimal plan is optimal only for the declared model and reviewed input; it
  is not a machine-safety certificate.
