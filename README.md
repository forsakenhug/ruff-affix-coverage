# Ruff Affix Coverage

Find guarded, fixed-length **bytes** slices that your installed Ruff doesn't report under FURB188. This is a review aid, not a rewriter or a Ruff patch. It parses files without importing them, feeds their source to Ruff over stdin, and prints only candidates absent from Ruff's diagnostics.

Requires Python 3.10+ to run, Ruff on PATH or supplied explicitly, and code targeting Python 3.9 or newer for the suggested methods.

```sh
python affix_audit.py --ruff /path/to/ruff example.py
python affix_audit.py parser.py protocol.py
```

The included example yields two candidate lines on Ruff 0.17.7 and 0.17.8. A guard that intentionally drops only part of the marker is not reported. If Ruff later reports the same line, this audit won't repeat the suggestion. Rudimentary success means the audit ran, not that code is clean; invalid source or an engine failure is an error.

Scope: a single assignment to the same simple variable, guarded by `startswith` or `endswith` with a nonempty bytes literal. The numeric slice must match the decoded byte length. The script does not infer the receiver's type; apply a suggestion only after verifying it is built-in bytes (or equivalent) and reviewing any comments and intent. No source changes are made.

Run `python -m unittest -v`. Set `TEST_RUFF` to a known 0.17.7 or 0.17.8 executable to include the end-to-end regression test.

Ruff 0.17.8 also reported neither of the guarded fixed-length byte slices in NetworkX graph6 and sparse6 at revision b8ddbea; this audit identified both when run against those source files. This repository contains only its own synthetic example.
