# ForgeV2 Orchestrator handoff contract

How an existing Orchestrator (any Claude session or script that assigns work)
hands one Work Order to ForgeV2 and acts on the result. ForgeV2 adds no
Orchestrator of its own, and no service, queue or daemon.

**Status:** the plugin entry point and this contract were tested with headless
runs at an earlier engine version (`docs/evidence/FORGEV2-PLUGIN-BUILD-001.md`).
The root launch in section 2 was run once, by an operator script, for a synthetic
Work Order on one development machine (`docs/evidence/ROOT-PROFILE-VERIFICATION-001.md`);
the root profile is verified per machine (see `INSTALL.md`). A handoff from an
Orchestrator session working from the role-file snippet has **not** been run yet.

## Identity and subscription

- **Root is the default** (FV2-D026): the Orchestrator, the PL and every specialist run locally as the existing root account under its one Claude subscription login. Specialists are separate sandboxed `claude` processes. No API keys, extra subscriptions, separate accounts or account switching.
- The PL tools require `FORGE_ALLOW_ROOT=1` when run as root and record `root_override` in the ledger. Never use it to get past a failing gate. Never pass credentials in the Work Order, the prompt or the environment.
- A shared operating-system identity is not technical separation between agents, and root-written records are not tamper-proof. The specialist sandbox is the only technical restriction.
- The machine needs the set-up in `INSTALL.md`. The plugin is loaded per run with `--plugin-dir` from the engine checkout, never installed in user scope.
- Keep projects outside root's home and ForgeV2 state (specialists cannot read those). A project has an explicitly declared `HOST`, `ROOT` and `WORKTREES`; no directory is guessed.
- The engine checkout and any FOUNDRY reference are not application workspaces and are not changed during application Work Orders.
- Do not run root delivery on a machine that also runs live services or holds customer data without explicit approval.
- The delivery record holds the machine name, paths, prompts and specialist output. It stays sealed in the private state directory and is never committed or pushed. Source is published only by `forge-publish` under a separate Product Owner gate; see "Records, publication and protected checkouts (v0.4.0)" below. `PUSH: no` stays the default until that gate.

## 1. Pass a Work Order

Write one Work Order file in the format in `README.md` ("Work Order format").
The required fields are `WO`, `REPO` (exact `owner/name`), `HOST` (verified
development host hostname), `ROOT` (canonical checkout) and `WORKTREES`
(canonical sibling worktree parent), plus the change and acceptance criteria. Give `KNOWN_COMMIT` when
you know it. Use one file per WO, and keep it outside the target repository.

## 2. Start the PL

Start one fresh PL process per Work Order from the Orchestrator's root session, and never resume or reuse a session:

```sh
# ENGINE, ROOT and WORKTREES are absolute paths: ENGINE is the engine checkout; ROOT and WORKTREES as in the Work Order
d=$(mktemp -d) && cd "$d" && env -i HOME=/root USER=root LOGNAME=root SHELL=/bin/bash PATH=/usr/local/bin:/usr/bin:/bin LC_ALL=C \
  FORGE_ALLOW_ROOT=1 DISABLE_AUTOUPDATER=1 GIT_OPTIONAL_LOCKS=0 PYTHONDONTWRITEBYTECODE=1 CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 \
  BASH_DEFAULT_TIMEOUT_MS=2400000 BASH_MAX_TIMEOUT_MS=2400000 \
  /usr/local/bin/claude -p \
  --plugin-dir "${ENGINE:?}/plugin" \
  --add-dir "${ROOT:?}" --add-dir "${WORKTREES:?}" \
  --allowedTools "Bash Read Write Edit Glob Grep" \
  --output-format json \
  "/forgev2:deliver /path/to/WO-123.md" < /dev/null
```

ForgeV2's tools run locally: `HOST` must be this machine, otherwise the Work Order is BLOCKED.

Start it in an empty directory, never inside `ROOT` or a worktree: Claude
loads project settings and CLAUDE.md from its starting directory, and worktree
contents are written by agents. The Bash timeouts let one
`forge-dispatch` call wait for a specialist (up to 30 minutes each). The PL does not ask questions
mid-run. It returns only when it has reached a final status.

## 3. Validate the response

With `--output-format json`, stdout is **one JSON object**, not a status line.
Parse it and validate it before acting:

1. The process exited 0 and stdout parses as JSON.
2. `type == "result"`, `subtype == "success"` and `is_error == false`.
3. The first line of the `result` string matches exactly
   `# <WO> - (DELIVERED|ESCALATED|BLOCKED)`, and `<WO>` is the Work Order you sent.
4. If the WO reached the worktree stage, the sealed ledger in the PL's private
   state directory (`forge-ledger verify-records`) has `"outcome"` equal to that
   status. The ledger is never committed to the branch. A `BLOCKED` result at the
   identity gate or at intake has no ledger.

If any check fails, treat the run as **BLOCKED (malformed PL result)**. Keep
stdout and stderr, and do not retry automatically. `session_id` and
`total_cost_usd` are worth logging. `total_cost_usd` is Claude Code's modelled
API-equivalent figure, not necessarily a separate charge on a subscription.

When a PL run has returned, and before any handover, record in the project's
GitHub continuity record the outcome, the candidate SHA, the seal digest and the
execution counters the PL result reports (FV2-D025). The sealed record itself is
not published.

## 4. Act on the status

| Status | Meaning | Orchestrator action |
| --- | --- | --- |
| `DELIVERED` | All three reviewers passed the final candidate on `forge/<WO>` | Report the candidate (branch `forge/<WO>`, its SHA and the seal digest) to the Product Owner. Nothing is pushed until the publication gate below. Never merge it yourself |
| `ESCALATED` | The loop stopped: no progress, INCONCLUSIVE twice, or 4 executions | Read the open findings, then either issue a new, narrower WO or ask the Product Owner |
| `BLOCKED` | A precondition failed: identity, WO fields, scope, or a permission | Fix the named precondition if it is within your authority, otherwise ask the Product Owner |

Do not edit ForgeV2's ledger, worktrees or `forge/*` branches yourself.

## Role-file snippet

Paste this into the Orchestrator's role or skill file:

> **Software changes go to ForgeV2.** Write a Work Order file in the format in
> ForgeV2's `plugin/README.md`, then start a fresh PL with the command in
> `plugin/ORCHESTRATOR.md` (one process per WO; never reuse a session). Parse
> stdout as JSON and validate it as in `ORCHESTRATOR.md` section 3; anything
> that fails validation is BLOCKED. Then act on the status:
> `DELIVERED` - report the candidate SHA and seal digest to the Product Owner; publish only with `forge-publish` under the Product Owner's gate.
> `ESCALATED` - read the open findings; either issue a new, narrower WO or ask the Product Owner.
> `BLOCKED` - fix the named precondition if it is within your authority, otherwise ask the Product Owner.
> Do not edit ForgeV2's ledger or branches yourself.

## Records, publication and protected checkouts (v0.4.0)

- **Launch environment.** Start the PL with `GIT_OPTIONAL_LOCKS=0` in its environment.
- **Records are restricted.** The PL closes the ledger, writes the report and runs
  `forge-ledger seal`. The record stays in the private state directory and is never
  committed or pushed. `forge-ledger verify-records` is read-only. The seal is
  tamper-evident, not tamper-proof: root can still write the files.
- **Publication is a separate Product Owner gate.** Only the Orchestrator runs
  `forge-publish`, never the PL (the guard denies it). It publishes source only: new
  commits with exactly the approved trees on the exact current tip of the remote
  default branch, bound to the sealed record's digest, the reviewed candidate and the
  named review authority, all transcribed in a restricted approval file
  (`--approval`) that every requested and planned value must equal. The default is a dry run that writes no ref and pushes
  nothing. `--push` needs the exact planned SHAs approved separately (`--approved-sha` and
  the approval file's `commits`), repeats every check, runs only the trusted hooks of
  the PL-owned Git directory (no hook bypass), never forces and never targets a
  protected branch. For a record closed by the v0.3.0 engine (no seal),
  `forge-ledger bootstrap-receipt --out FILE` writes a detached restricted receipt
  without rewriting the historical record, and `forge-publish --bootstrap-receipt
  FILE` is a dry run only: the recorded outcome is reported as it is, never as a
  v0.4 DELIVERED record, and `--push` is refused. Its scans do not prove
  the absence of unknown secrets. `PUSH: no` stays the default until that gate.
- **Operational limits of publication and integrity checks.** These are conditions of
  use, not guarantees:
  - The PL-never-publishes control (the guard's denial and `forge-publish`'s session
    check) is procedural, not a security boundary: a PL that deliberately evades it is
    not stopped. Publication is for a single trusted operator.
  - The approval file is operator-transcribed, not authenticated. It proves the plan
    equals what the operator transcribed, not that the approval is genuine.
  - Integrity snapshots run Git in the inspected checkout, which honours that
    checkout's configuration. Use them only on trusted canonical checkouts whose
    effective configuration has been verified independently to have no executable
    `core.fsmonitor` setting, never on arbitrary or untrusted repositories.
  - The run-time identifier scan skips identifiers shorter than 4 characters. Before
    publication, scan manually for the actual known short identifiers.
  - The new-branch check (`ls-remote`, then a non-force push) is not atomic. Require an
    exclusive authorised Git writer for the new branch and a fresh remote check
    immediately before `--push`.
- **Protected checkouts.** Inspect the engine and canonical checkouts only with
  `git --no-optional-locks`. Use `forge-ledger integrity --path P --save FILE`
  (outside P) before launch and `--compare FILE` afterwards. forge-start snapshots
  the engine checkout and closing records `engine_integrity: MATCH|DIFF`; a DIFF is
  never rebaselined and never DELIVERED. This is instruction and detection, not
  enforcement against a root process.
- **Shared Claude configuration.** Specialists still use the shared account
  configuration. forge-dispatch only measures it (`shared_config_delta`, metadata
  only). Isolation is not provided and remains an open release blocker.
