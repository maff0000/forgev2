# ForgeV2 #5 and #7, development lane and readiness

**Status: submitted for Architect decision. Nothing is approved or dispatched.**

## Submitted versions

| Item | #5 ENGINE-SANDBOX-TEST-001 | #7 FV2-SYNC-001 |
| --- | --- | --- |
| New version | v2.0 `f636de1f9b306e44cfe6e9db1ccd9dd6c7d34f8e` | v2.0 `28ab324826407eb6d4a444ad2562daac9da67e26` |
| Replaces | v1.1 `0490718`, never approved | `4cf2e59`, approved 2026-11-15 for that commit only |
| Base | `adb89037ea1f166720659e188cf4e0d5e9f4482a` | same |
| Executions recorded | None | None |
| Delivery mode | Supervised sessions (earlier ruling) | Supervised sessions: **new, needs a decision** |
| Order | First | Second; one integration rule if `main` has advanced only by #5 |

History is kept on separate branches; nothing is closed or replaced to reset a counter.

## Development lane (ruling 8)

The existing lane was assessed read-only and is **provisioned, never operational**: account present, no Claude Code login, no use of its deploy key recorded, stale checkout, and its host is not the designated one. No credential was copied. The single bounded bootstrap and one write deploy key are [requested on #7](https://github.com/maff0000/forgev2/issues/7#issuecomment-7281811011). No shared root profile is used.

**Launch:** the Product Owner starts sessions. An Orchestrator-initiated launch is untested; an earlier permission refusal remains binding.

## Readiness of the designated host

| # | Criterion | Present state |
| --- | --- | --- |
| ENV1 | Engine-development checkout and worktrees, separate from installed engines | Not established; created by the bootstrap |
| ENV2 | PL identity and repository-scoped credential, positive and negative tests | Not established; script rehearsed with stand-ins |
| ENV3 | Installed engine unchanged | Revision observed at the base; baseline recorded at dispatch |
| ENV4 | Separation from unrelated work and capacity | [Thresholds proposed](existing-facilities.md); a dated snapshot is restricted |
| ENV5 | Dedicated non-root identity controls | Decided; not established |
| ENV6 | Virtual machine | **Removed: not a prerequisite** |
| ENV7 | Specialist sandbox boundary on this host | Not run (#5) |
| ENV8 | Interpreter meeting the graph producer's requirement | System interpreter does not; standalone interpreter [assessed](graphify-evidence.md), not approved |

**Unit-suite baseline** (disposable Debian 12 container, engine at the base): root 90 run, OK; non-root 90 run, 1 failure, 1 skipped. The failing test overrides the home directory and cannot pass for a non-root account.

`main` is unprotected and a write deploy key can push it; a ruleset is recommended as a separate Product Owner action.
