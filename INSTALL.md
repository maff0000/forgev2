# ForgeV2 — installation checklist for Claude

ForgeV2 is **AI-first**. This is a task list for Claude, **not** a self-installer or a new governance workflow. The Product Owner supplies the target and authorises material changes; Claude carries out routine installation, fixes ordinary problems, tests, and reports the outcome.

**Release status:** The ForgeV2 plugin is in `plugin/` (manifest `plugin/.claude-plugin/plugin.json`, version in that file). It is pending independent review; install it from the reviewed commit only. Usage, Work Order format and the Orchestrator command are in [plugin/README.md](plugin/README.md).

## Commands Claude uses

```sh
claude plugin validate <checkout>/plugin            # must pass
# Launch PL with --plugin-dir "$ENGINE/plugin", ENGINE being the engine checkout (never a user-scope copy)
python3 -m unittest discover -s <checkout>/tests    # plugin self-tests
<checkout>/tests/host/sandbox-boundary.sh <checkout>/plugin   # as root, on the development machine
```

Prerequisites on the development machine: the installation below, `git`, `python3`, gitleaks installed root-owned at `/usr/local/bin/gitleaks` from the official release after checking the archive against the release-published SHA-256 (v8.30.1 linux x64: archive `551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb`, binary `88f91962aa2f93ac6ab281d553b9e125f5197bbbce38f9f2437f7299c32e5509`; the plugin refuses any other build unless its SHA-256 is listed in `FORGE_GITLEAKS_SHA256`), and, only for publication with `forge-publish --push`, push access to the target repository from the Orchestrator's account.

## Installation (root, the default)

ForgeV2 is an internal engineering tool (FV2-D026). The Orchestrator, the PL and every specialist run locally as the existing root account, with its existing Claude login and Git credential, on any compatible development machine. No account is created or switched, and no sudoers rule, extra credential or remote route is needed. No machine needs a separate sign-off: `forge-start` checks that `HOST` identifies this machine and records it, with the project root and worktree, in the ledger. Not for customer or production installations, and not on a machine that also runs live services or holds customer data without explicit approval.

```sh
# 1. Sandbox dependencies (Debian packages)
apt-get install bubblewrap socat
# 2. A root-owned copy of the verified Claude Code binary already installed for root
install -o root -g root -m 0755 ~/.local/share/claude/versions/<version> /usr/local/bin/claude
# 3. The identity delivery commits carry: the agent's, named for the installation
install -d -o root -g root -m 0755 /etc/forgev2
printf '{"name": "%s", "email": "%s"}\n' "<agent name>" "<agent email>" > /etc/forgev2/identity.json
chmod 0644 /etc/forgev2/identity.json
#    (the name and the email must not contain " or \; forge-start refuses an identity that Git
#    would not record exactly as written)
#    Without that file delivery commits carry root's own Git identity (often a person's), and
#    forge-start refuses to start if root has none:
#    git config --global user.name "<name>"; git config --global user.email "<email>"
```

Then place the engine checkout outside every project, and for each project a directory holding sibling `main` and `worktrees`, outside root's home. Start the PL with `FORGE_ALLOW_ROOT=1`, in a new empty directory, as [plugin/ORCHESTRATOR.md](plugin/ORCHESTRATOR.md) shows; the engine records `root_override` in the ledger. Root's user-level Claude settings, hooks, plugins and memory load into the PL session: check them before the first Work Order.

**What this does not give.** One operating-system identity is not technical separation between agents; root-written records are not tamper-proof, and a root process can change the engine checkout. The specialist sandbox is the only technical restriction: a specialist can read everything root can outside root's home, Claude configuration and ForgeV2 state. The root profile is verified per machine: only after the sandbox boundary test and one synthetic delivery pass there. It was first verified on one development machine on 2026-12-26, at engine `4d8cfbf2` and Claude Code 2.1.322 (`docs/evidence/ROOT-PROFILE-VERIFICATION-001.md`); that says nothing about another machine or another Claude Code version.

Verify, as root, with `<checkout>/tests/host/sandbox-boundary.sh <checkout>/plugin`.

## Product Owner's one-line request

> Claude, review `https://github.com/maff0000/forgev2`, follow its `INSTALL.md`, install the approved ForgeV2 version on the named target, connect it to my existing Orchestrator, test it, and report PASS or the specific blocker. Reuse my working Claude subscription; do not create another login, subscription, or API key.

**Target separation:** the engine checkout (and any FOUNDRY reference) is not an application workspace and is not changed during application Work Orders. Every application WO supplies `HOST`, `ROOT` and `WORKTREES` for the local development machine. The plugin rejects a remote `HOST`; delivery is local. Do not substitute a temporary directory to get past this gate.

## Claude's to-do list

1. **Discover the environment:** Identify the local development machine and its current Orchestrator/Claude setup. Reuse them; do not duplicate the Orchestrator.
2. **Inspect source:** Verify repository identity (`maff0000/forgev2`), selected version, source integrity, and target paths. Preserve dirty work and the working ForgeV1 installation. Read only the relevant repo instructions.
3. **Confirm product readiness:** Find and inspect the versioned `plugin/` package, its manifest, roles, and skills. If missing, report **NOT YET INSTALLABLE** and stop. Do not improvise a plugin.
4. **Check prerequisites:** Verify the compatible Claude CLI, needed tools, Git access, and the existing root login. Prefer what already works. The Orchestrator initiates the PL using the Product Owner's existing Claude subscription; do not require separate role subscriptions. No credential is passed to a specialist.
5. **Install and configure:** Follow [Claude's official plugin guidance](https://code.claude.com/docs/en/plugins), validate the actual package, and make it available to the existing Orchestrator/PL. Reuse established project and worktree directories; do not change unrelated services or network configuration.
6. **Test:** Confirm the installed plugin/version, role discovery, Orchestrator → PL initiation, correct repository rejection cases, and the specialist sandbox boundary with disposable fixtures. Do not deploy an application as an installation test.
7. **Finish:** Report version and exact SHA, changed paths, tests, PASS/FAIL, and any genuine blockers. If already installed correctly, say **ALREADY INSTALLED — VERIFIED**. Never claim success from documentation alone.

## Stop only for material reasons

Ask the Product Owner for **one consolidated approval** when host changes beyond this checklist, new credentials, or materially destructive operations are required. Stop on unknown host identity, missing software, failed isolation tests, or an unsatisfied security-critical prerequisite. Otherwise proceed autonomously with recoverable corrections. Do not change ForgeV1, protected engine/application roots, or engineer on unrelated projects without explicit authority.

## v0.4.0 notes

- Records are sealed in the private state directory and never pushed; publication is `forge-publish` under a separate Product Owner gate (`forge-push` is retired).
- The hook runs `/usr/bin/python3 -I -B`; no engine entrypoint writes bytecode.
- Start the PL with `GIT_OPTIONAL_LOCKS=0` and inspect the installed engine only with `git --no-optional-locks` (detection, not enforcement against root).
- Specialists use the shared Claude configuration; writes are measured, not isolated.
