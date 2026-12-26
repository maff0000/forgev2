# DRAFT — OCIP-02a commissioning core, read-only

**Not approved. Not dispatchable.** Repository `maff0000/forgev2`; base: recorded after prerequisite Work Orders.

**Outcome:** `forge-commission` can discover and report a host and repository without changing either, and produce a schema-valid append-only commissioning record.

**In scope:** module contract (`discover`, `plan`, `verify`; `apply` and `rollback` defined but refusing); journal and record writer; modules `host.identity`, `host.discovery`, `repo.identity`, `repo.topology`, `repo.protect`; a pinned copy of the adopted FOUNDRY checklist by digest; unit and fixture tests; operator documentation. New files under `plugin/commission/`, `tests/commission/`, `docs/commissioning/`; one command added to the guard's allowed set.

**Excluded:** any installation or write outside the record directory; network access beyond the verified repository remote; specialist access; `forge-start` changes; third-party dependencies.

**Acceptance (observable):**
1. Discovery of a seeded repository and host leaves a before-and-after digest of both identical.
2. Every checklist item in scope reports a defined state; items without a module report `NOT_ASSESSED` and the aggregate is not a pass.
3. Foreign hooks, settings and skills are inventoried and unchanged.
4. A killed run resumes or reports incomplete; no partial record is read as complete.
5. `apply` refuses without an approved plan digest.
6. Existing engine tests pass; the guard refuses every other new invocation form.

**Assurance:** Engineer, Auditor, Tester (real run as the PL on the development environment), DevSecOps (write containment, secret handling). Four-execution limit.

**Blockers:** P1–P3; Issue; verified `host:/path`; exact-version approval.
