# OCIP-001 — ForgeV2 engine design candidate

**Status: REVISED PROPOSAL. No engine file is changed. Nothing here is approved, dispatched or installed.** Rulings of 30 November 2026 are recorded on [FOUNDRY #10](https://github.com/maff0000/foundry/issues/10), including the third Architect ruling. Governance candidates: FOUNDRY [Amendment 007](https://github.com/maff0000/foundry/pull/11) (Architect accepted at `5d90a45`, adoption pending) and [Amendment 008, build-host governance](https://github.com/maff0000/foundry/pull/12) (Architect accepted at `9b63162`, adoption pending).

| Document | Content |
| --- | --- |
| [Acceptance matrix](acceptance-matrix.md) | Every ruling requirement, its evidence and its present state |
| [Graphify lifecycle](graphify-lifecycle.md) | Builds, main reconciliation (A1), isolation (A2), failure behaviour (D11) |
| [Graphify evidence](graphify-evidence.md) | Identity, probes, dependency assessment (A3), benchmark (A6) |
| [Infrastructure design](infrastructure-design.md) | Canonical definitions, modules, readiness, model access, candidate pins (A5) |
| [Build-host preflight](build-host-preflight.md) | Host identity and role enforcement in the engine |
| [Existing facilities and capacity](existing-facilities.md) | What needs no virtual machine, the tests that need more, capacity thresholds |
| [Development-lane bootstrap](bootstrap/bootstrap-forgev2-dev-lane.sh) | Corrected candidate, **execution approval held**: [run sheet template](bootstrap/operator-run-sheet.template.sh), [rehearsal](bootstrap/rehearsal-2026-11-30-corrected.txt); superseded candidate's [rehearsal](bootstrap/rehearsal-2026-11-30.txt) |
| [Scaffolding design](scaffolding-design.md) | Commissioning tool, module contract, safety, release and rollback |
| [#5 and #7](work-order-reconciliation.md) | Exact versions and status, lane verdict, readiness |
| [Delivery plan](delivery-plan.md) | Sequence, checkpoint, rehearsal, assurance |
| [Draft Work Orders](work-orders/) | Drafts 03 to 06; 01 and 02 are superseded by the submitted versions |
| [Wheel lock](graphify-wheel-lock.sha256) | Assessed dependency set (not an approval) |
| [Benchmark](benchmark/graph_benchmark.py) | Hand-written ground truth and runner |
| [Checklist mapping](checklist-item-to-work-package.tsv) | Item to work package |

## Corrections A1 to A6

| ID | Design | Proof state |
| --- | --- | --- |
| A1 automatic reconciliation | Close-out step, entry checks and one scheduled check; private mirror; atomic pointer | **Designed. Not built or tested.** Scheduled check approved (ruling 4) |
| A2 isolation | Builder and query profiles; per-context negative control matrix | **Designed. No control proven under an engine context** |
| A3 supply chain | Digests, attestation presence, advisories, licences, offline reproducibility | **Partly assessed; approval HELD.** Signature and interpreter results are in the [evidence](graphify-evidence.md). Open: register entries, upgrade and rollback exercise, monitoring in operation, licence review, sandbox proof |
| A4 local inference | Core of the FOUNDRY candidate `VIRGIL.md` with model qualification | **Designed; primary path approved (ruling 9). Tool use and reporting with a local model not proven** |
| A5 shared infrastructure | Canonical definitions, modules, grant, readiness | **Designed. Nothing defined as code or installed** |
| A6 usefulness | Criteria and replacement threshold; controlled and multi-language benchmark | **Partly measured.** Calls missed in identified forms; the 0 of 83 result stands. Task accuracy and context consumption not measured |

## A4: runtime paths assessed for local inference

From vendor documentation and source reading; none run.

| Path | Finding |
| --- | --- |
| **Small VIRGIL-owned investigation loop over an OpenAI-compatible endpoint with typed adapters (approved primary)** | Uses the serving stack's native interface; outbound calls and tool surface are fully ours; code to write and maintain |
| Claude Code against a local model | Technically offered by serving and gateway projects; the vendor states it does not support non-Claude models behind a gateway. Needs explicit switches to stop background traffic |
| Codex against a local model | Needs a Responses-compatible endpoint; metrics and plugin sync are on by default and must be disabled; model metadata needs care |
| Claude Code or Codex with their vendors' hosted models | Portable where a data-processing authorisation permits; synthetic data for approved tests |

**Approved (ruling 9):** the small VIRGIL-owned loop with typed restricted adapters against an approved local OpenAI-compatible endpoint. Claude Code and Codex remain portability interfaces. Model qualification and enforced permissions must be proven. No autonomous monitoring or remediation.
