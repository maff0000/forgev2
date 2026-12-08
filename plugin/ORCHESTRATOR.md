# ForgeV2 Orchestrator handoff contract

How an existing Orchestrator (any Claude session or script that assigns work)
hands one Work Order to ForgeV2 and acts on the result. ForgeV2 adds no
Orchestrator of its own, and no service, queue or daemon.

**Status:** the plugin entry point and this contract are tested with headless
runs (`docs/evidence/FORGEV2-PLUGIN-BUILD-001.md`). A handoff from a live
Orchestrator has **not** been run yet.

## Identity and subscription

- **Root is the default** (FV2-D026): the Orchestrator, the PL and every specialist run locally as the existing root account under its one Claude subscription login. Specialists are separate sandboxed `claude` processes. No API keys, extra subscriptions, separate accounts or account switching.
- The PL tools require `FORGE_ALLOW_ROOT=1` when run as root and record `root_override` in the ledger. Never use it to get past a failing gate. Never pass credentials in the Work Order or prompt.
- A shared operating-system identity is not technical separation between agents, and root-written records are not tamper-proof. The specialist sandbox is the only technical restriction.
- The machine needs the set-up in `INSTALL.md`. The plugin is loaded per run with `--plugin-dir` from the engine checkout, never installed in user scope.
- Keep projects outside root's home and ForgeV2 state (specialists cannot read those). A project has an explicitly declared `HOST`, `ROOT` and `WORKTREES`; no directory is guessed.
- The engine checkout and any FOUNDRY reference are not application workspaces and are not changed during application Work Orders.
- Do not run root delivery on a machine that also runs live services or holds customer data without explicit approval.
- The delivery record holds the machine name, paths, prompts and specialist output. For a public repository set `PUSH: no` and do not publish it; a supported publication path does not exist yet.

## 1. Pass a Work Order

Write one Work Order file in the format in `README.md` ("Work Order format").
The required fields are `WO`, `REPO` (exact `owner/name`), `HOST` (verified
development host hostname), `ROOT` (canonical checkout) and `WORKTREES`
(canonical sibling worktree parent), plus the change and acceptance criteria. Give `KNOWN_COMMIT` when
you know it. Use one file per WO, and keep it outside the target repository.

## 2. Start the PL

Start one fresh PL process per Work Order from the Orchestrator's root session, and never resume or reuse a session:

```sh
cd "$(mktemp -d)" && env -i HOME=/root USER=root LOGNAME=root SHELL=/bin/bash PATH=/usr/local/bin:/usr/bin:/bin LC_ALL=C \
  FORGE_ALLOW_ROOT=1 DISABLE_AUTOUPDATER=1 PYTHONDONTWRITEBYTECODE=1 CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 \
  BASH_DEFAULT_TIMEOUT_MS=2400000 BASH_MAX_TIMEOUT_MS=2400000 \
  /usr/local/bin/claude -p \
  --plugin-dir <engine checkout>/plugin \
  --add-dir "$ROOT" --add-dir "$WORKTREES" \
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
4. If the WO reached the worktree stage, the ledger copy committed with the
   delivery record, `<worktrees>/<WO>/.forge/<WO>/ledger.json`, has `"outcome"`
   equal to that status. (The authoritative ledger is in ForgeV2's private
   state directory.) A `BLOCKED` result at the identity gate or at intake has no
   ledger.

If any check fails, treat the run as **BLOCKED (malformed PL result)**. Keep
stdout and stderr, and do not retry automatically. `session_id` and
`total_cost_usd` are worth logging. `total_cost_usd` is Claude Code's modelled
API-equivalent figure, not necessarily a separate charge on a subscription.

## 4. Act on the status

| Status | Meaning | Orchestrator action |
| --- | --- | --- |
| `DELIVERED` | All three reviewers passed the final candidate on `forge/<WO>` | Report the branch and PR to the Product Owner for merge. Never merge it yourself |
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
> `DELIVERED` - report the branch/PR to the Product Owner for merge.
> `ESCALATED` - read the open findings; either issue a new, narrower WO or ask the Product Owner.
> `BLOCKED` - fix the named precondition if it is within your authority, otherwise ask the Product Owner.
> Do not edit ForgeV2's ledger or branches yourself.
