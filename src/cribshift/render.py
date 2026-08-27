"""Deterministic machine-readable and operator-facing plan renderers."""

from __future__ import annotations

import csv
import json
from html import escape
from io import StringIO

from cribshift import __version__
from cribshift.model import Problem
from cribshift.planner import Plan, PlanStep


def _sorted(values: frozenset[str]) -> list[str]:
    return sorted(values)


def _step_document(step: PlanStep, labels: dict[str, str]) -> dict[str, object]:
    return {
        "index": step.index,
        "job_id": step.job_id,
        "job_label": labels[step.job_id],
        "before": _sorted(step.before),
        "unload": _sorted(step.unload),
        "load": _sorted(step.load),
        "after": _sorted(step.after),
    }


def plan_document(
    problem: Problem, optimized: Plan, baseline: Plan
) -> dict[str, object]:
    """Build the stable JSON-compatible result contract."""

    labels = {job.id: job.label for job in problem.jobs}
    return {
        "schema_version": 1,
        "generator": {"name": "cribshift", "version": __version__},
        "status": "feasible",
        "machine": {
            "magazine_capacity": problem.machine.magazine_capacity,
            "loaded_tools": _sorted(problem.machine.loaded_tools),
            "fixed_tools": _sorted(problem.machine.fixed_tools),
        },
        "tool_catalog": [
            {"id": tool.id, "label": tool.label} for tool in problem.tools
        ],
        "summary": {
            "optimal": True,
            "tool_loads": optimized.total_loads,
            "tool_unloads": optimized.total_unloads,
            "baseline_tool_loads": baseline.total_loads,
            "loads_saved": baseline.total_loads - optimized.total_loads,
        },
        "job_order": list(optimized.order),
        "steps": [_step_document(step, labels) for step in optimized.steps],
    }


def render_json(problem: Problem, optimized: Plan, baseline: Plan) -> str:
    """Render the versioned plan JSON."""

    return (
        json.dumps(
            plan_document(problem, optimized, baseline),
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )


def render_csv(problem: Problem, optimized: Plan) -> str:
    """Render one load-sheet row per planned job."""

    labels = {job.id: job.label for job in problem.jobs}
    output = StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        ["step", "job_id", "job_label", "before", "unload", "load", "after"]
    )
    for step in optimized.steps:
        writer.writerow(
            [
                step.index,
                step.job_id,
                labels[step.job_id],
                ";".join(sorted(step.before)),
                ";".join(sorted(step.unload)),
                ";".join(sorted(step.load)),
                ";".join(sorted(step.after)),
            ]
        )
    return output.getvalue()


def _tool_list(values: frozenset[str]) -> str:
    if not values:
        return "—"
    return ", ".join(escape(value) for value in sorted(values))


def render_html(problem: Problem, optimized: Plan, baseline: Plan) -> str:
    """Render a standalone script-free operator report."""

    labels = {job.id: job.label for job in problem.jobs}
    rows = []
    for step in optimized.steps:
        rows.append(
            "<tr>"
            f"<td>{step.index}</td>"
            f"<td><code>{escape(step.job_id)}</code><br>{escape(labels[step.job_id])}</td>"
            f"<td>{_tool_list(step.before)}</td>"
            f'<td class="unload">{_tool_list(step.unload)}</td>'
            f'<td class="load">{_tool_list(step.load)}</td>'
            f"<td>{_tool_list(step.after)}</td>"
            "</tr>"
        )
    saved = baseline.total_loads - optimized.total_loads
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CribShift load plan</title>
<style>
:root {{ color-scheme: light; font-family: system-ui, sans-serif; }}
body {{ margin: 0 auto; max-width: 1100px; padding: 2rem; color: #172126; }}
h1 {{ margin-bottom: .25rem; }}
.boundary {{
  border-left: .3rem solid #c56b16;
  padding: .75rem 1rem;
  background: #fff7ed;
}}
.summary {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr));
  gap: .75rem;
  margin: 1.5rem 0;
}}
.metric {{ border: 1px solid #ccd6da; border-radius: .5rem; padding: 1rem; }}
.metric strong {{ display: block; font-size: 1.7rem; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{
  border: 1px solid #ccd6da;
  padding: .55rem;
  text-align: left;
  vertical-align: top;
}}
th {{ background: #edf3f5; }}
.load {{ color: #12613b; font-weight: 650; }}
.unload {{ color: #9a3412; font-weight: 650; }}
code {{ font-family: ui-monospace, monospace; }}
</style>
</head>
<body>
<h1>CribShift load plan</h1>
<p>Exact plan for the declared v0.1.0 model.</p>
<p class="boundary">
<strong>Operator review required.</strong>
CribShift does not parse G-code, calculate machining parameters, or prove a
physical setup safe.
</p>
<section class="summary" aria-label="Plan summary">
<div class="metric"><span>Tool loads</span>
<strong>{optimized.total_loads}</strong></div>
<div class="metric"><span>Tool unloads</span>
<strong>{optimized.total_unloads}</strong></div>
<div class="metric"><span>Input-order baseline</span>
<strong>{baseline.total_loads}</strong></div>
<div class="metric"><span>Loads saved</span><strong>{saved}</strong></div>
</section>
<h2>Operator load sheet</h2>
<table>
<thead><tr><th>Step</th><th>Job</th><th>Before</th><th>Unload</th><th>Load</th><th>After</th></tr></thead>
<tbody>
{"".join(rows)}
</tbody>
</table>
</body>
</html>
"""


def render_artifacts(
    problem: Problem, optimized: Plan, baseline: Plan
) -> dict[str, bytes]:
    """Render every release artifact fully before filesystem writes begin."""

    return {
        "plan.json": render_json(problem, optimized, baseline).encode("utf-8"),
        "load-sheet.csv": render_csv(problem, optimized).encode("utf-8"),
        "report.html": render_html(problem, optimized, baseline).encode("utf-8"),
    }
