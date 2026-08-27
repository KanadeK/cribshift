from __future__ import annotations

import json
from pathlib import Path

import pytest

import cribshift.planner as planner_module
from cribshift.cli import main


def payload() -> dict[str, object]:
    return {
        "schema_version": 1,
        "machine": {
            "magazine_capacity": 3,
            "loaded_tools": ["A", "B", "C"],
            "fixed_tools": [],
        },
        "tools": [
            {"id": tool_id, "label": f"Tool {tool_id}"}
            for tool_id in ("A", "B", "C", "D", "E")
        ],
        "jobs": [
            {
                "id": "j1",
                "label": "Fixture <rough> & finish",
                "tools": ["D", "E"],
                "after": [],
            },
            {"id": "j2", "label": "Face", "tools": ["A", "B"], "after": []},
            {
                "id": "j3",
                "label": "Pocket",
                "tools": ["D"],
                "after": ["j2"],
            },
            {
                "id": "j4",
                "label": "Finish",
                "tools": ["C", "E"],
                "after": ["j1"],
            },
        ],
    }


def write_input(path: Path, document: dict[str, object]) -> None:
    path.write_text(json.dumps(document), encoding="utf-8")


def test_plan_command_writes_real_deterministic_artifacts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    input_path = tmp_path / "batch.json"
    output_path = tmp_path / "report"
    write_input(input_path, payload())

    first_exit = main(["plan", str(input_path), "--out", str(output_path)])
    first_artifacts = {
        path.name: path.read_bytes() for path in sorted(output_path.iterdir())
    }
    second_exit = main(["plan", str(input_path), "--out", str(output_path)])
    second_artifacts = {
        path.name: path.read_bytes() for path in sorted(output_path.iterdir())
    }

    assert first_exit == second_exit == 0
    assert set(first_artifacts) == {"load-sheet.csv", "plan.json", "report.html"}
    assert first_artifacts == second_artifacts
    plan = json.loads(first_artifacts["plan.json"])
    assert plan["status"] == "feasible"
    assert plan["summary"] == {
        "baseline_tool_loads": 5,
        "loads_saved": 3,
        "optimal": True,
        "tool_loads": 2,
        "tool_unloads": 2,
    }
    assert plan["job_order"] == ["j2", "j1", "j3", "j4"]
    assert (
        b"step,job_id,job_label,before,unload,load,after\n"
        in first_artifacts["load-sheet.csv"]
    )
    html = first_artifacts["report.html"].decode("utf-8")
    assert "Fixture &lt;rough&gt; &amp; finish" in html
    assert "Fixture <rough> & finish" not in html
    assert "<script" not in html.lower()
    assert "Created 3 artifacts" in capsys.readouterr().out


def test_infeasible_input_exits_one_without_creating_artifacts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    document = payload()
    document["machine"] = {
        "magazine_capacity": 2,
        "loaded_tools": ["A"],
        "fixed_tools": ["A"],
    }
    input_path = tmp_path / "infeasible.json"
    output_path = tmp_path / "report"
    write_input(input_path, document)

    exit_code = main(["plan", str(input_path), "--out", str(output_path)])

    assert exit_code == 1
    assert not output_path.exists()
    captured = capsys.readouterr()
    assert "error[job_exceeds_capacity]" in captured.err
    assert "fix:" in captured.err


def test_invalid_input_exits_two_without_creating_artifacts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    document = payload()
    jobs = document["jobs"]
    assert isinstance(jobs, list)
    jobs[0]["tools"] = ["missing"]
    input_path = tmp_path / "invalid.json"
    output_path = tmp_path / "report"
    write_input(input_path, document)

    exit_code = main(["plan", str(input_path), "--out", str(output_path)])

    assert exit_code == 2
    assert not output_path.exists()
    captured = capsys.readouterr()
    assert "error[unknown_tool]" in captured.err
    assert "missing" in captured.err


def test_search_budget_exits_two_without_fabricating_a_heuristic_plan(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    input_path = tmp_path / "batch.json"
    output_path = tmp_path / "report"
    write_input(input_path, payload())
    monkeypatch.setattr(planner_module, "MAX_SEARCH_STATES", 1)

    exit_code = main(["plan", str(input_path), "--out", str(output_path)])

    assert exit_code == 2
    assert not output_path.exists()
    assert "error[search_limit]" in capsys.readouterr().err


def test_missing_input_has_an_actionable_io_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.json"
    output_path = tmp_path / "report"

    exit_code = main(["plan", str(missing), "--out", str(output_path)])

    assert exit_code == 2
    assert not output_path.exists()
    captured = capsys.readouterr()
    assert "error[io_error]" in captured.err
    assert str(missing) in captured.err
    assert "fix:" in captured.err


def test_version_flag_uses_package_version(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["--version"])

    assert exit_code == 0
    assert capsys.readouterr().out == "cribshift 0.1.0\n"
