# ENGINE-RELEASE-BLOCKERS-001 - evidence (candidate, plugin 0.4.0)

Variant: **C-measure**. This document holds no host name, private path, prompt or raw output.

## What changed

| Blocker | Change |
|---|---|
| P | The delivery record is sealed in place in the private state directory (`forge-ledger seal` after close and report). Detached `SHA256SUMS`; its digest is anchored in a separate receipt. The sealed ledger is never rewritten and holds no digest of itself. The lock file is excluded explicitly. `verify-records` is read-only and reports missing, extra, changed and non-regular files. No delivery-record commit; `forge-push` is retired. `forge-publish` builds source-only commits bound to the seal digest, the reviewed candidate and the named review authority. |
| F2 | Hook runs `python3 -I -B`; `guard.py` and all six `plugin/bin` entrypoints set `sys.dont_write_bytecode` before any local import. |
| G | `GIT_OPTIONAL_LOCKS=0` is applied after the extra-environment merge. `forge-ledger integrity` snapshots and compares read-only, refuses linked worktrees and a save destination inside the checkout, and never overwrites a baseline. Closing records `engine_integrity`; a DIFF is never DELIVERED. |
| C | Metadata-only manifest of the shared configuration before and after each dispatch (`shared_config_delta`). |

## Publication binding and bootstrap

- `forge-publish` requires a restricted approval file. Every requested value (authority, repository, base, branch, author, date, record digest, each step's source, tree and diff hash) and, for a push, the exact planned commits must equal it. Any difference is refused with no ref written and nothing pushed.
- A push runs only the trusted hooks of the PL-owned Git directory, as `forge-commit` does. Hooks are not bypassed.
- A record closed by the v0.3.0 engine has no seal. `forge-ledger bootstrap-receipt` writes a detached, restricted receipt outside the record; the historical ledger and record are only read. `forge-publish --bootstrap-receipt` checks the record against that receipt read-only, reports the recorded outcome unchanged, marks the record as not v0.4-sealed, and is a dry run only: `--push` is refused. Proven by synthetic fixtures only; real publication stays held.
- The `forge-publish` command line differs from the Work Order text as the binding clarifications require: `--ledger`, `--seal`, `--authority`, `--approval`, `--date`, per-step `--expect-tree` and mandatory `--expect-diff`, and `--approved-sha` for `--push`. The record digest is held in the detached receipt, not in the ledger.

## Limits (stated, not hidden)

- **C-measure does not resolve shared-configuration isolation.** Specialists still use the shared account configuration. Isolation is not met and remains a release blocker pending a Product Owner residual-risk decision. A measured difference, or its absence, is not proof of causality. Only an entry named by the specialist's own session identifier is attributed; everything else, top-level files included, is observed/unattributed. The manifest holds names, type, size and mtime only: no content, no hashes, no link following. Raw manifests stay in the restricted record.
- The seal and file modes are tamper-evident, not tamper-proof under root.
- Git inspection rules and the integrity snapshot are instruction and detection, not enforcement against a root process.
- `forge-publish` fails closed on content it cannot assess (links, submodules, unusual modes, binary changes, quoted paths). Its scans do not prove the absence of unknown secrets.
- The v0.4 seal and publication were exercised by deterministic fixture tests only, not on this Work Order's own records, which the v0.3.0 engine delivered.

## Python entrypoints checked (F2)

`plugin/hooks/guard.py`; `plugin/bin/forge-commit`, `forge-dispatch`, `forge-ledger`, `forge-push`, `forge-start`, `forge-publish`. `ops/bootstrap` and `scripts/hooks/pre-commit` were checked as shell, not Python. `tests/host/sbtest_lib.py` is Python but belongs to the frozen harness and is not an engine entrypoint.

## Tests

`tests/test_release_blockers.py` (new) and updated assertions in `tests/test_forgev2.py`. Results and the mutation list are in the delivery record.
