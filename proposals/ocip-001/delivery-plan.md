# Revised delivery plan — sequence, Work Orders, rehearsal and assurance

**Status: PROPOSAL. Nothing is approved for dispatch.** `OCIP-nn` names a work package, not a Work Order. Checklist mapping: [table](checklist-item-to-work-package.tsv).

## Sequencing (decided)

**Approved (ruling 1):** OCIP-17 and OCIP-18 are an independent infrastructure lane after OCIP-02. The value checkpoint does not block it. The two lanes run concurrently only when the [capacity thresholds](existing-facilities.md#capacity-thresholds-proposed) for both hold.

**Proposed order, for Architect decision:** build-host enforcement is mandatory, so #7 and OCIP-19 are placed before OCIP-02. Route to the reference installation: adoption, development lane, #5, #7, OCIP-19, OCIP-02, 17, then 18 under a grant. The cost is that Amendment 008 review and OCIP-19 acceptance then precede commissioning and both lanes.

**Alternative:** OCIP-02 directly after #5. Shorter, but until OCIP-19 is accepted the host record is checked by hand at each Work Order's entry gate and nothing enforces it.

In either order, #5 and #7 run before enforcement exists and rely on that hand check.

## Prerequisites

| # | Prerequisite | From | Blocks | State |
| --- | --- | --- | --- | --- |
| P1 | Amendment 007 adopted | Product Owner | All governed work | Architect accepted `5d90a45`; adoption pending |
| P2 | Amendment 008 reviewed at an exact version | Architect, Product Owner | OCIP-19; in the proposed order, OCIP-02 onward | Submitted |
| P3 | Development lane: [bootstrap and one write deploy key](https://github.com/maff0000/forgev2/issues/7#issuecomment-7281811011) | Architect review; Product Owner runs and grants | All engineering | Submitted |
| P4 | #5 v2.0 approved (`f636de1`), delivered, sandbox run clean on the host | Architect, Product Owner | OCIP-02 onward | Submitted |
| P5 | #7 v2.0 approved (`28ab324`) and delivered | Architect | OCIP-19, OCIP-05; in the proposed order, OCIP-02 onward | Submitted; includes a delivery-mode decision |
| P6 | Dependency approval of the exact graph producer, lock and interpreter | Architect; Product Owner for licence risk | OCIP-03 | **HELD** |
| P7 | Internal-use licence direction, then dependency approval of infrastructure images | Product Owner, Architect | OCIP-17 approval of images; OCIP-18 | Open |
| P8 | Installation grant naming the bundle digest, after a capacity assessment | Product Owner | OCIP-18 | Bundle does not exist |
| P9 | Persistent VIRGIL model-gateway credential | Gateway owner issues | OCIP-11 | Directed; request prepared; not issued |

A virtual machine and any change to existing log platforms are **not** prerequisites.

## Sequence

| Order | Package | Repository | Outcome |
| --- | --- | --- | --- |
| 1 | OCIP-01 | foundry | Adopt the accepted Amendment 007 candidate (documentation merge) |
| 2 | #5 v2.0 | forgev2 | Sandbox boundary proven |
| 2a | #7 v2.0 | forgev2 | Trusted checkout synchronisation |
| 2b | OCIP-19 | forgev2 | Build-host preflight |
| 3 | OCIP-02 | forgev2 | Commissioning core: module contract, journal, record; read-only discovery |
| lane B | OCIP-17 | forgev2 | Infrastructure definitions and modules; no persistent host change; starts after 3 |
| lane B | OCIP-18 | forgev2 and operator | Reference installation under grant; independent verification |
| 4 | OCIP-03 | forgev2 | Locked offline producer install and verification; register |
| 5 | OCIP-04 | forgev2 | Builder, isolation negative controls, store, provenance, recovery |
| 6 | OCIP-05 | forgev2 | Delivery triggers, main reconciliation, `forge-graph`, outcome gate |
| **—** | **Value checkpoint** | | **Architect decides continue, supplement, replace or stop** |
| 7 | OCIP-06, 07 | forgev2 | Working-tree snapshots and instructions; field contract and application modules |
| 8 | OCIP-08, 09, 10 | forgev2 | Ingestion and outage proofs; delivery gates; two test applications |
| 9 | OCIP-11, 12, 13 | virgil | Enforced profile and local-model qualification; reports; fault-to-recovery proof |
| 10 | OCIP-14, 15 | virgil | Customer-scoped estate; cross-application proof |
| 11 | OCIP-16 | each changed repository | Documentation, fresh-agent commissioning, release evidence |
| 12 | Pilot package | pilot product | Separate approval |

Packages are split into Work Orders before approval so an Engineer execution finishes within the 30-minute specialist limit with correction capacity. Expect about 25 to 35 engineering Work Orders; this is a judgement. No splitting or replacement after exhaustion.

## Value checkpoint after OCIP-05

| Question | Evidence |
| --- | --- |
| Usefulness criteria of the codebase intelligence standard | Benchmark on the engine and a second real codebase |
| Task value | 12 hand-verified tasks (definitions, callers, impact, flow, configuration), with and without graph, 3 runs each, same model, prompt and limits: correct answers, unsupported claims, tool calls, time, input and output tokens |
| Complexity | Engine lines and commands added, failures, rebuild time, storage, operator steps |
| Delivery cost | Dispatches and corrections against estimate |

None of the task value measurements exists yet.

## Initial bounded Work Orders (drafts)

| Draft | Purpose |
| --- | --- |
| [ENGINE-SANDBOX-TEST-001 v2.0](https://github.com/maff0000/forgev2/blob/f636de1f9b306e44cfe6e9db1ccd9dd6c7d34f8e/work-orders/ENGINE-SANDBOX-TEST-001.md) (submitted) | Prove the boundary |
| [FV2-SYNC-001 v2.0](https://github.com/maff0000/forgev2/blob/28ab324826407eb6d4a444ad2562daac9da67e26/docs/work-orders/FV2-WO-SYNC-001.md) (submitted) | Current checkout without manual work |
| [OCIP-19a](work-orders/DRAFT-06-build-host-preflight.md) | Host identity and role enforcement |
| [OCIP-02a](work-orders/DRAFT-03-commissioning-core.md) | Commissioning core, read-only |
| [OCIP-04a](work-orders/DRAFT-04-graph-builder-isolation.md) | Isolated builder and negative controls |
| [OCIP-17a](work-orders/DRAFT-05-infrastructure-definitions.md) | Shared stack definitions, bundle digest, disposable first start in an isolated project |

Drafts 03 to 06 lack an Issue, a verified `host:/path` and approval, so none meets the Work Order contract yet.

## Real-runtime rehearsal (before the affected dispatch)

| Before | Rehearsal |
| --- | --- |
| #5 | Lane bootstrap including one no-tool start per account (script rehearsed in a container; not run on the host) |
| Every approval | Each reviewer role runs its required read-only checks in a real dispatch ([lesson](https://github.com/maff0000/foundry/issues/4)) |
| OCIP-03 | Offline locked install in a container without network |
| OCIP-04 | Isolated build as the builder identity, kill and rerun |
| OCIP-05 | Specialist reads a snapshot and is refused a write; web-interface merge reconciles |
| OCIP-18 | Full stack in an isolated disposable project with restore, before the reference installation |
| OCIP-11 | Local model: tool calls through the adapter, valid report, rejected mutation; each agent runtime refused a command |

## Assurance

| Proof | Where | Package |
| --- | --- | --- |
| Install with and without existing producer; idempotency; recovery; rollback; hooks preserved | Clean and pre-provisioned disposable containers | 02, 03 |
| Isolation matrix per execution context | Development environment | 04, 05 |
| Stale and wrong graph; source and document change; rename; delete | Fixtures against clean build and source search | 04, 06 |
| Worktrees, switch, commit, merge, external merge, interrupted reconciliation | Disposable repository through the real engine | 05 |
| Infrastructure matrix in the [infrastructure design](infrastructure-design.md) | Isolated disposable project, then reference; [three tests need more](existing-facilities.md) | 17, 18 |
| Wrong host, changed identity, missing class, stale record, no relocation | Real engine on the designated host | 19 |
| Ingestion, metrics, health, revision, application outage independence | Reference stack | 08, 10 |
| Local-model qualification; mutation rejection; injection resistance; customer isolation | Synthetic faults, two scopes | 11, 14 |
| Fault report, handover, recovery verification; cross-application correlation | Two test applications | 13, 15 |
| Fresh-agent and fresh Orchestrator commissioning from records only | New sessions, clean container and fresh unprivileged account | 16 |

Auditor, Tester and DevSecOps stay fresh and independent; every automated check has a negative control; mocks alone do not pass; the Architect accepts the exact candidate.

## Documentation

Written within the Work Order that builds the behaviour, from observed commands, with limits, failure modes and recovery: installation, configuration, troubleshooting, recovery, security, version management, handover and upgrade.

## Release, upgrade and rollback

See [scaffolding design](scaffolding-design.md#release-upgrade-and-rollback). Protected live engine installations are not upgraded by this programme.
