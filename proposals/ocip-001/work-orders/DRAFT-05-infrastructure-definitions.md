# DRAFT — OCIP-17a shared infrastructure definitions

**Not approved. Not dispatchable.** Repository `maff0000/forgev2`; base: after OCIP-02. Position follows the [sequencing decision](../delivery-plan.md#sequencing-decision-needed-first).

**Outcome:** canonical, version-controlled definitions of the core shared stack with a reproducible bundle digest and an unattended first start proven in a disposable virtual machine. This is what an installation grant would name.

**In scope:** Compose and configuration templates for the five core services of the [infrastructure design](../infrastructure-design.md); image lock by digest; bundle digest tool; static checks; infrastructure record template; register entries; operator documentation written from the disposable run. New files under `infrastructure/virgil/`, `tests/infra/`, `docs/infrastructure/`.

**Excluded:** installation or change on any persistent host; optional components, agent and monitor; `apply` against an existing platform; customer environments.

**Acceptance (observable):**
1. Two bundle builds of one revision give one digest; changing a definition, configuration template or lock changes it.
2. Static checks fail on each seeded violation: unpinned image, missing ownership label, wrong name prefix, port bound to all interfaces, embedded or default secret, missing resource limit.
3. In a disposable virtual machine, from the bundle alone and without the engine installed: unattended first start reaches healthy; a marked log event is ingested and retrieved; a metric is scraped and queried; a test alert reaches a local receiver; unauthenticated access is rejected; data survives restart; a second run changes nothing.
4. Every image has a register entry with version, digest, licence, support status and advisory source.

**Assurance:** Engineer, Auditor, Tester (disposable virtual machine), DevSecOps. Split before approval if it cannot fit the specialist limit.

**Blockers:** P1 to P3 and P6; disposable virtual machine authority; Issue; verified `host:/path`; exact-version approval.
