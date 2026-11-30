# DRAFT — OCIP-19a build-host preflight

**Not approved. Not dispatchable.** Repository `maff0000/forgev2`. Base: `main` after FV2-SYNC-001, which changes the same `forge-start` code. Design: [build-host preflight](../build-host-preflight.md). Governance: FOUNDRY Amendment 008 candidate; this Work Order cannot be approved before it is adopted or the Architect states the exact revision that governs.

**Outcome:** ForgeV2 refuses to start, dispatch, commit or push on any machine other than the one the approved host record designates for that activity.

**In scope:** host-record loading and trust checks; identity observation; class and activity checks in `forge-start`, `forge-dispatch`, `forge-commit`, `forge-push`; ledger fields; negative tests; correction of the named-host statements listed in the design; `DECISIONS.md` row; installation instructions for the record.

**Excluded:** `forge-graph` and infrastructure commands (their packages call the same check); creating or approving any project's record; remote execution; changes to sandbox settings, counters or specialist roles.

**Acceptance (observable):**
1. On the designated host with a valid record, an existing delivery fixture runs unchanged.
2. Each case in the design's test list ends `BLOCKED` with its reason and leaves repository, worktree and ledger unchanged.
3. No argument, environment variable or configuration file writable by the PL changes a decision.
4. A record or identity change between start and dispatch blocks dispatch.
5. The engine suite shows no new failure against the recorded baseline; each new test fails when its check is reverted.
6. No file in the engine plans an installation or default on a named host.

**Assurance:** Engineer, Auditor, Tester on the designated host, DevSecOps.

**Blockers:** FV2-SYNC-001 merged; governing FOUNDRY revision; Issue; verified `host:/path`; exact-version approval.
