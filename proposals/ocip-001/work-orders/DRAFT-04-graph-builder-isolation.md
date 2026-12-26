# DRAFT — OCIP-04a isolated graph builder

**Not approved. Not dispatchable.** Repository `maff0000/forgev2`; base: after OCIP-03.

**Outcome:** a content-keyed snapshot is built from Git objects in the isolation profile, validated and published atomically, with negative controls proven as the real builder identity.

**In scope:** materialisation, isolation profile, output validation, provenance, store and recovery as in the [lifecycle design](../graphify-lifecycle.md) sections Build, Identity and A2 (PL context rows). New files under `plugin/intel/`, `tests/intel/`, `docs/intelligence/`.

**Excluded:** delivery triggers, reconciliation, specialist access, query command, producer installation or upgrade, model extraction.

**Acceptance (observable):**
1. Two builds of one revision from different paths give equal node and link sets and complete provenance.
2. A documentation-only change yields a new key and marks the earlier snapshot `stale`.
3. Every A2 row applicable to the builder passes its negative control; a deliberately weakened profile makes the matching control fail.
4. A kill at each step leaves no snapshot readable as current; rerun succeeds.
5. Hostile fixtures execute nothing and change nothing outside the output.
6. Unrepresented eligible files are listed; an empty-source repository reports `AWAITING_SOURCE`.

**Assurance:** all four roles; DevSecOps attempts escape from the builder. Restricted hardening evidence is held outside this repository.

**Blockers:** P1–P5; Issue; verified `host:/path`; exact-version approval.
