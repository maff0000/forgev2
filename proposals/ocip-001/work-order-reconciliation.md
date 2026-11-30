# Disposition of ForgeV2 #5 and #7, and development readiness

**Status: PROPOSAL for Architect decision. Neither Issue or artifact is changed.**

## Verified position (2026-11-30)

| Item | #5 ENGINE-SANDBOX-TEST-001 | #7 FV2-SYNC-001 |
| --- | --- | --- |
| Artifact | v1.1 at `0490718f47c31010e28cfb2b9e59f9ab1d77c7b8` | `4cf2e5942c1deb1cccf90c44b31ba24c850aa1cb` |
| Approval | No exact-version implementation approval of v1.1 found in the Issue comments. A later Architect acceptance covers one application's sandbox gate only and says so | Approved for bounded engineering, conditional on development-host and PL entry gates |
| State | No implementation recorded | Blocked on a development PL credential; no PL dispatched |
| Pinned base | `63b6b8ab6c6d3c12d1ef3f0aeabe2ca22fbefb82` | same |
| Current `main` | `adb89037ea1f166720659e188cf4e0d5e9f4482a`: five documentation files differ from the base; engine code and tests are unchanged | same |
| Conflicts now | Its own entry condition (remote main equals the base, or Architect re-approval) is unmet; it names a different execution environment from the one now designated | Names the old base; requires a dedicated non-root PL and forbids the root override, while the later development-host profile (FV2-D024) allows a shared root account |

## Recommended disposition

1. **#5: revise and re-approve first.** Same defects D1–D6 and file list, on current `main`, for the designated environment, with fresh environment verification. Preserve provisional results. It precedes every graph Work Order because the graph isolation claims rest on the sandbox.
2. **#7: revise and re-approve second**, same intent and safeguards on current `main`. It lands before the graph lifecycle package changes `forge-start`. It remains distinct from graph reconciliation: #7 fast-forwards a canonical checkout, which reconciliation never touches; they may share URL verification and locking code.
3. Both keep their history. Neither is closed or replaced to reset a counter.

## Identity choice (needed before either)

| Option | Effect |
| --- | --- |
| **A. Dedicated non-root engine-development account (recommended)** | Meets #5 and #7 as written for identity; separates engine development from unrelated projects by ordinary file permissions as well as the specialist sandbox. Needs an account, a Claude login and a repository-scoped credential |
| B. Shared root account under FV2-D024 | No new account. #7 must be rewritten to permit it; the specialist sandbox becomes the only boundary on a host that also runs unrelated work |

## Readiness criteria for the designated environment

Host designation proves none of these. Each is verified and recorded before dispatch; results and host identity stay in the restricted record.

| # | Criterion | Present state |
| --- | --- | --- |
| R1 | Engine-development checkout and worktree parent, separate from installed engines | Not established |
| R2 | PL identity and repository-scoped credential, positive and negative tests | Not established |
| R3 | Protected installed engines unchanged (baseline digests) | Baseline observed; recording due at dispatch |
| R4 | Separation from unrelated projects, including resource limits and port and name collision control | Not established |
| R5 | FV2-D024 or dedicated-identity controls | Awaiting the choice above |
| R6 | Disposable virtual machine boot and destroy | Capability observed, not proven |
| R7 | Specialist sandbox boundary on this environment | Not run (revised #5) |
| R8 | Interpreter meeting the graph producer's requirement | Not met by the system interpreter |
