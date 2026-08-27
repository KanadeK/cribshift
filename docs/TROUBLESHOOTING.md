# Troubleshooting

CribShift prints `error[code]` followed by a `fix:` line. Validation,
feasibility, and exact-search failures happen before output publishing begins.

## `error[unknown_tool]`

A loaded, fixed, or job-required tool ID is absent from `tools`. Add that exact
ID to the catalog or correct the reference. IDs are case-sensitive.

## `error[job_exceeds_capacity]`

The job's required tools plus all fixed tools cannot fit at once. Remove only a
tool that is not actually fixed, split the operation, or use a larger magazine.
The process exits `1` because the JSON is valid but the declared setup cannot
run.

## `error[search_limit]`

The exact solver reached the v0.1.0 limit of 50,000 unique states. Add genuine
precedence constraints through `after`, or split the batch into smaller runs.
CribShift intentionally does not emit an unproved heuristic answer.

## `error[invalid_json]` or another validation code

Apply the repair printed beside the code. Schema version 1 rejects unknown
fields and duplicate JSON keys so typos cannot silently change a plan. Compare
the file with `examples/demo-shop.json`.

## `error[io_error]`

Check that the input exists, the `--out` parent is writable, and the output path
is a directory rather than a file. CribShift renders all three artifacts before
writing them and reports filesystem failures instead of hiding them. Use a new
output directory when existing artifacts must remain untouched: a filesystem
failure can interrupt replacement inside an existing directory.

## Command is not found after installation

Run `uv tool update-shell`, start a new terminal, and try `cribshift --version`.
Version 0.1.0 is distributed through GitHub Releases rather than a package
registry.
