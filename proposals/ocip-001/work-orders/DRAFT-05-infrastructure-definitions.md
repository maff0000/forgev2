# DRAFT — OCIP-17a shared infrastructure definitions

**Not approved. Not dispatchable.** Repository `maff0000/forgev2`; base: after OCIP-02. Independent lane after OCIP-02 ([ruling 1](../delivery-plan.md#sequencing-decided)).

**Outcome:** canonical, version-controlled definitions of the core shared stack with a reproducible bundle digest and an unattended first start proven in an isolated disposable Compose project on the designated host. This is what an installation grant would name.

**In scope:** Compose and configuration templates for the five core services of the [infrastructure design](../infrastructure-design.md); image lock by digest; bundle digest tool; static checks; infrastructure record template; register entries; operator documentation written from the disposable run. New files under `infrastructure/virgil/`, `tests/infra/`, `docs/infrastructure/`.

**Excluded:** any persistent installation or host change; optional components, agent and monitor; `apply` against an existing platform; customer environments.

**Acceptance (observable):**
1. Two bundle builds of one revision give one digest; changing a definition, configuration template or lock changes it.
2. Static checks fail on each seeded violation: unpinned image, missing ownership label, wrong name prefix, port bound to all interfaces, embedded or default secret, missing resource limit.
3. In an isolated disposable project run by an operator, from the bundle alone, in a mount namespace that hides the installed engine, after the capacity check: unattended first start reaches healthy; a marked log event is ingested and retrieved; a metric is scraped and queried; a test alert reaches a local receiver; unauthenticated access is rejected; data survives restart; a second run changes nothing; teardown removes only that project's resources and other containers, volumes, networks and ports are unchanged.
4. Every image has a register entry with version, digest, licence, support status and advisory source.

**Assurance:** Engineer, Auditor, Tester (assessing operator-run results and negative controls), DevSecOps. Host reboot and off-host exposure are not claimed. Split before approval if it cannot fit the specialist limit.

**Blockers:** P1, P3, P4 and P7; OCIP-02; operator for container runs; Issue; verified `host:/path`; exact-version approval.
