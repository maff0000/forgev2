# DRAFT — FV2-SYNC-001, proposed revision

**Not approved. Not dispatchable.** Issue: [#7](https://github.com/maff0000/forgev2/issues/7).

| Field | Change from the approved artifact (`4cf2e5942c1deb1cccf90c44b31ba24c850aa1cb`) |
| --- | --- |
| Base | Current `main` after the revised #5 merge, recorded in the revision |
| Environment | The designated engine-development environment with verified `host:/path` |
| Identity and credential | Per the identity choice and the 2026-11-15 credential review: existing authorised lane first; launch permission checked before any new credential; repository-scoped; no application credential reused or copied |
| Scope, required implementation, must-pass tests, exclusions | Unchanged, including: non-root PL, no root override, no new daemon, unchanged sandbox and counters |
| Compatibility note | URL verification and locking written so graph reconciliation can reuse them; reconciliation itself is out of scope |

**Blockers:** revised #5 result; credential; exact-version approval. If the Architect chooses the shared root profile instead, this Work Order's identity rules must be redesigned and re-reviewed, not waived.
