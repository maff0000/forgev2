# Revised delivery plan — sequence, Work Orders, rehearsal and assurance

**Status: PROPOSAL. Nothing is approved for dispatch.** `OCIP-nn` names a work package, not a Work Order. Checklist mapping: [table](checklist-item-to-work-package.tsv).

## Sequencing decision needed first

The Product Owner directed a new reference log platform; the ruling also places a value checkpoint after OCIP-05 before later increments. The infrastructure does not depend on the graph engine.

- **Recommended:** run infrastructure (OCIP-17, 18) as a second lane after OCIP-02. The checkpoint still gates graph-dependent and later application work.
- **Alternative:** hold OCIP-17 and 18 until after the checkpoint, if the Architect reads it as gating every later increment.

Either way the shortest route to the reference installation is: adoption, revised #5, OCIP-02, 17, then 18 under a grant.

## Prerequisites

| # | Prerequisite | Needed from | Blocks |
| --- | --- | --- | --- |
| P1 | Exact-version approval of the FOUNDRY candidate and this design | Architect, Product Owner | All |
| P2 | Identity choice and bounded authorisation for development-environment changes | Product Owner | All engineering |
| P3 | Revised #5 approved, delivered and its sandbox run clean on that environment | Architect | OCIP-02 onward |
| P4 | Revised #7 approved and delivered | Architect | OCIP-05 |
| P5 | Dependency approval of the exact graph producer, lock and interpreter | Architect; Product Owner for licence risk | OCIP-03 |
| P6 | Dependency approval and licence position for infrastructure images; installation grant naming the bundle digest | Architect, Product Owner | OCIP-18 |
| P7 | Scoped local-model credential and approved endpoint for synthetic qualification | Product Owner, gateway owner | OCIP-11 |

## Sequence

| Order | Package | Repository | Outcome |
| --- | --- | --- | --- |
| 1 | OCIP-01 | foundry | Adopt the approved Amendment 007 candidate (documentation merge) |
| 2 | Revised #5 | forgev2 | Sandbox boundary proven |
| 3 | OCIP-02 | forgev2 | Commissioning core: module contract, journal, record; read-only discovery |
| lane B | OCIP-17 | forgev2 | Infrastructure definitions and modules; no host change (recommended: starts after 3) |
| lane B | OCIP-18 | forgev2 and operator | Reference installation under grant; independent verification |
| 4 | OCIP-03 | forgev2 | Locked offline producer install and verification; register |
| 5 | OCIP-04 | forgev2 | Builder, isolation negative controls, store, provenance, recovery |
| 6 | Revised #7 | forgev2 | Trusted checkout synchronisation |
| 7 | OCIP-05 | forgev2 | Delivery triggers, main reconciliation, `forge-graph`, outcome gate |
| **—** | **Value checkpoint** | | **Architect decides continue, supplement, replace or stop** |
| 8 | OCIP-06, 07 | forgev2 | Working-tree snapshots and instructions; field contract and application modules |
| 9 | OCIP-08, 09, 10 | forgev2 | Ingestion and outage proofs; delivery gates; two test applications |
| 10 | OCIP-11, 12, 13 | virgil | Enforced profile and local-model qualification; reports; fault-to-recovery proof |
| 11 | OCIP-14, 15 | virgil | Customer-scoped estate; cross-application proof |
| 12 | OCIP-16 | each changed repository | Documentation, fresh-agent commissioning, release evidence |
| 13 | Pilot package | pilot product | Separate approval |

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
| [ENGINE-SANDBOX-TEST-001 revision](work-orders/DRAFT-01-sandbox-test-revision.md) | Prove the boundary |
| [FV2-SYNC-001 revision](work-orders/DRAFT-02-sync-revision.md) | Current checkout without manual work |
| [OCIP-02a](work-orders/DRAFT-03-commissioning-core.md) | Commissioning core, read-only |
| [OCIP-04a](work-orders/DRAFT-04-graph-builder-isolation.md) | Isolated builder and negative controls |
| [OCIP-17a](work-orders/DRAFT-05-infrastructure-definitions.md) | Shared stack definitions, bundle digest, disposable first start |

Drafts lack an Issue, a verified `host:/path` and approval, so none meets the Work Order contract yet.

## Real-runtime rehearsal (before the affected dispatch)

| Before | Rehearsal |
| --- | --- |
| Revised #5 | Account, sandbox dependencies and one harmless specialist run |
| Every approval | Each reviewer role runs its required read-only checks in a real dispatch ([lesson](https://github.com/maff0000/foundry/issues/4)) |
| OCIP-03 | Offline locked install in a disposable virtual machine |
| OCIP-04 | Isolated build as the builder identity, kill and rerun |
| OCIP-05 | Specialist reads a snapshot and is refused a write; web-interface merge reconciles |
| OCIP-18 | Full stack in a disposable virtual machine with restore, before the reference environment |
| OCIP-11 | Local model: tool calls through the adapter, valid report, rejected mutation; each agent runtime refused a command |

## Assurance

| Proof | Where | Package |
| --- | --- | --- |
| Install with and without existing producer; idempotency; recovery; rollback; hooks preserved | Clean and pre-provisioned VM | 02, 03 |
| Isolation matrix per execution context | Development environment | 04, 05 |
| Stale and wrong graph; source and document change; rename; delete | Fixtures against clean build and source search | 04, 06 |
| Worktrees, switch, commit, merge, external merge, interrupted reconciliation | Disposable repository through the real engine | 05 |
| Infrastructure matrix in the [infrastructure design](infrastructure-design.md) | Disposable VM, then reference | 17, 18 |
| Ingestion, metrics, health, revision, application outage independence | Reference stack | 08, 10 |
| Local-model qualification; mutation rejection; injection resistance; customer isolation | Synthetic faults, two scopes | 11, 14 |
| Fault report, handover, recovery verification; cross-application correlation | Two test applications | 13, 15 |
| Fresh-agent and fresh Orchestrator commissioning from records only | New sessions, clean VM | 16 |

Auditor, Tester and DevSecOps stay fresh and independent; every automated check has a negative control; mocks alone do not pass; the Architect accepts the exact candidate.

## Documentation

Written within the Work Order that builds the behaviour, from observed commands, with limits, failure modes and recovery: installation, configuration, troubleshooting, recovery, security, version management, handover and upgrade.

## Release, upgrade and rollback

See [scaffolding design](scaffolding-design.md#release-upgrade-and-rollback). Protected live engine installations are not upgraded by this programme.
