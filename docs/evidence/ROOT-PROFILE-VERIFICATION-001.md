# Root profile: first verification on a development machine (2026-12-26)

This file is sanitised: it names no host, address, private path, credential or prompt, and holds no raw
output. The restricted records stay on the machine.

`INSTALL.md` says the root profile is verified on a machine only after the sandbox boundary test and one
synthetic delivery pass there. This is the record of both on one development machine, which the Product
Owner approved for it although it also runs other services (issue #5, the direction record of 2026-12-26).
It is written by the operator who made the runs, from the restricted records; nobody else has checked
those records.

## What was installed

| Item | Value |
| --- | --- |
| Engine checkout | detached at `4d8cfbf26b4af7d4b2153e4df86ecca77ea8f75c`, plugin 0.4.0, root-owned, clean |
| Claude Code | 2.1.322, the root-owned copy at `/usr/local/bin/claude` |
| gitleaks | 8.30.1, the approved build (binary SHA-256 as in `INSTALL.md`) |
| Sandbox dependencies | bubblewrap and socat present, neither setuid |
| Account | the existing root account and its existing Claude login; nothing created |

`claude plugin validate` passed on the installed plugin. A stale `plugin/lib/__pycache__` left by the 0.3.0
engine (ignored by Git, dated 2026-11-19) was removed from the checkout; no v0.4.0 tool wrote bytecode.

## Unit suite

- On the machine, as root, on an exported copy of `4ee88f10`: 240 tests, OK, none skipped.
- In a disposable Debian 12 container without network, on an exported copy of `4d8cfbf2`: 242 tests, OK,
  none skipped. The suite was not repeated on the machine at `4d8cfbf2`; the two revisions differ in the
  test harness library, its tests, documents and one line of the Project Lead's instructions
  (`plugin/skills/deliver/SKILL.md`); no engine tool, hook or role file differs.

## Sandbox boundary test

`docs/evidence/ENGINE-SANDBOX-TEST-001.md`, "Host runs": run 1 ended with a scoring error (exit 2); run 2,
at `4d8cfbf2`, exit 0 with 174 PASS, 0 FAIL, 0 NOT RUN and 17 NOT APPLICABLE.

## Synthetic delivery (WO-SYN-001)

One Work Order on a disposable local repository made for it (a two-function Python module with unit
tests; no customer data; a remote that does not exist and was never contacted), `PUSH: no`. Launched once
with the launch block of `plugin/ORCHESTRATOR.md` section 2 as written at `4d8cfbf2`, by an operator script.

| Check | Result |
| --- | --- |
| Process exit, JSON result | exit 0; `type` result, `subtype` success, `is_error` false |
| First line of the result | `# WO-SYN-001 - DELIVERED` |
| Sealed ledger (`forge-ledger verify-records`) | verified; outcome DELIVERED; 10 files; candidate and digest as reported |
| Root override | recorded in the ledger (`root_override`, uid 0) |
| Executions | engineer 1, auditor 1, tester 1, devsecops 1 (limit 4 each); one round |
| Reviews of the final candidate | Auditor PASS, Tester PASS, DevSecOps PASS; no findings |
| Candidate | one commit on the local `forge/WO-SYN-001`; three files changed, as the Work Order allowed |
| Engine integrity | MATCH at close, and MATCH in a separate comparison of the engine checkout before and after |
| Worktree | no delivery-record file in it; nothing pushed; no remote ref created |
| Time | under two minutes from launch to result |

The first three rows cover the four checks of `plugin/ORCHESTRATOR.md` section 3 (the first row covers
two of them); the rest are additional.

The Tester's report says the suite passed and failed against six mutants of the change; that is the
Tester's statement in the sealed record, not repeated here.

## Observed on the way

- **Name resolution.** `forge-start` asks the system for the machine's fully qualified name. On this
  machine its own name was not in the hosts file, so every call waited about ten seconds on DNS. Adding
  the name there (with the Product Owner's approval, given to the operator directly) removed the wait. It never affected a result.
- **User-level hooks load into the Project Lead session**, as `INSTALL.md` warns. This machine has a
  session-start hook belonging to other work; in the run it printed one error line and the delivery was
  not affected. A hook that printed instructions would reach the Project Lead as text.
- The figure Claude Code reports for the Project Lead session alone was about 0.92 US dollars (API-equivalent, not
  necessarily a charge on a subscription); the four specialist sessions are not in that figure.

## What this does not show

- Publication. `forge-publish` was not run on this record; it has still been exercised by fixture tests
  only.
- A correction round, an ESCALATED or BLOCKED outcome, or a browser-material Work Order: the one delivery
  passed in its first round.
- A handoff from an Orchestrator session working from the role-file snippet; the launch was a script.
- Isolation of the shared Claude configuration: measured, not isolated.
- Anything about another machine or another Claude Code version. The first boundary test and synthetic
  delivery on each is the proof there.
