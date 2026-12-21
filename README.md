# CribShift

**Exact CNC tool-magazine batch sequencing with operator-ready load sheets.**

CribShift takes one reviewed CNC batch, finds the precedence-valid job order
that uses the fewest tool loads, and writes deterministic JSON, CSV, and
script-free HTML. It is an offline, zero-runtime-dependency CLI for small shops
that know which tools each job needs but want to reduce manual magazine swaps.

> [!IMPORTANT]
> CribShift does not parse G-code, calculate feeds or speeds, control a machine,
> or certify a setup as safe. An operator must review the declared tools and the
> generated load sheet.

## The problem

A batch can fit job-by-job while still causing avoidable tool changes when run
in intake order. CribShift explores every reachable job/magazine state within
its documented exact-search budget. It respects explicit `after` constraints,
keeps fixed tools loaded, and reports the input-order baseline beside the
optimum.

CribShift is for CNC programmers and operators planning one small batch on one
machine. It is not a tool-inventory database, CAM system, or controller plugin.

## Install

Install the v0.1.0 wheel directly from the GitHub Release with
[uv](https://docs.astral.sh/uv/):

```console
uv tool install https://github.com/KanadeK/cribshift/releases/download/v0.1.0/cribshift-0.1.0-py3-none-any.whl
cribshift --version
```

Python 3.11 or newer is required. CribShift has no runtime dependencies.

## 60-second quick start

The repository includes a batch where intake order needs five tool loads while
CribShift proves that two are sufficient:

```console
git clone https://github.com/KanadeK/cribshift.git
cd cribshift
uv sync --locked
uv run --no-sync --frozen cribshift plan examples/demo-shop.json --out demo-plan
```

Expected terminal result:

```text
Created 3 artifacts in demo-plan
```

Open `demo-plan/report.html` for the operator view. The same run creates:

- `plan.json` — versioned result, objective totals, order, and all transitions;
- `load-sheet.csv` — one before/unload/load/after row per job;
- `report.html` — standalone escaped HTML with no scripts or external assets.

The key result in `plan.json` is:

```json
{
  "job_order": ["stock-face", "bracket-rough", "edge-finish", "side-pocket"],
  "summary": {
    "baseline_tool_loads": 5,
    "loads_saved": 3,
    "optimal": true,
    "tool_loads": 2,
    "tool_unloads": 2
  }
}
```

## Input

CribShift reads versioned UTF-8 JSON. Tool and job IDs are logical identifiers;
labels are the operator-facing descriptions.

```json
{
  "schema_version": 1,
  "machine": {
    "magazine_capacity": 3,
    "loaded_tools": ["FACE", "DRILL6", "CHAMFER"],
    "fixed_tools": []
  },
  "tools": [
    {"id": "FACE", "label": "50 mm face mill"},
    {"id": "DRILL6", "label": "6 mm drill"},
    {"id": "CHAMFER", "label": "90 degree chamfer mill"}
  ],
  "jobs": [
    {
      "id": "stock-face",
      "label": "Face and spot stock",
      "tools": ["FACE", "DRILL6"],
      "after": []
    }
  ]
}
```

`fixed_tools` must already be in `loaded_tools` and remain loaded throughout the
plan. A job runs only after every job named in its `after` array.

See [the full contract](docs/SPEC.md) and the committed
[success, boundary, and failure examples](examples/).

## Failures you can fix

Validation, feasibility, and search failures happen before CribShift starts
publishing artifacts. Diagnostics contain a stable code and a concrete repair:

```text
error[job_exceeds_capacity]: Job 'oversize-op' needs 3 simultaneous magazine slots, but capacity is 2.
fix: Free 1 slot(s) by removing tools from fixed_tools, split the job, or plan it on a larger magazine.
```

Exit codes are `0` for a completed plan, `1` for a valid but infeasible batch,
and `2` for invalid input, search-budget exhaustion, CLI misuse, or I/O failure.
See [troubleshooting](docs/TROUBLESHOOTING.md) for common repairs.

## How exactness is defined

CribShift ranks complete plans by fewest loads, then fewest unloads, job-ID
order, and magazine-state order. It uses dynamic programming over completed-job
and magazine-state pairs. Results marked `optimal` are exact for the declared
model; CribShift never silently substitutes a heuristic.

## Known limits

- one machine and one tool magazine;
- 1-12 jobs, 1-20 logical tools, and 1-12 magazine pockets;
- at most 50,000 unique exact-search states;
- equal cost per logical tool load, with no pocket-position or loading-time cost;
- no due dates, setup families, parallel machines, tool life, duplicate physical
  copies, G-code parsing, geometry, feeds/speeds, or controller integration.

For a dense batch that reaches the search budget, add only real `after`
constraints or split the batch. Do not interpret a computed optimum as a
physical safety certificate.

## Development and verification

The same single gate runs locally and in CI:

```console
uv sync --locked
uv run --no-sync --frozen python scripts/check.py
```

It checks formatting, lint, strict types, branch coverage, committed examples,
determinism, wheel/sdist contents, a clean wheel install, and the installed
console entry point. Research and differentiation evidence lives in
[docs/RESEARCH.md](docs/RESEARCH.md).

Contributions are welcome under [CONTRIBUTING.md](CONTRIBUTING.md). Report
security issues through the process in [SECURITY.md](SECURITY.md).

## License

[MITNC-1.0](LICENSE) © 2026 KanadeK
