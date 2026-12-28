# ForgeV2 plugin

A Claude Code plugin that turns one approved task into an independently reviewed
Git branch. The session that runs `/forgev2:deliver` is the **Project Lead (PL)**.
It runs as root by default, under root's one Claude login,
and owns all Git operations. Each of the four specialists runs as a fresh, separate
`claude -p` process under that same account, inside Claude Code's sandbox.

| Component | Purpose |
| --- | --- |
| `skills/deliver` | PL procedure: intake, identity gate, delivery loop, report |
| `roles/engineer.md` | Implements and tests the change in the WO worktree; no Git writes |
| `roles/auditor.md`, `tester.md`, `devsecops.md` | Fresh, independent reviews of a committed candidate |
| `bin/forge-start` | Repository identity gate, `forge/<WO>` worktree, scratch area (one directory per role), ledger |
| `bin/forge-dispatch` | Counts a dispatch, runs the specialist in a sandboxed Claude process, keeps its output |
| `bin/forge-ledger` | Records results, computes the next step, closes the WO |
| `bin/forge-commit` | gitleaks-gated PL commit that sets the review candidate; never commits a delivery record |
| `bin/forge-push` | Retired: always exits 1 and points to `forge-publish` |
| `bin/forge-publish` | Orchestrator only, dry run by default: source-only publication plan under the publication gate |
| `hooks/guard.py` | Keeps the PL session on the procedure (no subagents, Git only via forge tools) |

## Install

The development machine needs one-time setup (bubblewrap and socat, system `claude`,
and root's existing Claude login); see `INSTALL.md`. Launch each PL with
`--plugin-dir` pointing to the ForgeV2 engine checkout;
do not install a user-scope copy. A root PL can write the checkout, so verify that it is unchanged. The engine checkout is read-only by convention during application deliveries.

## The loop

```
Engineer -> PL reads the diff + forge-commit -> Auditor | Tester | DevSecOps (parallel, fresh)
   all PASS ............................. DELIVER
   blocking findings .................... consolidated correction -> Engineer -> all three re-review
   same finding survives a correction ... ESCALATE (no progress)
   INCONCLUSIVE twice ................... ESCALATE
   any role at 4 executions ............. ESCALATE (5th dispatch is refused)
```

Counts and results live in a ledger in the PL's private state directory
(`~/.local/state/forgev2`, mode 0700), never in the worktree. Re-running
`forge-start` resumes; counts never reset. Every result must match its own
dispatch on the exact commit reviewed, a `pass` or `completed` must be what the
specialist itself reported, and the ledger refuses any dispatch or commit the
current decision does not allow. The delivery record (the ledger, the report,
every prompt and every specialist's final message as captured by
`forge-dispatch`) stays in the private state directory, is sealed there by
`forge-ledger seal`, and is never written to the worktree or a branch.

## Work Order format

```
WO: WO-123
REPO: owner/name            # exact GitHub identity; look-alikes are rejected
HOST: dev-hostname          # the local development machine
ROOT: /abs/path/to/checkout # canonical checkout; the PL never edits it directly
WORKTREES: /abs/path/to/worktrees # explicit sibling of ROOT; no default
BASE: main                  # optional
KNOWN_COMMIT: <sha>         # optional, recommended: proves the right history
PUSH: no                    # optional
BROWSER: yes                # optional: browser behaviour is material

## Change
...
## Acceptance criteria
...
```

## Running it (Orchestrator handoff)

How an Orchestrator starts the PL, passes a Work Order, validates the JSON
result and handles `DELIVERED` / `ESCALATED` / `BLOCKED` is described in
[`ORCHESTRATOR.md`](ORCHESTRATOR.md).

**Host/path gate:** `forge-start` checks the current machine against `HOST`
before changing Git; ROOT and WORKTREES must be explicit canonical absolute
siblings in the project's declared directory. No delivery worktree can overlap
`/srv/forgev2`, `/srv/foundry`, or the running plugin source. These tools are
local-filesystem tools: delivery is local, and naming a remote address does not make it work.

## Security model

**One account, one login, specialists sandboxed.** The PL and every specialist run
as the same account (root by default), using its single Claude login; no login is copied and no
credential is passed to a specialist. Each specialist is a fresh `claude -p`
process with a fresh, empty HOME, started by `forge-dispatch` with fixed settings:

- Safe mode: no settings files, hooks, MCP servers, skills or CLAUDE.md are loaded.
- Commands run in Claude Code's sandbox (bubblewrap, seccomp and a network proxy).
  If the sandbox cannot start, the run stops; nothing runs unsandboxed.
- File tools (Read/Grep/Glob/Edit/Write) are limited by permission rules on the
  same paths, enforced by Claude Code. The specialist starts in its own
  directory inside the scratch area, not in the repository.

| Specialist access (commands and file tools) | Engineer | Auditor, Tester, DevSecOps |
| --- | --- | --- |
| Worktree | read, write (not `.git` or `.forge`) | read only |
| Scratch area (every role's directory in it) | read, write | read, write |
| Worktree and common Git directories (refs, objects, hooks, config) | read only | read only |
| PL home: Claude login, Git credentials, ledger, records, Claude config | no access | no access |
| Other processes (including the PL's environment and memory) | not visible (own `/proc`) | not visible |
| Network from commands; Unix sockets; new user namespaces | blocked | blocked |
| `/tmp`, `/var/tmp`, canonical checkout, rest of the system | read only | read only |

`tests/host/sandbox-boundary.sh` checks each row with real specialist runs, for the
Engineer, Auditor, Tester and DevSecOps: commands through a probe script that records only
reachable/blocked, file tools through attempted reads and writes whose effects
are checked on disk. It also checks that a run stops when bubblewrap is unavailable.

**Weaker than separate Unix accounts.** Everything above is enforced by Claude
Code (its sandbox runtime and its permission checks) and by bubblewrap and the
kernel's namespaces, all inside the account that holds the PL's Claude login and
Git credentials. The specialist's own Claude process runs unsandboxed in that
account and holds the login token in memory; only the tools the model uses are
confined. A defect in Claude Code's sandbox or permission checks, in bubblewrap,
or a kernel namespace escape would expose the PL's credentials to a specialist.
Separate Unix accounts would not depend on Claude Code for that boundary, but
need a second login. Sandboxed commands also see two values the sandbox itself
sets: its proxy password (the proxy allows no hosts) and its session-inbox token
(unusable: Unix sockets are blocked). Both are tested.

**Enforced by the PL tools** (`forge-*`, running as the PL):

- **Identity gate:** exact `OWNER/NAME` on the single fetch URL and single push
  URL of `origin` (canonical github.com forms only; no URL rewriting, no
  credentials in URLs), top-level checkout, known commit and worktree history.
  Re-checked before every dispatch, commit and push. Pushes go to the verified URL.
- **Commit identity:** when the installation names one (`/etc/forgev2/identity.json`,
  `{"name": ..., "email": ...}`, owned by root or by the account that runs the PL),
  `forge-start` records it in the ledger for a new Work Order, and `forge-commit` makes every
  commit of that Work Order with it as author and committer, whatever the account's own Git
  identity or environment says, and refuses to record a commit that does not carry it. Only an
  identity Git records exactly as written is accepted. Without the file the account's identity
  is used and the ledger holds none. Under a root PL this keeps a person's name off delivery
  commits by default; it is not a boundary: `FORGE_IDENTITY_FILE` can name another file or, set
  empty, none (the ledger shows which). A hook in the PL-owned Git directory can still add
  commits or rewrite the one `forge-commit` made. No candidate is recorded unless the branch
  gains exactly one commit and, when an identity is configured, that commit carries it. A
  rewrite that keeps the identity, or any rewrite when none is configured, is not detected.
- **Ledger:** results bound to dispatches and candidates; a `pass`/`completed`
  only if the specialist reported it; the 4-execution limit and escalations are
  binding; a closed Work Order cannot change.
- **What gets pushed:** nothing by the PL (`forge-push` is retired). Publication
  is the Orchestrator's `forge-publish` under a separate Product Owner gate:
  source only, as new commits with exactly the approved trees, never forced, no
  delivery record and no local history. Commits made outside `forge-commit` are
  refused.
- **Secrets:** gitleaks (approved build, checked by path, owner and SHA-256)
  scans each commit and the whole branch before push, using ForgeV2's own rules.
  Repository allowlists, `.gitleaksignore` and `gitleaks:allow` are not honoured.
- **Worktree contents are untrusted:** the PL never runs code or Git hooks from
  the worktree, never trusts its `.git` pointer, and writes no part of the
  delivery record into it (the record stays in the private state directory).
- **Projects outside the PL home:** a project or worktree inside the PL's home
  or state directory is refused (specialists could not read it anyway).
- **Root is the default** (FV2-D026): the tools require `FORGE_ALLOW_ROOT=1` to run as root and record it in the ledger.
  A shared identity is not separation between agents. Specialists can read everything root can except root's home,
  Claude configuration and ForgeV2 state.

**Guard hook (policy on the PL's own tool calls):** while a Work Order is open
the PL cannot start in-process subagents or run `claude`/`bwrap` directly, makes
Git writes only through `forge-commit`, cannot push or run `forge-publish`, cannot edit the ledger, and
does not write into the shared worktree or follow links planted in it. Its shell
checks are pattern-based; it is not a security boundary.

**Not enforced:**

- The specialist's Claude process itself reaches Anthropic's API; only its
  commands are offline. It can read the worktree, the project checkout and
  anything else the account can read outside the denied paths (as root, nearly
  everything), and it reports text back to the PL.
- Each specialist starts in a directory of its own inside the Work Order's scratch area, so that
  reviewers running at the same time do not overwrite each other's files. This is a default
  location, not a boundary: every specialist can still read and write the whole scratch area.
  A specialist can replace another role's directory with a non-directory; that role's next
  dispatch is refused, recorded `void` and counted, and the Work Order ends `ESCALATED`.
- The PL is a Claude session reading text written by specialists (diffs,
  reports). Its tools bound what it can do, but prompt injection into the PL is
  not prevented.
- No browser on this host: web changes come back `ESCALATED` (Tester
  `INCONCLUSIVE`), never claimed as browser-verified.

| Property | Status |
| --- | --- |
| PL-tool gates (identity, ledger, dispatch, commit, push, secrets) | Tested: `tests/test_forgev2.py` |
| Specialist sandbox (commands, file tools, fail-closed start) for the Engineer, Auditor, Tester and DevSecOps | Test: `tests/host/sandbox-boundary.sh` (PASS, FAIL or NOT RUN per check). As root, on one development machine: host run 2 of 2026-12-26 passed with no FAIL and no NOT RUN at engine `4d8cfbf2` (`docs/evidence/ENGINE-SANDBOX-TEST-001.md`, "Host runs"). Verified per machine, engine revision and Claude Code version: a later revision that changes the engine is a new pair (FV2-D027) and has not been run |
| Delivery with sandboxed specialists | As root, on one development machine: one synthetic Work Order delivered at engine `4d8cfbf2` (`docs/evidence/ROOT-PROFILE-VERIFICATION-001.md`). Under a non-root account, live runs at an earlier engine version: `docs/evidence/FORGEV2-PLUGIN-BUILD-001.md`. Publication (`forge-publish`) exercised by fixture tests only |
| Access by external engineers | **Not assessed** |

## Tests

```sh
python3 -m unittest discover -s tests -v   # identity, loop limits, dispatch, sandbox settings, guard, commit/push,
                                           # sandbox-boundary classification and ledger
claude plugin validate plugin              # manifest and components
tests/host/sandbox-boundary.sh plugin      # as root, on the development machine: real sandboxed specialists (needs root's Claude login)
```

`tests/host/sandbox-boundary.sh` runs the Engineer, Auditor, Tester and DevSecOps
in the real sandbox. The PL account defaults to root (`FORGE_ALLOW_ROOT=1`); for
root the two sudo checks are NOT APPLICABLE and excluded from the counts. Each
check ends as PASS, FAIL or NOT RUN: a probe result counts only when Claude
Code's own tool events, a root-side process observer and the probe's result file
agree, and an absence counts only when the attempt is corroborated. Exit 0 means
all PASS, 1 any FAIL, 3 no FAIL but some NOT RUN, 2 a set-up or usage error. Each
run is appended to `ledger.jsonl` in a root-owned 0700 evidence directory outside
the repository (`FORGE_SBTEST_EVIDENCE`, default `/var/lib/forgev2-sbtest`), with
its outputs kept in a per-run directory.

## v0.4.0: records, publication, bytecode, configuration, Git inspection

- Delivery records are restricted: sealed in place in the private state directory
  (`forge-ledger seal`, `verify-records`), never committed or pushed. The seal detects
  change; it does not stop root. There is no delivery-record commit and no PL push.
- Publication is `forge-publish`, run by the Orchestrator under a separate Product
  Owner gate; `PUSH: no` is the default for root-profile Work Orders until then.
  The plan is bound to a restricted approval file (`--approval`: authority, repo,
  base, branch, author, date, record digest, and each step's source, tree and diff
  hash; for `--push` also the exact planned commits). A push runs only the trusted
  hooks of the PL-owned Git directory; hooks are never bypassed.
- A record closed by the v0.3.0 engine has no seal. `forge-ledger bootstrap-receipt
  --out FILE` writes a detached, restricted receipt for it without rewriting,
  re-closing or sealing the historical record, and `forge-publish
  --bootstrap-receipt FILE` then supports a dry run only: it reports the recorded
  outcome as it is, never as a v0.4 DELIVERED record, and refuses `--push`.
- Engine entrypoints never write bytecode (`-I -B` hook, `sys.dont_write_bytecode`).
- Specialists still share the account's Claude configuration. Writes are measured
  per dispatch (metadata only, `shared_config_delta`); this does not resolve
  shared-configuration isolation.
- Engine Git calls set `GIT_OPTIONAL_LOCKS=0`; inspect protected checkouts with
  `git --no-optional-locks` and `forge-ledger integrity`. Instruction and detection,
  not enforcement against a root process.
