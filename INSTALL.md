# ForgeV2 — installation checklist for Claude

ForgeV2 is **AI-first**. This is a task list for Claude, **not** a self-installer or a new governance workflow. Matt supplies the target and authorises material changes; Claude carries out routine installation, fixes ordinary problems, tests, and reports the outcome.

**Release status:** The ForgeV2 plugin is in `plugin/` (manifest `plugin/.claude-plugin/plugin.json`, version in that file). It is pending independent review; install it from the reviewed commit only. Usage, Work Order format and the Orchestrator command are in [plugin/README.md](plugin/README.md).

## Commands Claude uses

```sh
claude plugin validate <checkout>/plugin            # must pass
# Launch PL with --plugin-dir <root-owned checkout>/plugin (never a user-scope, PL-writable copy)
python3 -m unittest discover -s <checkout>/tests    # plugin self-tests
<checkout>/tests/host/sandbox-boundary.sh <checkout>/plugin   # as root; execution host only
```

Prerequisites on the execution host: the one-time host set-up below, `git`, `python3`, gitleaks installed root-owned at `/usr/local/bin/gitleaks` from the official release after checking the archive against the release-published SHA-256 (v8.30.1 linux x64: archive `551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb`, binary `88f91962aa2f93ac6ab281d553b9e125f5197bbbce38f9f2437f7299c32e5509`; the plugin refuses any other build unless its SHA-256 is listed in `FORGE_GITLEAKS_SHA256`), and push access for the PL account to the target repository.

## One-time host set-up (root, with Matt's approval)

ForgeV2 runs the PL and every specialist as the existing non-root `forgev2-pl` account (0700 home), under one Claude login. Specialists are confined by Claude Code's sandbox, which needs bubblewrap and socat. Claude carries out steps 1-2b and records the output; step 3 is Matt's.

```sh
# 1. Sandbox dependencies (Debian packages)
apt-get install bubblewrap socat
# 2. Claude Code for the PL account: a root-owned copy of the verified binary already installed for root
install -o root -g root -m 0755 ~/.local/share/claude/versions/<version> /usr/local/bin/claude
# 2b. Git author identity for ForgeV2's commits (forge-start refuses to start without one)
sudo -u forgev2-pl -H git config --global user.name "<name>"
sudo -u forgev2-pl -H git config --global user.email "<email>"
```

3. **Matt** logs `forgev2-pl` into his existing subscription, once (one browser sign-in; the login persists between Work Orders):

```sh
sudo -u forgev2-pl -H sh -c 'cd && DISABLE_AUTOUPDATER=1 /usr/local/bin/claude auth login'
```

Verify, as root, with `<checkout>/tests/host/sandbox-boundary.sh <checkout>/plugin`.

### Development host (FV2-D024)

On a host Matt designates as a development host, the PL and specialists may run under an existing account he names, including root, instead of `forgev2-pl`. In that case:

- Step 1 (bubblewrap, socat), the root-owned `/usr/local/bin/claude` and the approved gitleaks are still required.
- No account is created. Step 2b uses the account's existing Git identity, and step 3 is not needed when the account is already logged in to Claude.
- When the account is root, the PL is started with `FORGE_ALLOW_ROOT=1`. The ledger records the override.
- Start the PL in an empty directory, not in `ROOT`, a worktree or a directory with its own `CLAUDE.md`. The account's user-level Claude settings, hooks, plugins and memory load into the PL session; check them before the first Work Order.

The specialists' sandbox is then the only boundary between a Work Order and everything that account can read. A root PL delivery and the sandbox boundary test have not yet been run in this profile; treat the first run on each such host as the proof. Review identity separation with Matt before using a production host.

## Matt's one-line request

> Claude, review `https://github.com/maff0000/forgev2`, follow its `INSTALL.md`, install the approved ForgeV2 version on the named target, connect it to my existing Orchestrator, test it, and report PASS or the specific blocker. Reuse my working Claude subscription; do not create another login, subscription, or API key.

**Target separation:** Trinity's planned `/srv/forgev2` is the immutable
engine installation; `/srv/foundry` is an optional immutable framework
reference. Do not create or change either on Trinity before sign-off. Every
application WO must supply `HOST`, `ROOT` and `WORKTREES`, verified as the
development machine and its distinct canonical checkout/worktree directory.
The current plugin uses local Git/filesystem tools and rejects a remote `HOST`;
the remote execution mechanism must be explicitly installed and tested before
the Orchestrator can deliver to a different host. Do not substitute a local
checkout or use a temp directory to get past this gate.

## Claude's to-do list

1. **Discover the environment:** Identify the approved host, current Orchestrator/Claude setup, and whether this machine is the controller or an execution VPS. Reuse the existing control plane; do not duplicate the Orchestrator.
2. **Inspect source:** Verify repository identity (`maff0000/forgev2`), selected version, source integrity, and target paths. Preserve dirty work and the working ForgeV1 installation. Read only the relevant repo instructions.
3. **Confirm product readiness:** Find and inspect the versioned `plugin/` package, its manifest, roles, and skills. If missing, report **NOT YET INSTALLABLE** and stop. Do not improvise a plugin.
4. **Check prerequisites:** Verify the compatible Claude CLI, needed tools, Git access, and any existing configured service identities. Prefer what already works. The Orchestrator initiates the PL using Matt's existing Claude subscription; do not require separate role subscriptions. Keep PL Git credentials away from Engineer.
5. **Install and configure:** Follow [Claude's official plugin guidance](https://code.claude.com/docs/en/plugins), validate the actual package, and make it available to the existing Orchestrator/PL. Reuse established non-root worktree boundaries on execution hosts; do not change unrelated services or the provider-managed firewall.
6. **Test:** Confirm the installed plugin/version, role discovery, Orchestrator → PL initiation, correct repository rejection cases, and PL/Engineer filesystem separation with disposable fixtures. Do not deploy an application as an installation test.
7. **Finish:** Report version and exact SHA, changed paths, tests, PASS/FAIL, and any genuine blockers. If already installed correctly, say **ALREADY INSTALLED — VERIFIED**. Never claim success from documentation alone.

## Stop only for material reasons

Ask Matt for **one consolidated approval** when new privileged host changes, credentials, or materially destructive operations are required. Stop on unknown host identity, missing software, failed isolation tests, or an unsatisfied security-critical prerequisite. Otherwise proceed autonomously with recoverable corrections. Do not change ForgeV1, protected engine/application roots, or engineer on unrelated projects without explicit authority.

## v0.4.0 notes

- Records are sealed in the private state directory and never pushed; publication is `forge-publish` under a separate Product Owner gate (`forge-push` is retired).
- The hook runs `/usr/bin/python3 -I -B`; no engine entrypoint writes bytecode.
- Start the PL with `GIT_OPTIONAL_LOCKS=0` and inspect the installed engine only with `git --no-optional-locks` (detection, not enforcement against root).
- Specialists use the shared Claude configuration; writes are measured, not isolated.
