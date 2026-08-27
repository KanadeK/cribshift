# CribShift v0.1.0 tasks

- [x] Research local/prior projects and three cross-domain candidates.
- [x] Read five closest CNC project READMEs and record differences.
- [x] Define product contract, boundaries, threat model, and success criteria.
- [x] Task 1: Create package skeleton and validated input contract.
  - Acceptance: typed models load valid JSON; malformed and semantic-invalid
    inputs return stable codes and repair messages.
  - Verify: focused validation tests fail first, then pass.
  - Files: `pyproject.toml`, `src/cribshift/model.py`,
    `src/cribshift/input.py`, `tests/test_input.py`.
- [x] Task 2: Implement deterministic fixed-order magazine transitions.
  - Acceptance: fixed tools stay loaded; minimal local load/unload transitions
    are correct; structurally infeasible jobs are explained.
  - Verify: focused transition tests and one failure fixture pass.
  - Files: `src/cribshift/planner.py`, `tests/test_transitions.py`, examples.
- [x] Task 3: Implement exact precedence-aware sequence optimization.
  - Acceptance: solver respects dependencies and deterministic ties; an
    independent exhaustive oracle confirms a non-trivial optimum.
  - Verify: solver and oracle tests pass within the declared bounds.
  - Files: `src/cribshift/planner.py`, `tests/test_planner.py`.
- [x] Task 4: Implement renderers and CLI.
  - Acceptance: installed-style command creates deterministic JSON/CSV/HTML;
    labels are escaped; validation and planning failures create no artifacts.
  - Verify: CLI integration tests cover success, boundary, and failures.
  - Files: `src/cribshift/render.py`, `src/cribshift/cli.py`, `tests/test_cli.py`.
- [x] Task 5: Complete user and contributor documentation.
  - Acceptance: README contains every required section and every main command
    is exercised by the gate.
  - Verify: README command rehearsal passes.
  - Files: README and docs/policy files.
- [x] Task 6: Add package, CI, Release assets, and single gate.
  - Acceptance: format, lint, types, tests, examples, build, clean install, and
    installed entry point all pass through one command shared by CI.
  - Verify: `uv run --frozen python scripts/check.py` passes.
  - Files: `scripts/`, `.github/`, lockfile and packaging metadata.
- [x] Task 7: Review final diff, fix required findings, rerun full gate, commit.
- [ ] Task 8: Publish and verify repository, CI, tag, Release, and assets.
- [ ] Task 9: Download remote wheel, clean-install/run, verify public access and
  contributor identity, then send and confirm Gmail notification.
