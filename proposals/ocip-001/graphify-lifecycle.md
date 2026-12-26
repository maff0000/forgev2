# Design candidate — Graphify lifecycle owned by ForgeV2

**Status: REVISED PROPOSAL, no engine change made.** Implements decisions D3, D4, D11 and corrections A1 and A2 recorded on FOUNDRY Issue #10. Basis: [evidence](graphify-evidence.md). Nothing here has run inside the engine.

## One rule

> A graph snapshot is identified by the content it was built from. Whoever needs intelligence asks for the snapshot of that content; if it does not exist it is built from empty; nothing else is ever presented as current.

Content-keyed full rebuilds. No upstream hooks, plugin, agent skills, tool server, automatic upgrade or incremental update. No model-backed extraction; semantic state is always `NOT_PERFORMED`. The producer sits behind an engine-owned interface (`build`, `verify`, `query`, `status`) so it can be replaced.

## Build

1. **Materialise content from Git objects.** For a commit, write each blob listed by `ls-tree` with `cat-file`. No checkout and no `archive`, so repository attributes, filters, `export-ignore` and hooks never apply. Symbolic links and submodules are not materialised; they are listed as unrepresented. For a working tree, copy tracked and untracked-unignored regular files under the same rules. Initialise the copy as a throwaway repository.
2. Remove repository-supplied graph output, ignore, configuration and provider files. Apply engine-managed exclusions (secrets, generated and vendored output); a project exclusion enters only through commissioning configuration and is part of the snapshot identity.
3. Run the pinned producer in the isolation profile below, with a cleared engine-defined environment, model backends and self-refresh disabled, and time and memory limits. Further hardening requirements are held in the restricted engineering record.
4. Validate output: expected files only, no links, size limit, schema, every source path relative and inside the input set, secret scan, every eligible tracked code file represented or listed as unrepresented. HTML and path sidecars are dropped.
5. Write provenance, then rename into place in one step. A snapshot without valid provenance does not exist.

## Identity, storage and states

Snapshot key = repository identity, commit and tree (or working-tree manifest digest marked `WORKING`), producer wheel digest, dependency lock digest, configuration digest, input document digests. Provenance adds output digest, coverage, duration, engine revision and `semantic: NOT_PERFORMED`. The producer's own revision stamp is ignored. A documentation change changes the key, so an older graph is `stale`.

Store: `<WORKTREES>/.forge-intel/`, outside every worktree, scratch directory and account home; written only by the builder; added to the specialist sandbox's `denyWrite` list. One store per project. Readers verify key and output digest before use. Base, candidate, main and released snapshots are retained. States are `current`, `stale`, `failed`, `missing`.

## A1 — Automatic reconciliation of the authoritative main graph

The engine never merges and never writes the application's canonical checkout. Merges happen on GitHub, so reconciliation is triggered around the existing lifecycle:

| Trigger | When | Covers |
| --- | --- | --- |
| T1 close-out | Required step in `ORCHESTRATOR.md`: after the Orchestrator verifies the merge commit it runs `forge-graph reconcile --expect <sha>` | Approved merges, immediately |
| T2 engine entry | `forge-start`, `forge-graph status` and any `main` query compare the observed head | Anything missed, before use |
| T3 scheduled check | One host timer, per registered project, hourly with jitter and back-off; one single-ref query; builds only on change | Merges performed outside the lifecycle while nobody is working |

**Approved (ruling 4):** one bounded timer **per host**, covering that host's registered projects hourly. It is a timer that exits, not a running service. The third Architect ruling (§9) accepts the initial limits: sequential projects, jitter and back-off, no overlap, one processor, 2 GiB, 10 minutes per project, 30 minutes per run, read-only credentials and no protected checkout mutation. Implementation and security approval are still required, limits are reviewed against measured performance, and a deferred project must not be starved. Other values below are proposals; all are tested before the timer is enabled:

| Area | Requirement |
| --- | --- |
| Schedule | Hourly with up to 10 minutes of random delay; never two runs at once; projects processed one at a time |
| Fairness | Projects are taken oldest completed check first, so one deferred by the run limit leads the next run; the age of the oldest unchecked project is recorded and an age over its bound is reported |
| Back-off | A failing project doubles its interval up to 24 hours and resets on success; one failure does not delay others |
| Resources | One processor, 2 GiB memory, 256 tasks, low I/O priority; 10 minutes per project, 30 minutes per run; capacity thresholds checked first |
| Credentials | Read-only per repository, or none for public repositories; held by the service identity; never a PL or push credential; not readable by specialists |
| Writes | Only the project's intelligence store; canonical checkout, refs and installed engines are read-only to the unit and digest-compared in tests |
| Interruption | Pointer unchanged; temporary output discarded; journal replayed; next run rebuilds |
| Negative tests | Push refused with the timer's credential; write to checkout refused; limit and time-out behaviour; kill at each step; unreachable remote; overlapping trigger; more projects than one run can cover, with each reached within the bound |

Procedure, identical for every trigger:

1. Take the store lock. Query the head of `main` at the remote URL verified by the engine's existing repository checks.
2. Equal to the main pointer: record the check time and stop.
3. Journal the intended revision; `main` now reports `stale` with that revision.
4. Fetch into a **store-owned bare mirror** with hooks disabled, no tags and no submodules. The canonical checkout, its refs, worktrees and the engine installation are untouched. Nothing is pushed.
5. Build and verify, then replace the main pointer atomically and close the journal.

A `main` answer is `current` only when the pointer equals the head observed by that request; if the head cannot be observed it is `stale: head not verified`. A non-fast-forward move is reconciled to the observed head and recorded as a finding. Interruption leaves the pointer unchanged; the next trigger discards the temporary directory and rebuilds. Repeated or concurrent triggers serialise on the lock and are no-ops once current.

Negative tests: merge made in the web interface; process killed at each step; remote unreachable; credential refused; head moves during build; forced head rewrite; two concurrent triggers; canonical checkout, refs and engine digests identical before and after.

## A2 — Isolation of building and querying

Repository content and graph content are hostile input.

**Build profile.** `bubblewrap`: all namespaces unshared (so no network), die with parent, new session, no capabilities, cleared environment, empty home and `/tmp`, read-only system and producer runtime, input read-only, one empty output writable, nothing else mounted; wall-clock, processor, memory, process and file-size limits. **The builder never holds administrative authority.** With a non-root PL it runs as that account, separated from the account's files by the sandbox. When the engine runs as root on a development host, it first switches to a dedicated unprivileged account and only then enters the sandbox, because a user namespace created by root does not by itself drop file authority.

**Query profile.** Specialists already run in a sandbox that forbids nested namespaces (`allowNestedUserNamespaces: false` in `sandbox_settings`), so inside a specialist that sandbox is the boundary: no network, store read-only. Outside a specialist (PL, Orchestrator, interactive session) `forge-graph` applies the build profile with the snapshot read-only. Only `query`, `explain`, `path`, `affected`, `section` and `status` are exposed.

| Required coverage | Control | Negative control that must fail safely |
| --- | --- | --- |
| Execution identity | Non-administrative builder that cannot reach the caller's files | Builder asked to read the PL's home, credentials and a root-only file |
| Network denial | Unshared network; specialist strict empty allowlist | Connection and name resolution attempts from builder and specialist |
| Filesystem | Explicit binds only | Read and write attempts on home, credentials, other project, engine, canonical checkout |
| Engine configuration | Environment cleared and defined by engine | Hostile ambient variables and keys select nothing |
| Repository configuration | Removed before build | Ignore, configuration and provider files have no effect |
| Hostile contents | No repository code runs in any context | Seeded hostile files placed to trigger execution |
| Links, traversal | Not materialised; output paths validated | Absolute, parent and symlink escapes, including swapped during copy |
| Sensitive files | Engine exclusions plus output secret scan | Seeded markers absent from graph and answers |
| Environment | Cleared | Marker variables invisible |
| Output validation | Step 4 | Oversized, malformed, extra-file and foreign-path output refused |
| Resources | Limits | Deep, huge and looping inputs terminate within limits |
| Concurrency | Lock, unique temporaries | Parallel builders and readers |
| Interruption | Atomic publish | Kill at each step leaves nothing usable partial |
| Protected storage | Outside writable roots; `denyWrite` | Engineer and reviewer attempts to alter a snapshot or pointer |

Each row is proven separately in each context: PL session, each specialist role, Orchestrator close-out, scheduled check and interactive session. **None is proven yet.** Containerisation, environment settings and role text are not accepted as proof. Source text in docstrings, marked comments and headings is carried into graphs and answers, including instruction-like or secret-like text: the secret scan reduces but does not remove this, and role instructions treat graph text as data.

## D11 — Engine behaviour when intelligence is missing

**Approved (ruling 5):** `DELIVERED` is refused when mandatory evidence is missing unless a valid, scoped, unexpired Architect exception exists; an exception is never shown as pass; existing protections and counters are preserved.

| Point | Action | If it fails after a bounded retry |
| --- | --- | --- |
| Commissioning | First build, or `AWAITING_SOURCE` where there is no eligible file | Commissioning does not pass |
| `forge-start` | Ensure base snapshot | Work continues; ledger records `GRAPH_UNAVAILABLE` |
| Engineer or interactive work | `WORKING` snapshot on demand | Answer refused; use source search |
| `forge-commit` | Ensure candidate snapshot | Commit stands; recorded |
| `forge-dispatch` | Verify the exact candidate snapshot and pass its path | Reviewer told none is available; no other graph substituted |
| `forge-ledger` outcome | `DELIVERED` requires verified candidate evidence | **`DELIVERED` refused** unless the ledger holds an Architect exception reference with scope and unexpired date; otherwise the outcome is `ESCALATED: GRAPH_EVIDENCE_MISSING` |
| Push and report | Delivery record states `CURRENT`, `MISSING` or `EXCEPTION` | Shown as such; never pass |

The engine can record an exception reference but cannot authenticate its author where logins are shared; the Architect confirms it at acceptance. These rules apply to projects bound under the commissioning standard.

## Queries and agent instructions

`forge-graph` is referenced by absolute path in each assignment and prints revision, state, coverage and semantic state with every answer. Use is navigation and hypothesis. For relationship types recorded as unreliable for a language, instructions require source search. Assurance verdicts cite source.

## Cost

Full builds observed under 1 s for the framework repositories and 45 s, 333 MB resident and 79 MB output for 805 code files, outside any sandbox. A size limit with a clear failure is part of the work. No saving of model context or time is claimed.
