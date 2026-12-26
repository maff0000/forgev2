# Design candidate — build-host preflight

**Status: PROPOSAL. No engine change exists; nothing here is enforced.** Implements the FOUNDRY candidate [build-host governance standard](https://github.com/maff0000/foundry/pull/12) (checklist section J). Draft Work Order: [DRAFT-06](work-orders/DRAFT-06-build-host-preflight.md).

## Present behaviour at `adb8903`

`forge-start --host` is compared with this machine's host name, fully qualified name and local addresses (`validate_project_target`). That stops a controller silently using its own filesystem, but the value is **asserted by the caller**: naming the current machine always passes. There is no approved record, machine identity or role check.

## Inputs

| Input | Source | Trust rule |
| --- | --- | --- |
| Authorised host record (FOUNDRY `host-record.schema.json`) | A file at a fixed engine-defined path on the execution host, installed by an operator at commissioning | Regular file; it and every parent directory root-owned and not group or world writable; no symbolic link. Anything else is refused |
| Record version | The Work Order | Must equal the installed record's version |
| Observed identity | Host name and SHA-256 of the machine identifier, read by the engine | Never taken from an argument or environment variable |
| Activity | Derived by the engine from the command and role | Not caller-selectable |

`--host` remains as the operator's declared target and must also agree with the record.

## Where it is checked

| Command | Activities checked |
| --- | --- |
| `forge-start` | `develop`, before any write or network access |
| `forge-dispatch` | Engineer: `develop`, `build`, `test`; reviewers: `test` |
| `forge-commit`, `forge-push` | `develop` |
| `forge-graph` build | `index` |
| `forge-commission infra apply` | `infrastructure` |

The ledger stores record version, record digest, observed identity and result. A record or identity that differs from the one stored at start blocks the Work Order.

## Failure

Missing, unreadable, invalid, unapproved or stale record; no designated host for the activity; identity difference; missing class: each is `BLOCKED` with that reason. No override flag or environment variable, and `FORGE_ALLOW_ROOT` does not affect it. The engine never selects, proposes or connects to another host. A remote target is checked by the engine running on that target.

## Limits

- A machine identifier is not attestation: an administrator can change it and a cloned machine shares it. Pairing it with the host name raises the bar; it does not resist the host's administrator.
- Only engine commands are covered. Builds or tests run outside the engine are governed by authority and review (checklist J5), not by this control.
- Projects without a record: before the accepted release binds them, checklist items stay `NOT_ASSESSED`. Once bound, no record means `BLOCKED`.

## Tests

The eleven decision examples in the FOUNDRY contract validator, run against the real commands, plus: record writable by the PL; symbolic link in the path; `--host` agreeing while observed identity differs; unreadable machine identifier; record replaced between start and dispatch; environment and argument injection; `inference`-only record; designated host absent, with proof that no other path or host was used. Each refusal is shown to leave repository, worktree and ledger unchanged. Independent Auditor, Tester and DevSecOps assess the real engine, not the examples.

## Statements to correct in the same Work Order

These plan an installation, or give examples, on a named host that the governance direction reserves for other use: `INSTALL.md` (target separation, lines 55–57); `plugin/ORCHESTRATOR.md` (lines 32–34 and 60–67); `plugin/README.md` (lines 26–29, 56 and 80); `plugin/skills/deliver/SKILL.md` (line 34); the `validate_project_target` docstring in `plugin/lib/forgelib.py`. They are replaced by host-neutral wording that cites the record. `DECISIONS.md` history stays; a new row supersedes it.
