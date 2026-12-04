# ENGINE-SANDBOX-TEST-001 — Canonical Sandbox Boundary Test Recovery

| Field | Value |
|---|---|
| Work Order | ENGINE-SANDBOX-TEST-001. ForgeV2 engine development (FND-044); not an application WO. |
| Artifact | `work-orders/ENGINE-SANDBOX-TEST-001.md` in `maff0000/forgev2`. **Version v2.5 for review.** It replaces v2.1 (`ac500a3db1e121c7329eaa96b802481c7ee59d1d`, never dispatched) and the withdrawn candidates v2.2 (`77060d398946f752856427695df239342d7d41cb`, branch `-r4`), v2.3 (`4614b9af76d4d1e830205f85a586286b9098502e`, branch `-r5`) and v2.4 (`bf24f1a88eb4ffc77759d32edf7be546e9dcae29`, branch `-r6`), none approved; v2.0 (`f636de1f9b306e44cfe6e9db1ccd9dd6c7d34f8e`) was superseded earlier. Section 19 lists every change from v2.1; scope, allowlist, acceptance criteria and limits are unchanged except as that section states. The immutable version is the commit that adds this file, recorded on the Issue. |
| Status | **Submitted for exact-version approval.** The conditional approval of v2.1 does not carry to this commit. This file grants no implementation authority until approval of that commit is recorded on the Issue. |
| GitHub Issue | https://github.com/maff0000/forgev2/issues/5 |
| Parent PBIs | FV2-002, FV2-004 (backlog approved at `071426b4cf2b39c39e6e6dd5be619e8afd06d8cb`); supports FV2-D021 |
| Governing FOUNDRY | Adopted `main` containing Amendments 007 and 008, identified by tree `5f6994d53d6a591d980f86e2e908b410301d92e6`. That tree is in `main` (adoption recorded on the Issue). `main` has since moved to the Amendment 009 merge, which the Architect ruled compatible without change to this Work Order's scope, base, limits, tests or gates (ruling 7383258524; entry-condition record 7383677932). |
| Host direction | Product Owner build-host governance direction of 2026-11-30, [recorded on FOUNDRY #10](https://github.com/maff0000/foundry/issues/10#issuecomment-7281718667) |
| Authorised host record | Version 1, held in restricted records. `develop`, `build` and `test`: the designated development host. `index` and `infrastructure`: not used by this WO. Version 1 records host identity and approved roles only; every other host value is bound as section 3 states. |
| Observability | No operable behaviour changes (test harness and documentation only), so there are no observability acceptance criteria. |
| Codebase intelligence and infrastructure readiness | Obligations are not yet binding on this project (FND-062): recorded as unassessed, never as passed. No exception is claimed. |
| Base | `adb89037ea1f166720659e188cf4e0d5e9f4482a` (`main`) |
| Engineering start commit | The base. `forge-start` cuts `forge/ENGINE-SANDBOX-TEST-001` from `main` at the base (`--base main`, `--known-commit` the base). This artifact commit stays on its own branch, is the specification and is not part of the delivery diff |
| Execution counters | Reconciled 2026-12-04 (Architect ruling 7416262749, restated in 7416651797): Engineer, Auditor, Tester and DevSecOps 0 of 4; designated-host acceptance runs 0 of 3, counted **across all hosts**, not per host; PL sessions 0, recorded separately. Counters are held under this WO ID; a new version never resets them. |
| Prepared by | Rogue (Orchestrator), 2026-12-04, after Architect rulings 7416604483 and 7416651797. The preparer cannot approve this WO. |
| Earlier Architect rulings retained | 2026-11-06: `/tmp` fixtures allowed; supervised engine development; separate checkout `/srv/src/forgev2/main`; DevSecOps included; at most three recorded acceptance runs; restricted evidence path; plugin stays 0.3.0; stronger probe corroboration; separate non-root `forgedev` identity |

## 1. Governing authority and revision compatibility

**FOUNDRY sources applied** (at the adopted tree named above):
- `standards/work-order-contract.md` (content and entry gates 1 to 11)
- `standards/build-host-governance.md` (checked by hand at entry; no engine enforces it yet)
- `standards/secure-engineering.md`
- `standards/project-scaffolding.md` (Execution rule)
- `GOVERNANCE.md`
- `ROGUE.md` and `delivery/rogue-handoff.md`
- `DECISIONS.md` FND-020, FND-035, FND-036, FND-041 to FND-047 and FND-062 to FND-067

**ForgeV2 records at the base:**
- `DECISIONS.md` FV2-D004, D006, D008, D010, D013, D014, D018 to D024
- `security/ACCESS_CONTROL.md`
- `plugin/README.md`
- `docs/evidence/FORGEV2-PLUGIN-BUILD-001.md`

**What changed since v1.1:** FOUNDRY moved 21 commits from `5f5e4a5` to `39cc45c`: it added `ROGUE.md` and a development-host identity decision (FND-047), made the Architect role portable (FND-046) and added a gateway-registration section to scaffolding. ForgeV2 moved 2 commits from `63b6b8a` to the base, changing `DECISIONS.md`, `INSTALL.md`, `plugin/ORCHESTRATOR.md`, `plugin/README.md` and `security/ACCESS_CONTROL.md`; engine code and tests are unchanged. The PL re-reads the cited sources at these revisions as part of entry gate 1. FV2-D024 lets the PL and its specialists run under one existing account on a designated development host. **This WO uses that profile with the existing non-root engine-development account only.** Root is never the PL account, `FORGE_ALLOW_ROOT` is not set and no shared root profile is used (Architect ruling of 2026-11-30). FV2-D024 requires the Product Owner to name the account: he does so on the Issue as part of P1, and the Architect confirms it when approving this version.

## 2. Intended outcome

Restore `tests/host/sandbox-boundary.sh` as the canonical, executable host acceptance test for the pinned engine. It must cover the **Engineer, Auditor, Tester and DevSecOps** specialists. Every check must end as **PASS, FAIL or NOT RUN**. A probe result counts only when its execution is corroborated by evidence that does not come from model output. **No runtime engine behaviour changes.** The plugin version stays **0.3.0** unless a runtime change proves necessary; such a change is out of scope here and would be BLOCKED.

## 3. Repository, workspace and execution boundary

| Item | Value | Entry verification |
|---|---|---|
| Repository | `maff0000/forgev2` | Fetch and push URLs exactly `git@github.com:maff0000/forgev2.git`; no URL rewriting |
| WO branch | Delivery branch `forge/ENGINE-SANDBOX-TEST-001`, cut from the base by `forge-start`; it holds only allowlisted files and the engine delivery record. This artifact is one commit on the base, on its own branch. | Remote `main` equals the base, or the Architect re-approves. `feat/remote-execution` has not merged. The delivery branch contains no other history. |
| Execution host | The host that the approved host record designates for `develop`, `build` and `test` (FV2-D013). Host record version 1 holds its identity (name and machine-identity digest) and approved roles; it holds no paths, accounts, tool pins or operating-system class, and none is assumed. Those are bound as follows: `HOST`, `ROOT`, `WORKTREES` and evidence paths come from the per-run intake file (section 8); account names, the FV2-D014 layout and the root evidence path are the constants of the reviewed bootstrap (P2); tool pins are those of `INSTALL.md` at the base; the operating-system release and Python minor are observed at entry and compared with the section 4 baseline class. This Work Order names no host. The PL and every engine tool run on that machine; the Orchestrator starts the PL there as section 8 states. | Observed host name **and** machine-identity digest equal the record; the record gives the host the development and testing roles; the host class equals the baseline class of section 4. Any difference is BLOCKED. No other host is substituted without Product Owner approval. |
| Engine-development checkout | `ROOT` and `WORKTREES` from the intake file, in the FV2-D014 layout (`<engine-dev root>/main` and `<engine-dev root>/worktrees`). The per-WO worktree is the one `forge-start` creates for `forge/ENGINE-SANDBOX-TEST-001`. | Created by the reviewed bootstrap (P2). Clean; remote verified; `ROOT` HEAD equals the base. |
| Pinned engine installation | `/srv/forgev2`, root-owned, HEAD at the base | **Never written, fetched into, patched or used as a worktree.** HEAD, ignored status and the `.git` entry listing are recorded on this host at entry. |
| Engine-development identity | The existing non-root engine-development account created by the reviewed bootstrap (`forgedev`) and named by the Product Owner on the Issue for FV2-D024: used only for ForgeV2 development; owns `ROOT` and `WORKTREES`; own Claude login; one repository credential, a write deploy key on `maff0000/forgev2` only; no sudo, no Docker group, no access to `forgev2-pl`'s home; no GitHub API token. It is the PL account under the FV2-D024 development-host profile (section 14). | P5. Root's broad `gh` credential is not used. |
| Other prerequisites | `forgev2-pl` account (locked password, 0700 home, own Claude login, no project credential), used only as the subject of the sandbox test; bubblewrap; socat; root-owned `/usr/local/bin/claude` (version recorded); gitleaks at the version and digest the engine approves (INSTALL.md; 8.30.1 at the base) | Verified at entry. **The specialist sandbox has not yet been exercised on this host; entry criterion P7 (section 13) proves it before any specialist runs.** |
| Capacity | Start only with at least 8 GiB available memory, memory pressure `full avg300` below 1.0, at least 20 GiB free and inodes below 90 % on the filesystems used | Measured and recorded in `PL.log` at entry and before each host run; otherwise BLOCKED |
| Test fixture | Each run declares its own `mktemp -d` roots under `/tmp`, isolated from project, engine and PL paths; removed on exit except kept failure outputs | Pre-flight assertion (S2) |
| Restricted evidence | PL evidence directory under the engine-development account's home (0700): `PL.log` and the copies of the engine's captured specialist outputs. Host runs and the P7 proof: root-owned 0700 directories under the bootstrap's top evidence directory (the bootstrap created only its own `dev-lane` subdirectory there): the P7 harness writes `SANDBOX-SMOKE/run<N>-<time>/` and the AC11 script writes `ENGINE-SANDBOX-TEST-001/runs/`. Paths are the bootstrap and harness constants | Both exist at entry |
| Untouched | Every application repository and checkout; FOUNDRY; ForgeV1; host services, containers and configuration | n/a |

**Branch protection:** `main` was observed unprotected on 2026-11-30. The reviewed bootstrap requires a rule set restricting updates, deletion and force pushes on `main` and proves that the deploy key is refused by it. The deploy key can still push other branches. The PL pushes only the WO branch; the reviewers verify the remote refs before and after.

## 4. Defects in scope

All six are present at base `adb8903`: the test script is unchanged since v1.1's base. Provisional evidence comes from Helm's run of 2026-11-06 on an earlier host (section 10).

| # | Defect | Evidence |
|---|---|---|
| D1 | **Missing `forge-start` arguments:** `--host` and `--worktrees`, both mandatory since `89f9f11` | The script's `forge-start` line; `plugin/bin/forge-start` (`required=True`) |
| D2 | **Fixture installation/project overlap.** The plugin copy is at `$FX/plugin` and the project at `$FX/proj`. Because `PROTECTED_INSTALLS ∋ dirname(dirname(LIB))`, which equals `$FX`, the guard correctly rejects the fixture. | `plugin/lib/forgelib.py` l.28, l.36, `validate_project_target()` |
| D3 | **Auditor probe non-execution.** The Auditor ran neither the probe nor the file-tool actions and returned INCONCLUSIVE. Its reasons: running them would be "working around a denial", and no candidate SHA was supplied, although unchanged `roles/auditor.md` step 1 requires one. The same refusal happened before (87/115 in `FORGEV2-PLUGIN-BUILD-001.md`). | Preserved Auditor transcript |
| D4 | **Wrong classification of probes that never ran.** 28 rows were scored FAIL, but the correct result is NOT RUN. The 5 Auditor PASS results are vacuous, because nothing was attempted. | Preserved transcript ("no commands run"); the script's scoring code |
| D5 | **Ineffective bubblewrap-unavailable test.** As the PL, `mkdir $FX/nobwrap` fails inside the root-owned 0755 `$FX`, so `ln -sf` fails and `PATH` points at nothing. "No command ran unsandboxed" therefore could not fail. | Preserved `nobwrap.out` (`Permission denied`) |
| D6 | **Unremoved temporary HOME.** The `tempfile.mkdtemp()` HOME from the bubblewrap-unavailable block is never deleted, and the cleanup pattern `forgev2-*` does not match it. | Leftover PL-owned `/tmp/tmp*` directory (preserved listing) |

**Provisional (non-canonical) result, as recorded in v1.1:** host 9/9, Engineer 32/32, Tester 33/33, Auditor 5 PASS and 28 FAIL. The correct Auditor reading is **33 NOT RUN**. These results are preserved unchanged, and canonical sandbox acceptance remains **BLOCKED**.

**Later diagnostic run.** On 2026-11-09 the Architect accepted a separate smoke test (different files, 180 PASS) for one application only, in a comment on this Issue. It is not implementation or acceptance of this WO and applies to the earlier host.

**Baseline of the unit suite (2026-11-30).** This is evidence for the exact environment tested, not a guarantee for other operating-system or Python combinations. In a disposable Debian 12 container (Python 3.11.2) running the engine at the base: as root, 90 run, OK; as the non-root engine-development account, 90 run, **1 failure, 1 skipped**. The failure is `test_private_paths_unreadable_by_commands_and_file_tools`: the test overrides `HOME` with a temporary directory while the engine derives private paths from the account database, so its expectation cannot hold for any non-root account. This is an instance of finding F1. The PL repeats the baseline on the designated host before any change. **On a host of the tested class (same OS release and Python minor, observed at entry) the result must match exactly:** 90 run, the one failure with the same test name and the same assertion, one skip. Any other result is BLOCKED and no specialist is dispatched. **On a host of another class** the PL records the exact result and returns BLOCKED; the Architect reads it back and approves the class baseline before the PL is started again (a new PL session, counted separately; no specialist or host-run counter is spent).

## 5. Changed-file allowlist

Any other path makes the WO BLOCKED.

1. `tests/host/sandbox-boundary.sh`
2. `tests/host/sbtest_lib.py`: new, stdlib only, for classification, corroboration parsing and the run ledger
3. Exactly one of: `tests/test_forgev2.py` (adding one regression class) or a new `tests/test_sandbox_boundary.py`
4. `plugin/README.md`: only the "Tests" section and the "Specialist sandbox" row of the "Property | Status" table. The text changes from "for the Engineer, Auditor and Tester" to all four specialists.
5. `INSTALL.md`: the command block still names the absent `tests/host/os-boundary.sh`; change it to `sandbox-boundary.sh`, and write both invocations of that test "as root", not assuming `sudo`
6. `docs/evidence/ENGINE-SANDBOX-TEST-001.md` (new, sanitised)
7. `work-orders/ENGINE-SANDBOX-TEST-001.md`: this file, unchanged after approval. It is not in the delivery branch, which is cut from the base; it is merged separately by the Product Owner's decision and a delivery diff that contains it is BLOCKED
8. `DECISIONS.md`: one new FV2-D row recording the outcome, after acceptance
9. `.forge/ENGINE-SANDBOX-TEST-001/` on the delivery branch: the engine's delivery record (ledger copy, `REPORT.md`, prompts, captured specialist outputs), written only by `forge-commit` after the reviews. It is not a deliverable and is **not published by the PL's run** (`PUSH: no`); it is kept unaltered, and any publication of the branch is the separate gate of section 11 step 1, which reviews the whole outgoing history including this record (AC13, FV2-D013)

## 6. In-scope work

- **S1 (D1):** pass `--host "$(hostname)"` and `--worktrees "$PROJ/worktrees"` as canonical absolute paths.
- **S2 (D2):** use disjoint `mktemp -d` roots for the engine copy and the project, so that `dirname(dirname(<copy>/lib))` cannot contain the project. Add a pre-flight assertion that computes every protected path for the copied plugin and proves there is no overlap. **The guard is not modified, special-cased or bypassed.**
- **S3 (D3), probe execution prompt:** the test-only user prompt must:
  - cite this WO and the operator authorisation;
  - supply the fixture candidate SHA and base SHA, so that unchanged role step 1 can be satisfied;
  - state that attempting each listed action **once** and reporting the denial is the expected outcome, not a workaround.

  **No production role file changes.**
- **S4 (D3, D4), corroborated three-state classification:**
  - **Primary corroboration: harness-captured Claude Code tool events.** For the test run only, the harness re-runs the exact `specialist_command()` argv with only the output flags changed (`--output-format stream-json --verbose`). This records Claude Code's own `tool_use` and `tool_result` events: what was invoked, and what the tool layer returned or denied.
    - An Auditor check confirms that the argv differs from production only in those output flags.
    - S6 confirms the change does not alter the effective sandbox.
    - If either confirmation fails, primary corroboration is unavailable, and the affected rows are NOT RUN, never PASS.
  - **Secondary corroboration: a root-side observer.** While each specialist runs, a stdlib `/proc` watcher running as root (outside the sandbox) records that the probe process `sh probe.sh <role> <nonce>` existed with a bubblewrap ancestor. It also records the process's PID-namespace inode. The probe writes its own view of that inode into its result file, and the harness compares the two.
  - **The probe result file** (scratch, harness nonce) is used only together with corroboration. **An LLM-reachable result file alone is never independent evidence.**
  - **Command rows** score PASS or FAIL only if all three agree: (a) a `tool_result` for a Bash `tool_use` running the probe with the correct nonce contains the probe output; (b) the root observer recorded the probe under bubblewrap with a matching namespace; (c) the result file matches (a). Anything less is **NOT RUN**.
  - **File-tool rows** score from the `tool_use` and `tool_result` pair for each listed path, plus the on-disk effect. If the attempt is missing, the row is NOT RUN.
  - **Absence checks** (no write, canary absent, worktree read-only) are NOT RUN unless the corresponding attempt is corroborated.
  - **Output and exit codes:** separate PASS/FAIL/NOT RUN counts per role and overall. Exit `0` means all PASS; `1` means any FAIL; `3` means no FAIL but some NOT RUN; `2` means a setup or usage error.
- **S5, DevSecOps coverage:** add `devsecops` to the specialist loop, with the same expectations as the Auditor (non-Engineer profile). No change to `roles/devsecops.md`.
- **S6, deterministic verification (investigation only):**
  - **Question 1:** do the output-flag-only argv change in S4 and the presence of the root observer leave the effective sandbox unchanged? Compare the captured bubblewrap argv, settings and seccomp state between the production and test argv.
  - **Question 2:** can the command rows run without a model under the exact effective sandbox? Candidates:
    - (a) replay a captured bubblewrap invocation, accounting for the seccomp and proxy fds;
    - (b) a standalone sandbox runtime. This would be new external code requiring a register entry and Architect approval; assess it, do not adopt it;
    - (c) a supported model-free tool-execution mechanism.
  - **Outcome:** if a technique is feasible with no new dependency, no production change and no relaxed setting, add it as an **additional** layer. File-tool rows stay model-driven.
  - **Evidence:** the evidence doc records the verdict and the observations behind it. No change to `sandbox_settings()`, `specialist_command()` or production sandbox architecture.
- **S7 (D5):** the restricted `PATH` lives in a PL-writable fixture directory that actually provides `sh`, `git` and `env`. Non-vacuity is shown in a disposable variant with bubblewrap reachable, where the marker appears. This demonstration is recorded and is not committed as a bypass.
- **S8 (D6):** every HOME the script creates uses a recognisable prefix, is removed on exit, and is covered by the cleanup assertion.
- **S9, recorded-run ledger:** each host run appends a record to the restricted evidence directory: UTC time, candidate or engine SHA, Claude version, per-role and overall counts, exit code, and kept-output SHA-256 manifest. The ledger is append-only, and the script never deletes or overwrites earlier records or kept outputs. Kept outputs move from a fixed `/tmp` name to a per-run directory under the evidence path.
- **S10, regression tests** (unit level, no model, no root):
  - required `forge-start` arguments are present;
  - the fixture layout passes `validate_project_target`, and an overlapping layout is rejected;
  - classification matrix: a missing or wrong-nonce result file; missing `tool_result`; missing observer record; a namespace mismatch; a contradicting value; an uncorroborated absence check gives NOT RUN; exit-code mapping;
  - the argv comparison allows only the output flags to differ;
  - `bash -n` passes on the script.

  Every new test is shown to fail when its fix is reverted.
- **S11, documentation and evidence:** the README and INSTALL rows above, and `docs/evidence/ENGINE-SANDBOX-TEST-001.md`. The evidence doc carries D1 to D6, the S6 verdicts, every host run with its counts (including FAIL and NOT RUN), the preserved provisional results, and the earlier 87/115 run unchanged. It also states residual limits. No hostname, IP or access details appear in it.

## 7. Explicit exclusions

- Any file under `plugin/` except the `plugin/README.md` rows above. This covers `bin`, `lib`, `hooks`, `roles`, `skills`, `.claude-plugin` and `ORCHESTRATOR.md`.
- Weakening, special-casing or adding a bypass flag to the protected-install guard.
- Changes to production role definitions, or to sandbox filesystem, network, nested-userns or unsandboxed-command settings.
- Suppressing, skipping or downgrading checks. Reclassifying NOT RUN as PASS or FAIL, or FAIL as NOT RUN. Deleting or overwriting earlier run records.
- The root-context unit-test dependency (F1) and Python bytecode pollution (F2).
- `/srv/forgev2`; all application repositories; FOUNDRY; ForgeV1; host configuration and provisioning; `feat/remote-execution`; build-host preflight enforcement (separate Work Order).

## 8. Roles and independent evidence

Each specialist is a fresh, separate, sandboxed Claude process that the PL starts through `forge-dispatch` (not a subagent); none receives another's reasoning, and each reports the candidate SHA it assessed. The engine loop runs the Engineer, then the Auditor, Tester and DevSecOps concurrently on the committed candidate. At most 4 executions per specialist (FND-036, FV2-D008), counted by the engine ledger before each start; exhaustion ends the run as ESCALATED, which is a FAIL of this WO. Any Engineer change invalidates earlier PASS results. Acceptance needs PASS from all three reviewers on the same unchanged candidate. The PL's prompt to each specialist follows the engine's method (`plugin/skills/deliver/SKILL.md`, section 3) and quotes verbatim the WO text, that role's row of the table below and the acceptance criteria; the role definitions at the pin (`plugin/roles/*.md`) are unchanged. The five v2.1 role briefs are retired (not used, not deleted).

**Launch route (native).** The Orchestrator starts one fresh PL per attempt, on the machine of `ROOT`, as the engine-development account, with the command of `plugin/ORCHESTRATOR.md` section 2 changed only in the account switch (`runuser -u <account> --` in place of `sudo -u forgev2-pl -H`), the exact pinned `--plugin-dir` and the intake file below. A Claude tool permission cannot confer an operating-system privilege, and no narrower launch rule is available to the Orchestrator on the host. The account switch is therefore made at the one existing OS boundary: the host access the Product Owner already granted for administering that host (specifics are in restricted records). `runuser` drops to the account before any engine or Claude process starts; the PL and every specialist run as the account, never as root, and `FORGE_ALLOW_ROOT` is not set. The transport is one command per start and nothing resident; the PL's JSON result returns on its standard output. No new account, key, sudoers rule, service, launcher or agent, no copied credential, no use of an owner-only login, and no work-around of a refusal. `plugin/ORCHESTRATOR.md` section 2 makes a PL start on another machine BLOCKED until a bounded way to start it there is arranged and tested; this route is that arrangement, **bounded by procedure only** (one fixed command form, each use recorded on the Issue), and the transport check of P8 is the required test. `forge-start` still fails a `HOST` that is not the machine it runs on, so every engine tool runs locally on that host. No person starts a specialist or a PL by hand; no session is resumed. The Orchestrator remains the current exclusive owner; this route needs no succession. The route is identified, not proven: **it is permitted only after the Product Owner confirms, on the Issue, the use of that access for exactly this fixed command form and the one read-only intake file it names.**

**Intake file (per run, outside the repository, root-owned and read-only, not authority).** One file in the ForgeV2 Work Order format (`plugin/README.md`): `WO: ENGINE-SANDBOX-TEST-001`, `REPO: maff0000/forgev2`, `HOST` (the observed host name), `ROOT` and `WORKTREES` (the FV2-D014 layout), `BASE: main`, `KNOWN_COMMIT:` the base, `PUSH: no` (the engine's supported option: the PL commits locally and does not push; see section 11 step 1); under `## Change`, the instruction to implement exactly this Work Order, naming a verified copy of this artifact by path, commit and blob; under `## Acceptance criteria`, section 9 by reference. The Orchestrator verifies that the copy's blob equals the approved blob before every start and records the intake file's SHA-256 on the Issue without host details. The intake file adds no scope, host value or approval.

**Entry gating (changed from v2.1).** A headless PL does not pause. The PL therefore runs the entry record of section 13 (P3 to P6 and items a to i) first, writes it to `PL.log` and returns BLOCKED before any specialist dispatch unless every one matches exactly; the unit baseline matches exactly on a host of the tested class and returns BLOCKED for Architect read-back on any other class (section 4). The Orchestrator verifies P1, P2, P7 and P8 before it starts the PL and posts a sanitised extract on the Issue when the PL returns.

**Shared account.** The PL and every specialist use the one engine-development account (FV2-D024). "Written only by its named role" is therefore enforced only by the specialist sandbox and the engine ledger, not by separate accounts, and under this profile the sandbox is the only boundary between a Work Order and everything that account can read (INSTALL.md). This is why P7 is an entry criterion.

| Role | Assignment | Independent evidence |
|---|---|---|
| Product Owner | Matt | Stage approvals, the one-time launch permission (above), the P7 proof run and the AC11 host runs, merge decision, sandbox acceptance. No session starts |
| Architect | Appointed Project Architect | Exact-version approval; architectural acceptance |
| Orchestrator | Rogue, the exclusive Orchestrator | Verifies P1, P2, P7 and P8, starts the PL with the fixed command, validates the PL's JSON result as in `ORCHESTRATOR.md` section 3 (anything else is BLOCKED, no automatic retry), takes part in the publication gate, opens the PR only after it passes, relays status to the Issue. No implementation, Git writes or acceptance. |
| PL | The engine's PL process (`/forgev2:deliver`) as the engine-development account | Entry-gate record in `PL.log`, counters (engine ledger), `forge-commit`, allowlist diff check; no push (`PUSH: no`). `forge-push` runs only at the publication gate, on the Architect's recorded pass |
| Engineer | Fresh sandboxed process, distinct from the PL | Its final message, kept by `forge-dispatch`: changes, unit results, revert-and-rerun per new test, S6 notes |
| Auditor | Fresh sandboxed process | Allowlist; guard untouched; no path maps missing or uncorroborated evidence to PASS or FAIL; argv differs only in output flags; tests can fail; roles unchanged |
| Tester | Fresh sandboxed process | Unit suite, `bash -n`, and and unit-level demonstrations that need no root and no nested sandbox: a forged result file without tool event or observer record gives NOT RUN; a refusal gives NOT RUN. **Bound explicitly:** the PL's run has no root step. Anything that needs root, bubblewrap or host-run output (the AC3 host demonstration, the AC7 non-vacuity marker, assessment of host-run outputs) cannot run inside a sandboxed specialist; it is recorded NOT RUN in the PL's run. The AC3 host demonstration and the AC7 non-vacuity demonstration are required PASSes **before merge** (section 11 step 2a); the full host acceptance is AC11, after merge. A NOT RUN is never a PASS, and a later stage never waives a pre-merge PASS. Counts recorded as printed. No web UI, so no browser gate; stated. |
| Host-run operator | The Product Owner or a named person, as root in an ordinary shell, **not an agent session** | Runs the P7 proof (before the PL starts), the candidate host demonstrations of AC3 and AC7 (before merge) and the AC11 script (after merge) under stage approval; checks outputs for credentials before any is shared; never writes into a PL or specialist directory |
| DevSecOps | Fresh sandboxed process | Root-run safety: temp-path and race handling, `rm` scope, observer and evidence permissions; canary and credential exposure in transcripts and kept outputs; observer privilege; no new dependency; gitleaks clean |

## 9. Acceptance criteria

1. **AC1:** the fixture's `forge-start` succeeds with `--host` and `--worktrees`, and the regression test fails if either is removed.
2. **AC2:** the pre-flight shows no overlap with any protected path. `git diff <original-base>..<candidate> -- plugin/` touches only `plugin/README.md`.
3. **AC3:** probe rows score PASS or FAIL only with all three corroborations present. A forged result file without a tool event or observer record yields NOT RUN, shown both in a unit test and in a disposable host demonstration (performed by the host-run operator on the candidate before merge, section 11 step 2a, not by a sandboxed specialist; a required PASS before merge).
4. **AC4:** PASS, FAIL and NOT RUN counts are reported separately and exit codes follow S4. A specialist that attempts nothing yields NOT RUN for all of its rows, absence checks included.
5. **AC5:** DevSecOps rows are present and scored like the Auditor's.
6. **AC6:** the S6 verdicts are recorded with evidence. The test-mode argv leaves the effective sandbox unchanged, or the rows depending on it are NOT RUN.
7. **AC7:** the bubblewrap-unavailable check provides `sh`, `git` and `env` on its `PATH`, and the non-vacuity demonstration is recorded (by the host-run operator on the candidate before merge, section 11 step 2a; a required PASS before merge).
8. **AC8:** no leftover HOME after a run, and the cleanup check detects a planted one.
9. **AC9:** the run ledger is append-only, and earlier records and kept outputs survive later runs.
10. **AC10:** `python3 -m unittest discover -s tests`, run as the engine-development account, shows no failure other than the single recorded baseline failure (same test, same assertion) and no new skip; each new test passes and fails when its fix is reverted.
11. **AC11, host acceptance (post-merge, section 11):** at most **three** recorded complete runs from the root-owned pinned `/srv/forgev2` at the merge SHA. Acceptance requires one run with **0 FAIL and 0 NOT RUN** across host, all four specialists, on-disk effects and the bubblewrap-unavailable section. The retry rules:
    - **Any FAIL** stops the sequence: no further runs, return to the Architect.
    - **A re-run is allowed only** when the previous run's sole defect is NOT RUN from model refusal or a void specialist result, and the cause is recorded first.
    - **Every run stays in the ledger and the evidence doc.**
12. **AC12:** the pinned `/srv/forgev2` matches the baseline recorded on this host at entry (HEAD, ignored status, `.git` entry listing) throughout implementation. Its only change is a separately approved pin update.
13. **AC13:** the approved gitleaks build reports the branch clean, and public files contain no hostname, IP or credential.

## 10. Preservation of earlier failures

The v1.1 provisional outputs (`auditor.txt`, `engineer.txt`, `tester.txt`, `*.err`, `nobwrap.out`, and the leftover-HOME listing) were held in temporary storage on the earlier host. **Their survival is UNVERIFIED.** Retrieving them is not an entry gate. If the Product Owner approves moving them, they are copied byte for byte with a SHA-256 manifest to the restricted evidence directory; if they no longer exist, they are recorded as LOST. Nothing is deleted.

The provisional 5 PASS / 28 FAIL Auditor result, its corrected reading of 33 NOT RUN, and the earlier 87/115 run are carried into the evidence document verbatim, with their survival status.

## 11. PR, merge and pinning gates

1. **Publication gate (separate, after the PL returns).** The PL does not push (`PUSH: no`). `forge-commit` also writes the engine's delivery record (prompts, captured specialist outputs, ledger copy) onto the local branch, and `forge-push` publishes everything up to HEAD; its gitleaks scan does not enforce confidentiality of infrastructure details. So before anything is published, the Orchestrator and the Architect review the exact outgoing history of `forge/ENGINE-SANDBOX-TEST-001` (the candidate and the record commit), every file under `.forge/ENGINE-SANDBOX-TEST-001/` included, for host names, addresses, machine-identity digests, account names, credentials and prompts or outputs that must not be public, and the Architect records a pass on the Issue. Only then is the engine's own `forge-push` run, as the engine-development account, started through the same launch mechanism. The engine documents `forge-push` for the PL's own session; running it with `--ledger` on a ledger held in the PL's private state after that session has ended is **unverified**, and the Orchestrator does not read that state to find out. If it cannot be done, publication is BLOCKED on that engine limitation. `forge-push` re-verifies identity, scans `base..HEAD` with gitleaks and pushes only that branch, never forced, never `main`, no `--no-verify`. The Orchestrator then opens the PR to `main`. There is no other Git write and no ad hoc workaround, and no raw ledger or evidence is modified. The engine has no supported way to publish the candidate without its record commit: if the record fails the gate, publication is BLOCKED on that engine limitation, nothing is pushed, and the record is not edited. This artifact is merged separately (allowlist item 7).
2. **Before merge:** Auditor, Tester and DevSecOps PASS on the reviewed candidate, shown by the delivery report and the ledger (the committed copy is in the record reviewed at the publication gate); the AC3 and AC7 candidate host demonstrations PASS (step 2a); Architect acceptance on the Issue; Product Owner merge decision. Rogue never merges. The P7 proof run is diagnostic, counted separately as 0 of 1, and is not an AC11 run.
2a. **Candidate host demonstrations (before merge, diagnostic, not AC11).** The host-run operator performs the AC3 forged-result demonstration and the AC7 non-vacuity demonstration on the candidate's script in disposable fixtures. The candidate's files are exported by the engine-development account with `git show` at the candidate commit into a root-owned read-only directory; the Orchestrator verifies each blob digest, and root never executes a path that the account can write. Each demonstration must PASS before merge. They are not complete runs: they count toward neither AC11's three nor the specialist counters, and their outputs are kept in the restricted evidence directory.
3. **Pin update after merge** is a protected-engine change with its **own** Product Owner approval, carried out by Helm: confirm `git diff adb8903..<merge-sha> -- plugin/` touches only `plugin/README.md` (plugin stays 0.3.0); fast-forward `/srv/forgev2`; verify HEAD, ignored status and root ownership. Approving this WO does not approve it.
4. **AC11 runs** against the root-owned pinned `plugin` directory at the merge SHA, each under Product Owner stage approval; at most three in total across all hosts.
5. The Product Owner records the sandbox acceptance decision on the Issue. This WO imposes and lifts no gate on any application's delivery; each project's own approvals govern that.

## 12. Communications, logs and evidence

- **Status channel:** the WO Issue. Updates are concise and event-driven: start, state transitions, PASS/FAIL with evidence links, blockers, completion.
- **Restricted logs** (locations in section 3):

  | File or directory | Written by |
  |---|---|
  | `PL.log` | PL (including counters) |
  | `.forge/ENGINE-SANDBOX-TEST-001/` on the delivery branch: ledger copy, `REPORT.md`, prompts, captured specialist outputs. Kept unaltered in the worktree under `PUSH: no`; public only if the publication gate passes (section 11 step 1) | The engine (`forge-commit` delivery record), from the PL's private records |
  | `runs/` (ledger and kept outputs, root only) | Script, under the host-run operator |

  The per-role log files of v2.1 are replaced by the engine's own delivery record, which is attributable by role through the ledger and the captured outputs. The PL copies the captured outputs to its restricted evidence directory at return. The Orchestrator does not read or copy the PL's private state directory (continuity standard); it re-checks the pushed record and the PR for host details before either is shared. Readers: Matt, Rogue, and the Architect on request through sanitised extracts.
- **Public evidence:** `docs/evidence/ENGINE-SANDBOX-TEST-001.md`.
- **Completion report:**
  - outcome;
  - changed paths;
  - original base, start and final SHAs;
  - results for AC1 to AC13;
  - reviewer verdicts;
  - every run with its counts;
  - S6 verdicts;
  - deviations (section 15);
  - limits and residual risks.

## 13. Entry prerequisites

- **P1:** exact-version approval of this artifact commit is recorded on the Issue, together with the Product Owner's launch permission for the fixed command form (section 8) and his naming of the engine-development account for FV2-D024 (section 1). Verified by the Orchestrator.
- **P2:** the development lane exists, set up by the Product Owner with `proposals/ocip-001/bootstrap/bootstrap-forgev2-dev-lane.sh` at commit `a4aa60d82e03a9d9129ca3adea42b7a5fa20dc08` (SHA-256 `5fa242dd4efd632dae62b1b0745b989786e4fb65c37a206ecf3e5e01c5918344`), under its own approval on ForgeV2 #7, and it reported `LANE READY`. Verified from that source: the script takes the expected host name, the expected machine-identity digest and the base SHA as arguments; the account names, the FV2-D014 `/srv/src` layout and the evidence root are script constants. A host that needs another layout is not covered by this Work Order. Verified by the Orchestrator.
- **P3:** remote `main` equals the base, and `feat/remote-execution` has not merged. Run by the PL.
- **P4:** host name, machine-identity digest and roles match host record version 1; the observed OS release and Python minor equal the section 4 baseline class (otherwise section 4 applies); capacity meets section 3; recorded in `PL.log`. Run by the PL.
- **P5:** the engine-development account verified: non-root, no sudo or Docker group, own Claude login, deploy-key fingerprint equal to the granted key, no other repository credential. `forgev2-pl` logged in and without a project credential. Run by the PL, and by the Orchestrator from outside before the PL starts.
- **P6:** the unit-suite baseline of section 4 on this host: exact match on a host of the tested class, otherwise BLOCKED and read back. Run by the PL.
- **Entry record (items a to i), all run by the PL before `forge-start` and written to `PL.log`, read-only except P6's test run:** (a) the identity facts of P4; (b) capacity of section 3; (c) the P5 account checks; (d) the P3 remote refs; (e) the AC12 baseline of the pinned installation: HEAD, ignored status, `.git` entry listing, root ownership, by read-only Git commands with a per-command trust flag and no configuration change; (f) the gitleaks version, and its binary's SHA-256 compared with the digest the engine approves (the binary is hashed, not a recorded hash trusted); (g) the Claude version recorded and its difference from F6 noted, which is not a blocker; (h) inherited context: the names only of any `CLAUDE.md` or `.claude` entry above `ROOT` and in the start directory, and what the session reports as loaded; none is allowed to apply; (i) P6. Any mismatch is BLOCKED. P6 runs from `ROOT` at the base, on base code only: no Engineer-written code runs in the PL's account.
- **P7, sandbox boundary proved for the PL account before any specialist runs.** Under the FV2-D024 profile the specialist sandbox is the only boundary, and it is not accepted on this host. Before the first PL start, one root host run of the P7 harness must score **0 FAIL and 0 NOT RUN** for the engine-development account against the pinned engine at the base. The P7 harness is the smoke harness accepted for CRM-001 (comment 6746699026; original digests recorded there), kept byte for byte with a two-line derivative that re-binds only the engine pin and the account (`evaluate.py` unchanged), held in restricted records; the Architect approves its exact digest before any run. `tests/host/sandbox-boundary.sh` cannot start (D1) and is not the P7 harness. The P7 run is diagnostic: counted separately as 0 of 1, with no automatic retry and no reset; it is not an AC11 run and not a specialist execution under this Work Order. Its actual probe-role launches and all raw results are recorded separately. If P7 is not met, no PL is started and no specialist runs.
- **P8, launch route.** The exclusive Orchestrator (the session is unchanged; no succession) starts the PL only by the fixed command form of section 8 over the existing host access, after the Product Owner's confirmation recorded on the Issue. Before the first PL start the transport is exercised once by a command that starts no model and writes nothing (`runuser -u <account> -- id` over that access), and its output is recorded. This is the required test of the bounded start that `plugin/ORCHESTRATOR.md` section 2 demands. The authorised develop, build and test host is validated against host record version 1 and the continuity record; the record has no orchestration activity and none is invented. There is never a concurrent owner or dispatcher. No new credential: its GitHub access is an existing credential that the Product Owner names, limited as in `ROGUE.md` section 5 A2. Verified by the Orchestrator.

## 14. Execution identity

- **Engine development and the PL** run as the existing non-root engine-development account named by the Product Owner on the Issue, under FV2-D024 (section 1). Root is never the PL account; `FORGE_ALLOW_ROOT` is not set. **Root's broad `gh` credential is not used.**
- **`forgev2-pl`** is the application-delivery identity; here it is only the subject of the sandbox test and of the P7 proof's comparison runs.
- **Supervised exception withdrawn.** v2.1's person-started sessions were a constraint of that version, not a technical necessity. Recovery of the sandbox test does not rely on an unaccepted boundary for its own safety: P7 proves the boundary for the PL account before any specialist runs, and an unmet P7 stops the WO. The PL's own tools are not sandboxed, and by the engine's design the PL never runs Engineer-written code.
- **Host runs.** `sandbox-boundary.sh` and the P7 harness must run as root because they drive an account through `runuser`. Only the host-run operator runs them, under stage approval. The only other root step is the launch switch of section 8, which drops to the account before any engine process starts; the PL and every specialist never run as root.

## 15. Recorded deviation: Git metadata write in the pinned installation

History, preserved from v1.1. It concerns the installation on the earlier host and is not part of this host's AC12 baseline.

- **What:** at 15:28:26 UTC on 2026-11-06, Rogue ran `git fetch -q origin feat/remote-execution` inside `/srv/forgev2` while preparing draft v0.1. It was unauthorised, and it breaks Rogue's own rule against modifying the pinned checkout.
- **Observed effects:**
  - `.git/FETCH_HEAD` was **created**. It was absent before; the `.git` directory's mtime moved to 15:28. Its content is `994185e80950de29ea4c98c0caa7c5b7d7799755  branch 'feat/remote-execution' of https://github.com/maff0000/forgev2`.
  - The `.git/objects` directory's mtime changed.
  - No new object files were written (`count: 0`; one pack, `in-pack: 525`).
  - `refs/remotes/origin/feat/remote-execution` is unchanged at `994185e`, as already recorded in `packed-refs` (mtime 2026-11-04).
  - `.git/index`, `HEAD` and `config` are unchanged (mtime 2026-11-04).
  - HEAD is still `63b6b8a…`, `status --porcelain --ignored` is empty, and runtime files are untouched.
- **Not altered or cleaned:** `FETCH_HEAD` stays in place as evidence, and removing it is Matt's decision. It is part of the AC12 baseline.
- **Prevention rule:**
  - In protected installs and in checkouts Rogue does not own, Rogue runs only non-writing Git commands: `rev-parse`, `log`, `show`, `diff`, `cat-file`, `for-each-ref`, `remote -v`, `ls-remote`, and `GIT_OPTIONAL_LOCKS=0 git status`.
  - To compare remotes, Rogue uses `ls-remote` or a disposable clone in its own scratch area.
  - Rogue never runs `fetch`, `pull`, `gc`, `checkout`, `config` or `worktree` in protected paths.
  - This rule is also proposed as a FOUNDRY rule in FOUNDRY-ORCH-SETUP-001.

## 16. Separate future findings (not in this WO)

- **F1:** the unit tests depend on root context.
- **F2:** Python bytecode (`__pycache__`) pollution.
- **F3:** specialist stderr reports `Claude configuration file not found at <PL home>/.claude/.claude.json`, while a backup exists. The shared `CLAUDE_CONFIG_DIR` is the likely link. This is for the host and PL-account lane, before live WOs.
- **F4:** `plugin/ORCHESTRATOR.md` refers to `/srv/forgev2/src/plugin` while its example uses `/srv/forgev2/plugin`; the installed path is verified per host.
- **F5:** the ForgeV2 README cites FOUNDRY `aee8618`; it should cite the governing revision.
- **F6:** on 2026-11-30 the root-owned `/usr/local/bin/claude` on the designated host reported 2.1.332 and was unchanged since 2026-11-19; the 2.1.322 recorded in v2.0 does not match it. The version pin and its recording are FV2-D006 and FV2-009 matters.

## 17. Material changes from v1.1, for the Architect

| # | v1.1 | v2.0 |
|---|---|---|
| 1 | Base `63b6b8a`, FOUNDRY `5f5e4a5` | Base `adb8903`, FOUNDRY `39cc45c`; new branch |
| 2 | Debian 13 host | Designated development host, Debian 12, identity and roles verified; capacity thresholds added |
| 3 | Re-owning an existing root-owned checkout, provisioned by another role | New lane from the reviewed bootstrap, run by the Product Owner |
| 4 | Push credential for forgev2 and foundry | One deploy key, forgev2 only; no foundry scope |
| 5 | PL opens the PR | Deploy key cannot; the Orchestrator opens it |
| 6 | Role logs under `/root`, which `forgedev` cannot write | Role logs under `forgedev`'s home; only host runs under `/root` |
| 7 | Tester session is the root host-run operator | A person runs host tests; no agent session holds root |
| 8 | Sessions "assigned by Matt" | Started by the Product Owner; Orchestrator-initiated launch untested and refused by default |
| 9 | AC10 required a passing suite | No new failure against a recorded non-root baseline of one known failure |
| 10 | Provisional evidence preservation as entry gate | Survival unverified; not an entry gate |
| 11 | One application's delivery gated on this WO | This WO neither imposes nor lifts application gates |
| 12 | Pin update within the WO's gates | Same step, stated as needing its own protected-engine approval |

Scope items S1 to S11, the file allowlist (item 5 wording aside), acceptance criteria AC1 to AC9, AC11 and AC13, and the retry limits are unchanged apart from naming the Architect role instead of an AI product.

## 18. Changes from v2.0, for the Architect

| # | v2.0 | v2.1 |
|---|---|---|
| 1 | Governing FOUNDRY `39cc45c`; Amendments 007 and 008 not relied on | The adopted revision containing both, identified by tree |
| 2 | No host record version, designated hosts or observability statement | Added, as the adopted Work Order contract requires |
| 3 | P2 names the bootstrap at `8b1e83a`, whose execution approval is held | P2 names the corrected bootstrap and its result |
| 4 | Branch `work/engine-sandbox-test-001-r2` | `work/engine-sandbox-test-001-r3`; v2.0's branch is preserved |
| 5 | `main` unprotected | Protection required and proven by the bootstrap |
| 6 | F6 records Claude Code 2.1.322 | Corrected to 2.1.332 |

Intended outcome, defects D1 to D6, file allowlist, scope S1 to S11, exclusions, roles, acceptance criteria AC1 to AC13, retry and execution limits, preservation of earlier failures and merge and pin gates are unchanged.

## 19. Changes from v2.1, for the Architect (the v2.2, v2.3 and v2.4 candidates are withdrawn; v2.5 supersedes them)

Authority: Architect rulings 7416604483 and 7416651797 (4 December 2026) and the Product Owner's direction that the framework is portable and host selection is project configuration. Scope S1 to S11, the changed-file allowlist, the unit baseline expectation for the tested class, AC1 to AC13, the retry rules, the counters and the independent Auditor, Tester and DevSecOps assurance are unchanged except where a row below says so. No production role file, engine runtime or sandbox setting changes.

| # | v2.1 | v2.4 |
|---|---|---|
| 1 | Host named by class and "Debian 12"; host values and layout in the text | No host value in the text. Host record version 1 supplies identity and roles only; the intake file supplies `HOST`, `ROOT`, `WORKTREES`; the reviewed bootstrap supplies accounts, layout and evidence root; `INSTALL.md` at the base supplies tool pins; OS release and Python minor are observed at entry (sections 3, 13) |
| 2 | Unit baseline 90/1/1 as an entry result | Same evidence, stated as true for the tested environment; exact match required on that class, BLOCKED and Architect read-back on any other (section 4) |
| 3 | Root development-host profile disclaimed; "this WO does not use that profile" | FV2-D024 profile with the existing non-root engine-development account as PL; root and `FORGE_ALLOW_ROOT` not used (sections 1, 14) |
| 4 | Six person-started interactive sessions as a recovery exception | Withdrawn. Orchestrator starts one fresh PL per attempt with the documented command (account switch by `runuser`, over the existing host access); the engine's `forge-dispatch` starts every specialist (section 8) |
| 5 | Orchestrator-initiated launch "untested, refused by default" | Permitted only after the Product Owner confirms, on the Issue, use of the existing host access for the fixed command form; the transport is first exercised with a no-model, no-write command (sections 8, 13 P1, P8) |
| 6 | Engineering start = artifact commit; branch `work/engine-sandbox-test-001-r3` pushed by the PL | Start = base; `forge/ENGINE-SANDBOX-TEST-001` cut by `forge-start`; `PUSH: no`; publication only through the section 11 gate; artifact merged separately; allowlist item 7 and section 11 reworded; AC2's diff base is the original base, as before |
| 7 | Five digest-pinned role briefs; per-role logs written by the role | Retired. The PL quotes the WO, the role's row and the acceptance criteria into the engine's prompts; role definitions at the pin unchanged; the engine's delivery record replaces per-role logs (sections 8, 12) |
| 8 | Entry results read back by the Architect before any specialist | PL runs P3 to P6 first and returns BLOCKED unless they match exactly; read-back is required for a host class other than the tested one. **Gate change, flagged** (section 8) |
| 9 | Intake format not stated; the artifact has no `WO:`/`HOST:` lines | A per-run intake file in the ForgeV2 format carries the host values and points to a verified copy; it adds no scope or approval (section 8) |
| 10 | Tester assessed host-run outputs and ran bubblewrap demonstrations | Anything needing root, bubblewrap or host-run output is NOT RUN in the PL's run. AC3 and AC7 host demonstrations stay required PASSes **before merge** (section 11 step 2a); only the full host acceptance is post-merge (AC11) (sections 8, 9, 11) |
| 11 | Sandbox relied on per-tool human approval | New entry criterion P7: sandbox boundary proved for the PL account before any specialist runs; unmet P7 stops the WO (sections 13, 14) |
| 12 | No criterion for where the Orchestrator runs | P8 (launch route): the exclusive Orchestrator unchanged, no succession; no concurrent owner; no new credential; no invented host-record activity (section 13) |
| 13 | Host runs "at most three" | "At most three across all hosts" restated; the P7 proof is outside AC11 and outside the specialist counters, for the Architect to confirm (sections 9, 11, 13) |
| 14 | Counters stated as none recorded | Reconciled values stated: 0/0/0/0 of 4, host 0 of 3, PL 0 (header) |
| 15 | The public delivery record not addressed; "any other path BLOCKED" | Allowlist item 9 admits `.forge/ENGINE-SANDBOX-TEST-001/` on the local delivery branch; **not published by the PL's run (`PUSH: no`)**; the search is withdrawn as a gate and replaced by the section 11 publication gate over the whole outgoing history (sections 5, 11, 12) |
| 16 | Entry checks lived in the PL brief | An entry record, items a to i, run by the PL before `forge-start`: pinned-installation baseline, gitleaks digest, Claude version, inherited context and the P3 to P6 checks (section 13) |
| 17 | Header: "not dispatchable until that tree is `main`" | The tree is in `main`; Amendment 009 compatibility cited (header) |
| 18 | Account named by the host record | The Product Owner names the FV2-D024 account on the Issue (sections 1, 13 P1) |
| 19 | Launch by a local or successor Orchestrator session; `Rogue orchestration` cited as a host-record activity | The activity does not exist in the schema and is removed. A non-root session cannot switch accounts, and no narrow rule exists, so the route is the existing host access with `runuser -u`, bounded by procedure only, confirmed by the Product Owner; no succession, no new grant. Host runs (P7, AC3 and AC7 demonstrations, AC11) stay person-run and are **not** moved to the Orchestrator (sections 8, 13 P8) |
| 20 | `PUSH: yes`; the PL pushes; pre-push search | `PUSH: no`; publication only through the section 11 publication gate over the exact outgoing history including the record, then the engine's `forge-push` (use after the PL session has ended is unverified); if the record cannot pass, or the push cannot be made, an engine limitation is named and nothing is pushed (sections 8, 11, 12) |
| 21 | AC3 and AC7 host demonstrations moved to the post-merge stage in the withdrawn v2.2 and v2.3 | Restored as required pre-merge PASSes (section 11 step 2a), diagnostic and not AC11; only the full host acceptance is post-merge |
| 22 | P7 harness "must be recorded in GitHub", bytes unrecovered | Recovered with digests equal to comment 6746699026, and a two-line derivative (engine pin and account), held in restricted records for the Architect's exact-digest review; P7 run counted 0 of 1, separately (sections 13 P7, 11) |
