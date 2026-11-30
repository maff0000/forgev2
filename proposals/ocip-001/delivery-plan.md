# Proposed delivery plan — milestones, work packages, assurance, documentation

**Status: PROPOSAL.** Nothing is approved for dispatch. `OCIP-nn` names a work package, not a Work Order. A Work Order contract needs a verified development `host:/path`, which does not yet exist for engine development, and an exact approved artifact. Checklist items per package: [mapping](checklist-item-to-work-package.tsv).

## Prerequisites (before any dispatch)

| # | Prerequisite | Owner |
| --- | --- | --- |
| P1 | Recorded decisions on this package, and a durable record of Product Owner approval of the programme direction | Architect, Product Owner |
| P2 | A designated engine-development host, root and worktree parent, separate from installed engines, with a verified PL route | Product Owner |
| P3 | A disposable VM class for sandbox, install and observability proofs (nested sandboxing is not provable in an ordinary container) | Product Owner, infrastructure owner |
| P4 | A real sandbox boundary check on that host, and the disposition of ForgeV2 #5 | Architect, Orchestrator |
| P5 | Disposition of ForgeV2 #7 (stale canonical checkout): its fix should land before OCIP-05 changes `forge-start` | Architect |
| P6 | Dependency approval of the exact Graphify wheel and lock | Architect |
| P7 | Creation of the VIRGIL repository (before OCIP-11) | Product Owner |

## Milestones and work packages

| M | Package | Repository | Outcome | Depends on |
| --- | --- | --- | --- | --- |
| M0 | (this package) | — | Baseline, discovery, architecture | — |
| M1 | OCIP-01 | foundry | Amendment 007, standards and schemas adopted with validator (documentation delivery) | P1 |
| M1 | OCIP-02 | forgev2 | Commissioning core: module contract, journal, record; read-only host and repository modules | P2–P4, 01 |
| M2 | OCIP-03 | forgev2 | Locked offline Graphify install and verification; register | P6, 02 |
| M2 | OCIP-04 | forgev2 | Snapshot builder, store, provenance, recovery | 03 |
| M2 | OCIP-05 | forgev2 | Delivery lifecycle triggers, `forge-graph`, specialist access, guard changes | P5, 04 |
| M2 | OCIP-06 | forgev2 | Working-tree snapshots, project session instructions, semantic status | 05 |
| M3 | OCIP-07 | forgev2 | Field contract, manifest validation, identity, log, health and revision modules | 02 |
| M3 | OCIP-08 | forgev2 | Log, metric and alert verification against a disposable stack, including outage behaviour | P3, 07 |
| M3 | OCIP-09 | forgev2 | Observability and manifest in specialist instructions and delivery gates | 06, 07 |
| M3 | OCIP-10 | forgev2 | Two disposable test applications commissioned end to end; acceptance record | 08, 09 |
| M4 | OCIP-11 | virgil | Role package, adapter service, enforced profile, negative and injection tests | P7, 10 |
| M4 | OCIP-12 | virgil | Report tooling, handover module | 11 |
| M4 | OCIP-13 | virgil | Fault, report, engineering handover, correction and recovery verification on a test application | 12 |
| M5 | OCIP-14 | virgil | Customer-scoped registry, relationships, scope refusal | 12 |
| M5 | OCIP-15 | virgil | Cross-application fault correlation on the two test applications | 14 |
| M6 | OCIP-16 | all (at least one Work Order per repository changed) | Runbooks, integrated release, fresh-agent documentation exercise, assurance evidence | 13, 15 |
| M7 | Pilot package | pilot product | Separate approval after M6 acceptance | M6 |

M3 does not depend on M2 except at OCIP-09, and M5 does not block standalone use. Before approval each package is split into Work Orders small enough for an Engineer execution to finish within the engine's 30-minute specialist limit, with correction capacity. OCIP-02, 05, 08 and 11 each bundle several deliverables. Expect about 20 to 30 engineering Work Orders for OCIP-02 to 16; this range is a judgement, not yet demonstrated. Splitting happens before approval, never after an execution limit is exhausted.

## Early real-runtime feedback (before the affected dispatch)

| Before | Rehearsal on the real development host |
| --- | --- |
| OCIP-03 | Offline locked install on a clean VM |
| OCIP-04 | Snapshot build inside `bubblewrap` as the PL account, with kill and rerun |
| OCIP-05 | A real specialist dispatch reads a snapshot and is refused a write to it |
| OCIP-08 | A marked event round-trips through the actual log stack version |
| OCIP-11 | Both agent products run headless under the managed configuration and are refused a command |
| Every Work Order approval | Each reviewer role runs its required read-only checks, with permitted commands, in a real dispatch context ([lesson of 30 November](https://github.com/maff0000/foundry/issues/4)) |

## Independent proof

Disposable environments with the pinned software; each automated check has a negative control; mocks alone do not pass.

| Required proof | Where | Package |
| --- | --- | --- |
| Host without / with approved Graphify; idempotency; recovery and rollback; hook preservation | Clean VM and pre-provisioned VM | 02, 03 |
| Empty repository; existing project without a graph | Fixtures | 04 |
| Stale and incorrect graph; source and document changes; renames; deletions | Fixtures, compared with an independent clean build and source search | 04, 06 |
| Concurrent worktrees; branch switch, commit, pull, merge; interrupted and failed updates | Disposable repository through the real engine | 05 |
| Specialist access from real dispatch context | Engine on development host | 05 |
| Real log ingestion and query; metrics and health; revision attribution | Disposable stack | 08, 10 |
| VIRGIL read-only investigation; rejected mutations; injection resistance | Adversarial fixtures in logs, source and graph | 11 |
| Customer and project isolation | Two scopes, cross-access attempts | 11, 14 |
| Fault report, handover, post-correction verification | Test application | 13 |
| Real cross-application fault correlation | Two independently commissioned test applications | 15 |
| Fresh-agent commissioning from documentation only | New session, clean VM, no conversation history; defects returned to the owning package | 16 |
| Graph accuracy, index and refresh time, resources, representative Claude task consumption with and without graph access | Fixed question set with source-verified answers, several runs each | 05, pilot |

Independence: Auditor, Tester and DevSecOps stay fresh and separate; the Architect accepts the exact candidate; a self-test is never the certificate for its own control.

## Documentation plan

Written inside the Work Order that builds the behaviour, from observed commands, with limitations, failure modes and recovery. No document is accepted before the thing it describes runs.

| Document | Repository | Package |
| --- | --- | --- |
| FOUNDRY amendments; observability standard; manifest specification; OFR contract; checklist and evidence contract | foundry | 01 |
| Scaffolding architecture; host bootstrap and installation | forgev2 | 02 |
| New-project commissioning; existing-project onboarding | forgev2 | 02, completed in 10 |
| Graphify integration and maintenance | forgev2 | 04–06 |
| Operational acceptance | forgev2 | 10 |
| `VIRGIL.md`; installation and use; security and permission boundaries | foundry, virgil | 11 |
| Estate commissioning | virgil | 14 |
| Troubleshooting; recovery, upgrade and rollback; external software register; assurance evidence | each | with each package, consolidated in 16 |

## Execution budget

Engine limits apply unchanged: at most four executions per specialist per Work Order. The planning range is 20 to 30 engineering Work Orders. Time and cost estimates drawn from delivery history are in the restricted annex; this work is newer and riskier than that history. Project Lead session consumption has not been measured. Set a checkpoint after OCIP-05 to compare actual with estimate before approving M3 to M5.

## Release, upgrade and rollback

See [scaffolding design](scaffolding-design.md#release-upgrade-and-rollback). Third-party upgrades are separate dependency decisions: new lock, rerun of the evidence probes and affected proofs, side-by-side install, rollback by path. Review Graphify and other pins on advisories and at least quarterly.

## Pilot

A bounded onboarding package for the first pilot application is proposed in that product's own repository. It starts after M6 acceptance, needs its own approval, injects faults only in an isolated copy, and changes nothing in the active application.
