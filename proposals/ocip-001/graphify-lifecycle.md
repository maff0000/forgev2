# Proposed design — Graphify lifecycle owned by ForgeV2

**Status: PROPOSAL, no engine change made.** Basis: [evidence](graphify-evidence.md).

## One rule instead of many hooks

> A graph snapshot is identified by the content it was built from. Whoever needs intelligence asks for the snapshot of the current content; if it does not exist it is built from empty; nothing else is ever presented as current.

Checkout, pull, merge, rebase, branch switch, rename and delete all change content, so they need no separate handler. There are no Git hooks, watchers, daemons or incremental updates.

## Build

1. Copy the content into a temporary directory: `git archive` of a commit, or for a working tree the tracked and untracked-unignored files. Initialise it as a throwaway repository with all copied files added.
2. Remove repository-supplied `graphify-out/`, `.graphifyignore`, `.graphifyrc` and provider files. Apply engine-managed exclusions (secrets, generated and vendored output); a project exclusion is added only through commissioning configuration and is part of the snapshot identity.
3. Run `graphify update <copy> --force` in a `bubblewrap` sandbox: no network, empty home, only the copy and an empty output writable, a cleared engine-defined environment with model backends and self-refresh disabled (`GRAPHIFY_BACKEND=none`, `GRAPHIFY_NO_AUTO_REFRESH=1`), and time and memory limits.
4. Drop HTML output (it references remote scripts) and path sidecars. Validate: JSON parses, every tracked eligible code file appears or is listed as unrepresented, secret scan passes.
5. Write provenance, then rename the directory into place in one step. A snapshot without valid provenance does not exist.

## Identity and provenance

Snapshot key = repository identity, content digest (commit and tree SHA, or a working-tree manifest digest marked `WORKING`), Graphify wheel digest, dependency lock digest, configuration digest. Provenance records those, the output digest, file coverage, build time, engine revision, and `semantic: NOT_PERFORMED`. The producer's own revision stamp is ignored.

## Storage and isolation

`<WORKTREES>/.forge-intel/<key>/`: written by the PL account, read-only to specialists (their sandbox grants no write there; also listed in `denyWrite`), outside every worktree so `git add -A` cannot commit it, outside scratch so a specialist cannot poison it. One store per project. Worktrees with equal content share a snapshot; different content has different keys. A reader verifies key and output digest before use. Retention keeps base, candidate, main and released revisions; others are pruned.

## When the engine acts

The graph is an advisory aid, so the proposal is that its failure labels the delivery and does not stop it (decision D11; the alternative is to block).

| Lifecycle point | Action | If it still fails after a bounded retry |
| --- | --- | --- |
| Commissioning | First build, or `AWAITING_SOURCE` for a repository with no eligible file | Item not passed |
| `forge-start` | Ensure base snapshot | Continue, recorded `GRAPH_UNAVAILABLE` |
| Engineer or interactive session working | `forge-graph` builds a `WORKING` snapshot on demand when the tree digest changed | Answer refused; use source search |
| `forge-commit` | Ensure candidate snapshot | Commit stands, recorded `GRAPH_UNAVAILABLE` |
| `forge-dispatch` | Verify the snapshot for the exact candidate and pass its path | Reviewer is told no graph is available; no other graph is substituted |
| Push, close | Record snapshot identity or unavailability in the delivery record | Checklist F1 shows not passed; the Architect decides on acceptance |
| After merge | Ensure snapshot of the new `main` on next start or `forge-graph sync` | Stale state reported |
| Engine or Graphify upgrade | Key changes, so snapshots rebuild | Previous engine install remains the rollback |

Recovery is always delete the temporary directory and build from empty. A snapshot that fails verification is treated as unavailable, never used.

## Queries

One root-owned read-only command, `forge-graph`, offers `query`, `explain`, `path`, `affected`, `section` and `status`. It selects the snapshot by content, sets the engine-defined environment, prints revision, coverage and the semantic state with every answer, and exposes no other Graphify command. Specialists reach it on their fixed `PATH`; this must be proven from a real dispatch. Project sessions get a ForgeV2-owned instruction block and skill. The upstream installer, skill, hooks, plugin and tool server are not used.

## What the graph may be used for

Navigation and hypothesis. **An empty or small result never shows that something is unused or safe**: in ForgeV2's own scripts, calls through an imported module alias were missed entirely (0 of 83; cause not isolated; the same style mostly resolved on a larger codebase). Role instructions require source search before any claim about callers or impact, and assurance verdicts cite source, not graph output. Graph text is untrusted data that can carry instructions.

## Semantic freshness

Only deterministic extraction runs: code structure and Markdown headings and marked comments. No model backend is approved, so meaning-level document intelligence is `NOT_PERFORMED` and shown as such. Enabling it needs an Architect decision on provider, data transfer, cost and assurance.

## Cost

Full build observed at under 1 s for the framework repositories and 45 s, 333 MB RSS and 79 MB output for 805 code files. Candidate builds add that once per candidate. A size limit that blocks with a clear message is part of the engine work. No token saving is claimed; benefit is measured in the pilot.
