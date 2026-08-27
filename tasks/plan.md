# Implementation Plan: CribShift v0.1.0

## Overview

Deliver the smallest complete operator-facing vertical slice: validated batch
JSON to an exact tool-magazine plan, deterministic artifacts, packaged CLI,
automated gate, and fully verified public v0.1.0 Release.

## Architecture decisions

- Standard-library runtime keeps installation and maintenance small.
- Immutable domain models separate boundary validation from trusted solver code.
- Dynamic programming over completed-job masks and reachable magazine states
  gives exact results under explicit v0.1.0 bounds.
- Renderers consume one typed result and never recalculate planning decisions.
- Local and CI acceptance share `scripts/check.py` as the only release gate.

## Phase 1: Contract and baseline

- Task 1: package skeleton and input/diagnostic contract.
- Task 2: fixed-order transition planner and baseline behavior.

### Checkpoint

- Focused validation and transition tests pass.
- Invalid input exits `2` without creating output.

## Phase 2: Exact planning and artifacts

- Task 3: precedence-aware exact solver and independent optimum oracle.
- Task 4: JSON, CSV, HTML renderers and CLI artifact transaction.

### Checkpoint

- Success, boundary, infeasible, and deterministic integration tests pass.
- Official demo works through the source CLI.

## Phase 3: Release surface

- Task 5: examples, README, troubleshooting, project policies, packaging.
- Task 6: single acceptance command, CI, release workflow, asset builder.

### Checkpoint

- Full local gate passes, including clean wheel installation.
- Final diff review has no unresolved required findings.

## Phase 4: Remote publication

- Task 7: commit, public repository, push, and green main CI.
- Task 8: annotated tag, Release assets, remote download/install/run.
- Task 9: public-access, contributor, limitation, and Gmail verification.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Exact state growth | Slow or unbounded run | Hard v0.1.0 bounds and performance fixture in the gate. |
| Ambiguous “tool change” | Misleading result | Contract calls the objective tool loads and separately reports unloads. |
| Unsafe machining interpretation | Real-world harm | No G-code/controller/feeds/speeds features; explicit operator-review limitation. |
| Cross-platform test drift | CI failure | Stable semantic assertions on supported Python versions; no CPython-specific error positions. |
| Release automation mismatch | Missing assets | Build assets locally first, then verify exact remote tag and asset list. |

## Open questions

None. Routine implementation decisions are authorized by the controlling goal.
