# Proposed design — modular commissioning scaffolding

**Status: REVISED PROPOSAL, no engine change made.** Implements the FOUNDRY candidate commissioning standard.

## Placement

| Concern | Home |
| --- | --- |
| Standards, schemas, checklist, VIRGIL role | FOUNDRY |
| Commissioning tool, modules, Graphify lifecycle, delivery gates | ForgeV2 |
| VIRGIL runtime, adapters, estate registry code | New VIRGIL repository |
| Manifest, instrumentation, runbooks | Each application |

Commissioning is a separate command (`forge-commission`), not a step inside the delivery loop, so a project using another delivery engine can still be commissioned and a delivery never installs anything. VIRGIL does not import ForgeV2.

## Shape

Python standard library, installed with the root-owned engine at an exact revision. Each module declares: ID, checklist items served, scope (`host`, `repository`, `external`), required authority, dependencies and versions, and five independent operations:

| Operation | Rule |
| --- | --- |
| `discover` | Read-only; safe anywhere; states what it searched |
| `plan` | Pure: discovery in, exact change list and reversal out; digest of the plan |
| `apply` | Only an approved plan digest; journals before each change |
| `verify` | Observes behaviour, with a negative control; no changes |
| `rollback` | Reverses journalled changes it still owns; reports what it cannot reverse |

## Safety properties and how each is shown

| Property | Mechanism | Proof |
| --- | --- | --- |
| Idempotent | Desired-state comparison | Second apply writes nothing |
| Recoverable | Append-only journal; atomic rename | Kill at each step, resume |
| Non-destructive | Ownership ledger and marked blocks; refuse to change what it does not own | Seeded foreign hooks, skills and settings unchanged by digest |
| Version-pinned | Lock file of digests; offline install from a verified local store | Altered artifact refused |
| Auditable | Record of plan, approval, journal, results | Reconstructed by a fresh reader |
| Portable | Host facts discovered, never defaulted | Clean disposable hosts of two supported distributions |
| Reuse first | Compatible shared services referenced, not duplicated; no new always-running service | Second project adds no service |
| Authority-aware | `host` and `external` scopes need their own approval | Apply without it is `BLOCKED` |

## Module set

Module names are exactly the checklist's `capability` values. Modules homed in the VIRGIL repository implement the same module and record contract without importing ForgeV2.

| Modules | Home |
| --- | --- |
| `agent.access`, `agent.skills`, `engine.compat`, `host.authority`, `host.deps`, `host.discovery`, `host.identity`, `host.isolation`, `repo.identity`, `repo.protect`, `repo.register`, `repo.secrets`, `repo.topology` | ForgeV2 |
| `graph.benchmark`, `graph.config`, `graph.init`, `graph.install`, `graph.isolation`, `graph.lifecycle`, `graph.query`, `graph.reconcile`, `graph.recover`, `graph.semantic`, `graph.supply`, `graph.verify` | ForgeV2 |
| `infra.*` (see [infrastructure design](infrastructure-design.md)) | ForgeV2 |
| `manifest.gate`, `obs.alerts`, `obs.delivery`, `obs.graylog`, `obs.health`, `obs.identity`, `obs.independence`, `obs.logs`, `obs.metrics`, `obs.otel`, `obs.redaction`, `obs.revision` | ForgeV2 |
| `core.accept`, `core.docs`, `core.evidence`, `core.idempotency`, `core.journal`, `core.state` | ForgeV2 |
| `handover.accept`, `handover.alerts`, `handover.docs`, `handover.graph`, `handover.identity`, `handover.obs`, `virgil.egress`, `virgil.enforce`, `virgil.install` | VIRGIL repository |
| `estate.register`, `estate.relate`, `estate.scope`, `estate.verify` | VIRGIL repository |

Application modules connect to shared infrastructure. The `infra.*` modules establish it once per environment from canonical definitions, only under a recorded grant; see the [infrastructure design](infrastructure-design.md).

## Engine protections kept

Existing identity gates, PL-only Git, sandboxed specialists, execution limit, secret scan, protected installations and no-force push are unchanged. Commissioning never runs as a specialist and never relaxes the guard. New engine commands are added to the guard's allowed set explicitly and tested negatively.

## Applications

Language-specific logging and metrics helpers are small, versioned packages adopted per project through dependency approval, never cross-project source imports. The first is for the pilot's language only.

## Release, upgrade and rollback

An engine release is an accepted `main` commit installed root-owned beside the previous one; each PL launch names one install path. Upgrade: install, run the engine self-tests and `forge-commission verify` on a disposable project, switch new launches. Rollback: launch with the previous path; snapshots are keyed by producer and configuration so old and new never mix; record formats are versioned and readers refuse unknown versions. In-flight Work Orders finish on the engine that started them. Nothing is upgraded on a host without its own approval.

## Build-host record

Commissioning installs the approved host record with the trust rules of the [build-host preflight](build-host-preflight.md) and reports a missing or stale record as a failed mandatory item. It never creates or edits the record's content.
