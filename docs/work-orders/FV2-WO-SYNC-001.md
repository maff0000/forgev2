# FV2-SYNC-001 — Trusted PL-owned synchronisation of exact approved Git baseline

**WORK ORDER CANDIDATE, version v2.0 — engineering authority requires explicit Architect approval of the commit that adds this file, on [ForgeV2 Issue #7](https://github.com/maff0000/forgev2/issues/7).**

It replaces the version at `4cf2e5942c1deb1cccf90c44b31ba24c850aa1cb`. The approval of 2026-11-15 covers only that commit and does not carry over. No specialist execution is recorded under it; counters are held under this WO ID and are not reset. Every material change is listed at the end.

## Problem, decision and outcome

FOUNDRY-approved application WOs cannot execute when the PL's canonical checkout is stale, because `forge-start` creates a WO worktree from local `main` without fetching and the PL guard forbids ordinary Git writes. The root Rogue session's `runuser ... git pull --ff-only` is denied by Claude's `[Undermining Oversight]` classifier. It is inappropriate to ask Matt to perform routine Git synchronisation manually.

**Outcome:** one normal ForgeV2 PL startup can, entirely within the trusted PL-owned plugin tooling, validate and fast-forward a clean canonical `main` from the expected GitHub repository to an **explicitly approved SHA** before creating the WO branch. It then executes a Work Order under existing independent-review and ledger rules. No Rogue-as-PL Git operation or classifier workaround.

The distinction is architectural: a trusted plugin command run **as the PL in the sanctioned PL session** owns its normal Git administration. Rogue continues to orchestrate but does not impersonate `forgev2-pl`. A rejected call to this supported tool remains BLOCKED; never use alternative wrappers or permission edits to hide a denial.

## Authoritative identity and constraints

- **WO:** `FV2-SYNC-001`
- **REPO:** `maff0000/forgev2`.
- **ISSUE:** https://github.com/maff0000/forgev2/issues/7
- **Source base (starting commit):** `adb89037ea1f166720659e188cf4e0d5e9f4482a` (`main`, 2026-11-30). The defect is present there: engine code is unchanged since the earlier base `63b6b8a`.
- **Development location:** the **designated development host** (identity in the restricted host record), `ROOT` `/srv/src/forgev2/main`, `WORKTREES` `/srv/src/forgev2/worktrees`, WO worktree `fv2-sync-001`. Observed host name and machine-identity digest must equal the record and the record must give the host the development and testing roles; otherwise BLOCKED. No other host without Product Owner approval. `/srv/forgev2` is the protected installation and is never a development root.
- **Host direction:** Product Owner build-host governance direction of 2026-11-30, [recorded on FOUNDRY #10](https://github.com/maff0000/foundry/issues/10#issuecomment-7281718667).
- **Identity and credential:** the non-root `forgedev` account with its own Claude login and one write deploy key on `maff0000/forgev2` only. No GitHub API token, no root credential, no application project's key. The lane is created by the Product Owner with the reviewed bootstrap (`8b1e83a7cc00b5c3173c18b99cfb4d938c93eddc`, SHA-256 `3487fbf4455684a090614be0b9546f01a491173d5d3ab78995b748cf33cdfed7`), approved separately on this Issue.
- **Delivery branch:** `forge/FV2-SYNC-001` only. No forced pushes. The deploy key cannot open a PR; the Orchestrator opens it. `main` was observed unprotected on 2026-11-30: the PL pushes only the delivery branch.
- **Execution mode:** supervised engine development. Fresh PL, Engineer, Auditor, Tester and DevSecOps sessions as `forgedev`, each **started by the Product Owner** (FV2-D020). The PL performs ordinary Git in the development checkout and persists the per-role counters (at most four executions each) in its log. The installed engine's delivery loop is **not** used: its specialist sandbox is not yet accepted on this host (FV2-D021). Supervised sessions are not sandboxed and share the account that holds the deploy key; reviewers verify remote refs before and after.
- **Launch limit:** the Orchestrator does not start, impersonate or wrap these sessions. The earlier permission refusal of an Orchestrator `runuser` operation remains binding. An Orchestrator-initiated launch is untested and needs an explicit Product Owner grant through a supported permission control before it is tried.
- **Order:** may proceed independently of ENGINE-SANDBOX-TEST-001, but the two are not run concurrently. If `main` has advanced **only** by the ENGINE-SANDBOX-TEST-001 merge when this candidate is ready, the PL merges `main` into the delivery branch (no rebase, no force) and all three reviewers repeat on the merged head, within the same counters. Any other movement of `main` is BLOCKED and returned.
- **Governing FOUNDRY:** adopted `main` at `39cc45c25aa5305b60f4c4af1557bee8cec0bf20`: `GOVERNANCE.md`, `standards/work-order-contract.md`, `standards/secure-engineering.md`, `delivery/rogue-handoff.md`. Proposed Amendments 007 and 008 are not relied on.
- **Authority:** Matt expressly directed “fix it. this is a foundry/forgev2 failing someone and it is stupid” on 2026-11-15, referring to the inability of Rogue/PL to sync a stale checkout after an exact WO was approved. The Architect is responsible for the bounded engine correction and acceptance under adopted FOUNDRY governance. Matt's direction is not blanket permission to install unreviewed code, change access policies, bypass Claude's tool classifier or alter unrelated projects.
- **Capacity:** start only with at least 8 GiB available memory, memory pressure `full avg300` below 1.0, at least 20 GiB free and inodes below 90 %; record the measurement.

## Implemented code scope

Only:
1. `plugin/bin/forge-start`
2. `plugin/lib/forgelib.py`
3. `plugin/skills/deliver/SKILL.md`
4. `plugin/README.md`
5. `plugin/ORCHESTRATOR.md`
6. `tests/test_forgev2.py` and narrowly scoped `tests/host/**` test fixture(s) if necessary
7. This WO and directly relevant delivery evidence under `docs/evidence/**` / `.forge/FV2-SYNC-001/**` as permitted by ForgeV2 delivery-record protocol.

No new third-party dependency, new login/subscription, root daemon, standalone always-on sync service, broad Git permission, altered specialist sandbox, changed execution counters, new merge authority or modifications to any application repository. Build-host record verification is **not** in this WO: it changes the same `forge-start` code and follows as a separate Work Order.

## Required implementation

A. **Explicit opt-in, pinned startup.** Add `forge-start --sync-main <EXPECTED_FULL_40_HEX_SHA>` for NEW WOs. This is not a fetch of “latest”; the SHA must be supplied by an approved WO/Architect record. A malformed/absent expected SHA when `--sync-main` is requested causes FAIL. Legacy `forge-start` with no sync option keeps its existing behaviour and test compatibility; document the hazard of stale local main and standardise the pinned form in the PL skill for WOs with exact main baseline.

B. **Safe sequencing before network/write.** In existing `forge-start`, before any fetch: require a non-root PL process, check actual hostname/verified target paths; `forgelib.check_repo` including exact single canonical `origin` fetch and push, effective URL rewrite rejection and non-redirected credentials; confirm top-level repo and PL owner; `HEAD` symbolic branch exactly `main`; clean canonical checkout including untracked files; no existing ledger for this WO and no conflicting active WO/sync attempt. Obtain a PL-private per-repo lock before any sync/worktree operation, retaining it across both to avoid races.

C. **Fetch and exact remote check.** In the trusted PL Python tool, run Git via subprocess argument arrays, never a shell; use the existing sanitised Git environment and existing repo-local `core.sshCommand`. Fetch only `refs/heads/main` from verified `origin`, with tags and submodule recursion disabled, fixed command/timeout and no user-supplied option injection. Disable repository-controlled hooks and fsmonitor for trusted mutations. Resolve the fetched commit object and require it to be **exactly** `--sync-main` SHA. If GitHub main moves, fail `REMOTE_BASE_CHANGED`; do not silently pick a newer (unapproved) tip.

D. **True FF or stop.** Check local `main` HEAD is an ancestor of the exact fetched commit. Fail before changing local main for any divergence, unexpected checkout state, branch mismatch, auth/network error or missing object. Fast-forward only using a fixed safe Git operation; NO reset, force, rebase, clean or merge commit. Verify clean working tree, canonical remote and new local HEAD exactly equal to the pinned approved SHA *before* creating a worktree or ledger. Journal whether the sync was a no-op or fast-forward and its old/new HEADs.

E. **Work Order identity and resume.** Create `forge/<WO>` exclusively from verified new local main, store `base_sha` and sync provenance in the protected ledger, and retain existing four-execution counters. Resuming an existing WO **never** performs another remote fetch or changes its recorded base. A mismatched supplied expected SHA for a resume is an error rather than permission to reinterpret work. No change to `forge-commit` / `forge-push` guard rules: specialists still cannot modify Git.

F. **Fail closed, no new infrastructure.** Every Git failure returns `BLOCKED`/specific reason before specialist dispatch. Do not print private key material, environment variables or sensitive remote output. The plugin stays portable to other FOUNDRY projects; there is no special BLG path or client-specific bypass in generic engine code.

## Must-pass tests and review

1. Offline local bare-remote fixture: stale clean `main` → pinned expected ref → correct FF and worktree base. Repeat same pinned SHA is no-op. Run without GitHub access; no production keys in tests.
2. Remote SHA newer/different from expected -> deterministic fail before main/worktree changes; no picking latest.
3. Dirty or untracked canonical changes; main divergence; wrong local branch; missing/full SHA mismatch; malformed SHA; unexpected remote URLs, URL rewrite; host mismatch, PL ownership mismatch and root execution -> fail closed.
4. Failure and interruption cases: no network, auth denied, fetch timeout, concurrent starts, post-fetch remote movement, hook/config injection probes, symlink roots or gitdir.
5. Existing ledger resume -> no fetch/no base change/no counter reset; only one new WO worktree and ledger on successful startup.
6. Verify invariant: all subsequent forge-commit/forge-push identity and gitleaks gates unchanged; guard still rejects direct PL git pull/fetch; all specialists remain offline/socket-less.
7. `python3 -m unittest discover -s tests -v` (complete engine suite) run as `forgedev`: no failure other than the one recorded baseline failure (`test_private_paths_unreadable_by_commands_and_file_tools`, which cannot pass for a non-root account because it overrides `HOME`; baseline at the base: 90 run, 1 failure, 1 skipped, Debian 12, Python 3.11.2) and no new skip. Plus a smoke test on the designated host as `forgedev`: an anonymous HTTPS clone of the public engine repository in a disposable directory, local `main` deliberately set back, candidate `forge-start --sync-main <current main SHA>` with positive and negative cases, independently witnessed. No credential is used; the authenticated SSH path is proven only against fixtures, and this limit is reported.
8. Independent Engineer, Auditor, Tester and DevSecOps on an unchanged committed head, identical candidate SHA and valid per-role execution counters. Any changed head restarts applicable review. A code review by the Architect alone is not independent verification.

## Longer-term automation and operational requirements

- The approved application WO must expose its exact expected base SHA in the intake/PL prompt; `KNOWN_COMMIT` alone is an ancestry/identity marker, not a remote-tip assertion. The new option must be distinguishable and tested.
- A fast-forward is routine **PL Git administration**, not new product scope. The PL may proceed without Matt's keyboard actions when this trust boundary is genuinely enforced.
- Rogue must monitor terminal status without asking Matt for another `runuser` or one-off Bash script; ChatGPT session wake-up and multi-project Gateway routing are separate limitations and not “fixed” by this WO.

## Stop, handover and deployment

The mission continues autonomously through the approved bounded code/test/review cycle once the development lane, host identity and normal platform permissions are verified. Report `BLOCKED` only for true missing access, origin or host identity, insufficient capacity, failed negative tests, exhausted specialist counters or policy/tool refusal; do not bypass them.

Rogue returns one `READY_FOR_ARCHITECT` report with exact PR/candidate SHA, full tests, same-head independent verdicts, path diff and rollout/rollback plan. **No self-merge or live installation.** The Architect separately reviews and approves the candidate; installation into the root-owned protected engine is a distinct controlled operation with its own Product Owner approval. Preserve the installed revision and a tested rollback.

**Acceptance of this WO ends at the verified candidate.** The operational outcome (an installed build synchronising an application checkout to its approved commit without the Product Owner acting as Git operator, and refusing a wrong tip, dirty or divergent branch) is proven by a separate pilot after installation, under that application's own authority. The earlier version named an application commit (`22264ee4c7d8797b0900c1f98fd14887b05f0e1c`) for that pilot; its currency is **unverified** and it is not part of this WO.

**Exact version:** After this file is committed, the Architect must explicitly approve its full commit SHA and blob in [Issue #7](https://github.com/maff0000/forgev2/issues/7). Any subsequent amendment to this WO requires a new exact approval before dispatch.

## Material changes from the approved version `4cf2e59`

| # | Before | Now |
| --- | --- | --- |
| 1 | Base `63b6b8a`; FOUNDRY `84fedf0` | Base `adb8903`; FOUNDRY `39cc45c` |
| 2 | Development host to be populated at dispatch | Designated development host with verified identity, roles and capacity |
| 3 | PL `forgev2-pl`, ForgeV2 delivery intake and ledger | **Supervised sessions as `forgedev`**, counters in the PL log. **Architect decision required.** If ForgeV2 self-delivery is required instead, this WO must wait for sandbox acceptance on this host and be re-issued on the resulting base |
| 4 | New repository key unspecified | One deploy key, forgev2 only; the Orchestrator opens the PR |
| 5 | Launch through "a supported PL launch mechanism" | Product Owner starts sessions; Orchestrator launch untested |
| 6 | Complete suite; PL-host smoke with test-only credentials | Recorded non-root baseline; anonymous-HTTPS smoke, no credential |
| 7 | Application pilot as final acceptance | Separate gate after installation |
| 8 | No rule for a moved `main` | One defined integration with full re-review |

Requirements A to F, tests 1 to 6 and 8, the file allowlist and the exclusions are unchanged apart from the added build-host exclusion. Sections A, C and E describe the behaviour of the delivered tool, including its ledger; that is unaffected by how this WO is delivered.

