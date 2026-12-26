# OCIP-001 — updated acceptance matrix (2026-11-30)

**States:** `DRAFTED` text exists for review; `DESIGNED` described, nothing built; `MEASURED` observed, limits stated; `PARTLY` some evidence, items open; `NOT PROVEN`; `BLOCKED` needs a named decision or prerequisite; `DONE` the action itself is complete. Nothing is accepted: the Architect decides. No state below means a capability operates.

F = FOUNDRY candidate; V = this ForgeV2 design.

## Decisions and corrections

| Ref | Acceptance evidence required | Where | State |
| --- | --- | --- | --- |
| D1 | Programme approval recorded | FOUNDRY #10 | DONE as transcription; countersignature open |
| D2 | Exact candidate with canonical changes reviewed together | F | DRAFTED |
| D3, D4 | Pinned isolated structural producer; semantic `NOT_PERFORMED` in records | F codebase intelligence; V lifecycle; deployment schema | DESIGNED; schema rejection tested |
| D5 | Local default; external processing only with scoped authorisation | F `VIRGIL.md`, authorisation and report schemas | DRAFTED; schema rejections tested; not enforced by any runtime |
| D6 | Supported platform, compatibility, security, licence | V infrastructure pins | PARTLY; paper assessment; licence clearance open |
| D7, D12 | Manifest and deployment record; responsibilities | F operations contract | DRAFTED; engine checks not built |
| D8 | Readiness verified | V reconciliation | BLOCKED: bootstrap execution approval, protection, run and key grant |
| D9 | Complete assurance then approval | V evidence | PARTLY; approval not requested |
| D10 | Private VIRGIL repository | Private repository | DONE: created with initiation Issue only |
| D11 | Failure recorded; commissioning and acceptance held; scoped exception | F; V outcome gate | DESIGNED |
| D13 | Bounded exactly approved Work Orders | #5, #7 | DRAFTED: #5 conditionally approved, not dispatchable; #7 HELD; others not approvable |
| A1 | External merge and interrupted reconciliation tests | V lifecycle | DESIGNED; timer limits accepted, with no starvation, to prove |
| A2 | Negative controls in each real execution context | V lifecycle matrix | NOT PROVEN |
| A3 | Identities, attestations, vulnerabilities, licences, register, offline, upgrade, monitoring | V evidence | PARTLY; approval HELD. Register, upgrade and rollback exercise, monitoring, licence review and sandbox proof open; see evidence for signatures and interpreter |
| A4 | Local model performs tool use and reporting within boundaries | F `VIRGIL.md`; V paths | NOT PROVEN; persistent credential directed, not issued |
| A5 | Gap to proposal to verified shared installation | F `ROGUE.md` A4; V infrastructure | DESIGNED |
| A6 | Benchmark, task comparison, criteria and threshold | V evidence; F criteria | PARTLY; coverage and relationships measured on small corpus; task accuracy, context consumption, query usefulness and scale not measured |

## Permanent infrastructure requirements

| # | Requirement | State |
| --- | --- | --- |
| 1–3 | Amendment, standards, `ROGUE.md`, scaffolding, canonical infrastructure standard | DRAFTED |
| 4, 5 | Version-controlled definitions; reusable modules | DESIGNED; **no definition or module exists** (OCIP-17 engineering) |
| 6–8 | Verify at commissioning and start; provision or reuse; one stack per environment | DESIGNED |
| 9 | First reference installation after approval | BLOCKED: no definitions or bundle digest; licence direction; capacity assessment; no grant |
| 10 | Existing platforms and unrelated services preserved | Rule DRAFTED; nothing changed on any host |
| 11 | Documentation from verified deployment evidence | NOT STARTED: no deployment |
| 12 | Fresh Orchestrator commissioning proof | NOT PROVEN; planned |
| 13 | Positive and negative tests | Listed; none run |
| 14 | Machine-verifiable checklist | DRAFTED: section I and delivery readiness item; no verifier exists |
| 15 | Changes update definitions, register, documents and tests together | Rule DRAFTED |

## Other ruling requirements

| Ref | Requirement | State |
| --- | --- | --- |
| §6 | Scaffolding safety properties | DESIGNED |
| §7 | Evidence states never counted as pass; continuous documentation; fresh-agent exercise | DRAFTED; not exercised |
| §8 | #5 and #7 reconciled | PARTLY: #5 conditionally approved; #7 HELD |
| §8 | Sandbox, versions, early rehearsal, small Work Orders, value checkpoint | DESIGNED; none run |
| §9 | Pilot reconciliation at a Work Order boundary | Later; the pilot application was not touched |
| §11 | Exclusions | Observed in both candidates |

## Second ruling

| Ref | Requirement | State |
| --- | --- | --- |
| SR-1 | Independent infrastructure lane after OCIP-02 with verified capacity | Plan updated; thresholds DRAFTED |
| SR-2 | Amendment 007 accepted; no indefinite exemption | Condition DRAFTED as FND-066 in Amendment 008; adoption pending |
| SR-3 | Experimental thresholds; isolation failures block | Recorded; nothing measured against them since |
| SR-4 | Host timer with limits, credential boundary, recovery | DESIGNED; none tested |
| SR-5 | Outcome refusal and exception semantics | DESIGNED |
| SR-6, SR-7 | Canonical definitions; recorded roots | Recorded in design |
| SR-8 | Non-root identity; lane assessment; one bootstrap | DONE: assessment; DRAFTED: corrected bootstrap, rehearsed with stand-ins; approval held |
| SR-9 | VIRGIL-owned loop; qualification and permissions | DESIGNED; NOT PROVEN |

## Infrastructure simplification

| Ref | Requirement | State |
| --- | --- | --- |
| S-1 | Existing log platforms outside the programme | DONE in records: conflict checks only |
| S-2 | Persistent gateway credential | Requirement DRAFTED; not issued |
| S-3 | Virtual machine only where demonstrated | [Analysis](existing-facilities.md): no prerequisite; V1, V2 and V3 `NOT RUN` |
| S-4 | Reuse first | Applied to the plan |

## Build-host governance

| Requirement | Where | State |
| --- | --- | --- |
| `ROGUE.md`, commissioning, scaffolding, infrastructure record, Work Order contract, checklist | FOUNDRY Amendment 008 | DRAFTED |
| Six capability classes; authorised host record | Amendment 008 | DRAFTED; schema rejections tested |
| Positive and negative decisions | Amendment 008 validator | Examples pass; **they enforce nothing** |
| Engine verifies actual identity, fails closed, no relocation | [Preflight](build-host-preflight.md), DRAFT-06 | DESIGNED; **not enforced today** |
| Independent assurance tests | Checklist J7, DRAFT-06 | NOT PROVEN |
| Inventory and removal of earlier use of an inference host | Restricted record | DRAFTED; removal not approved or performed |
