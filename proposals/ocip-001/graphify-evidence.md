# Graphify 0.9.123 — assessment evidence (2026-11-30)

**Scope of this evidence.** One static source review, five runtime probes, a dependency assessment and a usefulness benchmark of one release. Not an audit of its ~114k lines, and not an approval to install it.

## Identity

| Item | Value |
| --- | --- |
| Repository / tag | `Graphify-Labs/graphify`, `v0.9.123` = `5d962d2da8a9d8f50d632aaa8686d63dcf2450ff` (unsigned, lightweight tag) |
| Package | PyPI `graphifyy` (two y). Other similarly named packages have other owners |
| Wheel SHA-256 | `91d8602f7f6a9d17f53cabd928c5ebf37e334071d542466283684584b5b70b9d` |
| Provenance | 246 wheel files equal the tag's blobs. PyPI attestation names the tag and commit; its signature was not cryptographically verified at first assessment; see the update below |
| Licence | Apache-2.0 (earlier portions MIT). Extras include an AGPL grammar and an LGPL driver; the base install used here includes neither extra |
| Churn | 48 releases between 2026-10-01 and the review |
| Dependency lock | [`graphify-wheel-lock.sha256`](graphify-wheel-lock.sha256): 31 wheels, CPython 3.12 x86_64. Digests later matched against the package index for all 31 (see dependency assessment) |

## Runtime method

`python:3.12-bookworm` (`sha256:5f0cc9bc924d72614831d2b1575de5d7c4114609a0d42ca60dfc2f0abca10dd6`), offline hash-checked install, no network, non-root, read-only root, no capabilities. Fixtures: clones of the FOUNDRY and ForgeV2 baselines and of the Graphify tag (the large case). A Python audit hook recorded socket and process events. Run on a shared development machine, four CPUs.

## Results

| Question | Observed |
| --- | --- |
| Full build cost, `update --force` into an empty output | ForgeV2 0.8 s, 64 MB; FOUNDRY (documents only) 0.4 s; large (805 code files) 45 s, 333 MB RSS, 79 MB output |
| Determinism | `graph.json` byte-identical across two builds of the same commit from different paths, all three fixtures. The output embeds the commit stamp, so different commits of identical content differ (see corpus) |
| Documents without a model | `update` records Markdown structure; `extract --code-only` skips documents and fails on a documents-only repository |
| Building from a Git-less export of a revision | Byte-identical across two export locations. ForgeV2 and FOUNDRY equal to the checkout build. Large fixture lacked two tracked documents that match its ignore rules; re-initialising the export as a throwaway repository gave a graph with no node or link difference from the checkout build. Without a repository there is no revision stamp; some sidecar files record the build path |
| Repository-supplied `.graphifyignore` | Removed a whole source directory from the graph |
| Output location | Default writes `graphify-out/` inside the repository (27 untracked files on ForgeV2 with `extract`). `GRAPHIFY_OUT` outside the tree left the repository clean |
| Incremental `update` against a clean build | Modify one file on ForgeV2: equal. Rename or delete: nodes and edges missing and stale ones retained (up to 91 links missing on the large fixture). Adding one file on the large fixture: still unequal. Control with no change: equal |
| Incremental no-op / one file, large | About 12.5 s and 570 MB RSS: saves time, loses equality |
| Revision stamp | Not advanced by an update that changed no topology. Equal to `HEAD` for a build that included uncommitted edits (no dirty marker). Query served a symbol after its source was deleted, with no warning |
| Interrupted full build (7 points, two build commands) | No `graph.json` left; rerun succeeded where rerun was tested |
| Interrupted incremental update (7 effective points) | Previous graph retained with the old stamp. At the six compared points the rerun differed from a clean build by exactly as much as an uninterrupted update did |
| Two worktrees, separate outputs, concurrent | Isolated; neither dirtied; no cross-contamination |
| Three writers, same output | All exit 0, graph parses. Content equality not checked; treat as unsafe |
| Upstream Git hooks | A commit in a linked worktree updated no graph; the same hooks updated it in the main checkout. Install also created `.gitattributes` |
| Model backends | An ambient cloud variable or API key selects a hosted backend for documents. Without a key, community labelling invoked the `claude` command. With `GRAPHIFY_BACKEND=none`, neither happened |
| Network | No socket events during code-only and structural builds. In backend-selection cases the SDKs were not installed, so absence of traffic there proves nothing about safety |
| Processes started | Included `git` and, for Fortran sources, the system C preprocessor |
| Query cost and writes | About 0.3 s; no files changed with the output read-only |
| **Call accuracy** | ForgeV2: **0 of 83** cross-file (file, function) call pairs made through `import module as alias` from extensionless scripts were edges (cause isolated below); `affected check_repo` answered "no affected nodes" although four scripts call it. Large fixture, name-based ground truth (noisy where module names repeat): 1925/2099 `from` imports, 198/202 module attributes, 136/164 aliases |
| What source text is carried | Longer docstrings, `NOTE:` and `WHY:` comments and Markdown headings are copied into the graph and query output, including instruction-like text. Assigned values, default arguments, plain comments, Markdown body and `.env` were not. A short docstring was not |
| Empty repository | Extraction exits non-zero with no graph |

## Why the calls are missed (A6)

A controlled comparison varied import form, file extension, directory layout and call site; ground truth is written by hand in [`benchmark/graph_benchmark.py`](benchmark/graph_benchmark.py). The import edge was present in all 48 cases. The **call** edge:

| Call site | `import m` | `import m as H` | `from m import f` | `from m import f as g` |
| --- | --- | --- | --- | --- |
| Top level of a script, `.py` and extensionless | 0/6 | 0/6 | 0/6 | 0/6 |
| Inside a function, `.py` | 1/3 (same directory only) | 0/3 | 3/3 | 3/3 |
| Inside a function, extensionless | 1/3 (same directory only) | 0/3 | 3/3 | 0/3 |

Further cases: aliasing a package module to its own final name resolved; aliasing it to a different name did not. ForgeV2 calls its library through a different-name alias, which never produced a call edge in any tested form. **The 0 of 83 result stands.**

## Representative corpus (A6)

Python, JavaScript, TypeScript, shell, Go and Markdown, small and synthetic.

| Measure | Result |
| --- | --- |
| Files represented | 20/20 |
| Definitions found | 33/33 |
| Calls | 17/21: Python 6/8, JavaScript 4/4, TypeScript 4/4, shell 2/3, Go 1/2 |
| Imports | 13/14 (shell `source` missed) |
| Inheritance | 3/3 |
| Unexpected edges in the checked relationships | none observed |
| Traps (comment mention, same-named function, dynamic `getattr` call) | none became a false edge |
| Repeat builds | Same commit: same node and link sets across runs and paths. Three separately committed copies: raw files not all identical; byte-identical once the embedded commit stamp is masked |
| Build time | about 0.4 to 0.5 s |

Against the proposed minimum criteria in the FOUNDRY candidate, this corpus passes file and definition coverage, falls below call recall for Python-style module calls and has too few samples per language to establish any language as reliable. **Not yet measured:** task accuracy and model context consumed with and without the graph, query usefulness, and resources at repository scale beyond the single large fixture. No benefit to agent work is established.

## Dependency assessment (A3)

Static: wheels were read, not imported.

| Check | Result |
| --- | --- |
| Index digests | 31/31 match; none yanked |
| Release against source | Graphify wheel: 246/246 files identical to the tagged tree, none extra |
| Publisher attestations | Present for 5 (graphifyy, networkx, numpy, RapidFuzz, tree-sitter-powershell); **26 have none**. Presence read from the index; signatures verified later; see the update below |
| Known vulnerabilities | No OSV record for any pinned version on the assessment date. Absence of records is not absence of defects |
| Native code | 29 of 31 wheels contain native binaries, not rebuilt from source |
| Installation-time hooks | No `.pth` files |
| Licences | Graphify Apache-2.0 (earlier portions MIT); others MIT, BSD-3-Clause or similar permissive by metadata. Several grammar packages declare no licence classifier and need their files read for the register |
| **Licence review item** | The numpy wheel bundles OpenBLAS and Fortran runtime code and its licence file includes GPL-3.0 text with the GCC Runtime Library Exception. Needs review before customer redistribution |
| Offline reproducible install | Two independent hash-required installs gave identical trees (2232 files) |
| Interpreter requirement | The release declares Python `>=3.11.5,<3.15`; the lock is CPython 3.12. An older distribution interpreter (for example 3.11.2) cannot install it |
| Freshness | The release was two days old when assessed; the project released 48 times between 1 October and the review |
| Not yet done | External-code register entries; upgrade and rollback exercise; advisory monitoring arrangement (attestation signatures were verified later; see the update below) |

Upgrade (proposed): new lock, repeat of these checks, the probes and benchmark, side-by-side install, rollback by selecting the previous engine path; snapshots are keyed by producer so versions never mix. Monitoring (proposed): advisory sources checked at least weekly for the producer and quarterly review of all pins; any applicable advisory blocks new use until assessed. **Dependency approval has not been requested.**

## Not tested

Semantic (model) extraction; upstream skills and plugins (static review only: they write agent settings and instruct unpinned self-upgrade); the query tool server; merge of multiple graphs; languages beyond what the fixtures contain; behaviour under the ForgeV2 sandbox; token or task-quality benefit to Claude. **No saving in tokens or time for agent work is claimed.**

## Conclusion

A candidate for use only as a pinned, sandboxed, network-denied command-line builder and reader, with every build isolated as the [lifecycle design](graphify-lifecycle.md) describes, and with its call relationships not relied on where measured recall is low. Not usable as shipped for unattended delivery: its hooks, skills, plugin, incremental mode and automatic backends are not relied on.

## Update, 30 November 2026: signatures and a standalone interpreter

Assessment only, in disposable containers on the designated development host. **Approval stays HELD.** The host's system Python (3.11.2) was not changed.

### Wheel set

All 31 files downloaded from the package index match the lock; none is yanked; the index metadata lists no known vulnerability for these versions (one source, not an advisory review). Signatures of the 5 attested files were verified cryptographically with `pypi-attestations` 0.0.29 (`sigstore` 4.6.0) against the publisher repository named in each attestation:

| Distribution | Publisher repository | Result |
| --- | --- | --- |
| graphifyy | `Graphify-Labs/graphify` | verified |
| networkx | `networkx/networkx` | verified |
| numpy | `numpy/numpy-release` | verified |
| rapidfuzz | `rapidfuzz/RapidFuzz` | verified |
| tree_sitter_powershell | `airbus-cert/tree-sitter-powershell` | verified |

The other 26 have no attestation; their only identity evidence remains the digest.

### Standalone interpreter candidate

| Item | Observed |
| --- | --- |
| Asset | `astral-sh/python-build-standalone` release `20261124`, `cpython-3.12.16+20261124-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz` |
| SHA-256 | `7e1adaea26c959d13aa1120be1ae62a1ea1bb52adcb382679fffe9217e22adff` |
| Digest agreement | Release checksum file and release API both match; release marked immutable: true |
| Provenance | 1 build attestation verified (SLSA provenance, workflow `https://github.com/astral-sh/python-build-standalone/.github/workflows/release.yml@refs/heads/main`), subject digest matches. A second attestation on the same digest could not be loaded by this verifier (no transparency log entry) and is **not verified** |
| Offline use | Debian 12 base image with no Python, no network, non-root, no capabilities: interpreter ran from its own directory (3.12.16), virtual environment created, all 31 wheels installed with required hashes, `pip check` clean, an altered digest refused, a two-function build produced a graph |
| Size | Interpreter 109 MB; environment 205 MB |
| Bundled libraries | OpenSSL 3.5.9 and SQLite 3.54.1 among others: they become the programme's to monitor and upgrade |
| Licences | Install-only archive: one licence file outside the installed `pip` package, CPython's `lib/python3.12/LICENSE.txt`, which does not mention OpenSSL, SQLite, zlib, libffi, ncurses or readline. The same release's full archive (`pgo+lto-full`, SHA-256 `1962e693cb4a5ecbb004e6606cf0d196baa19672f6814586a366faeb8f2fd56c`, matching the release checksum file) carries 20 licence texts under `python/licenses/` and component metadata. That metadata lists `_dbm` as linking Berkeley DB under the **Sleepycat** licence, which has source-availability conditions on redistribution: **for the licence review**. Correspondence of that metadata to the install-only binary was not verified |

Proposed form, if approved: pinned by this digest, installed root-owned beside the engine, selected by absolute path, never replacing a system interpreter; upgrade by installing beside and switching the path.

### Still open

Register entries; licence review (interpreter bundle, including the Berkeley DB component, and the numpy runtime text), with the licence texts to ship beside a pinned interpreter; independently pinning the expected publisher repository of each package (each file was verified only against the repository its own attestation names); upgrade and rollback exercise; advisory monitoring in operation; pinning of the verification tooling itself (it was not hash-locked); the sandbox and builder isolation proofs. A verified signature identifies the publisher's workflow; it says nothing about the safety of the code.
