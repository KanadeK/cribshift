# Contributing

CribShift v0.1.x stays deliberately narrow: one reviewed batch, one machine,
one magazine, and exact minimum-load sequencing. Please open an issue before a
change that would alter that public model or the versioned JSON contract.

## Development

1. Install [uv](https://docs.astral.sh/uv/).
2. Run `uv sync --locked`.
3. Add a failing test for behavior changes, then implement the smallest fix.
4. Run `uv run --no-sync --frozen python scripts/check.py`.

Do not weaken assertions, skip failure examples, or add a silent heuristic to
make the gate pass. Keep output deterministic and do not add runtime network
calls or dependencies without an explicit design discussion.
