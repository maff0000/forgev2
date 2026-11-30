# DRAFT — ENGINE-SANDBOX-TEST-001, proposed v1.2

**Not approved. Not dispatchable.** Issue: [#5](https://github.com/maff0000/forgev2/issues/5). On direction, this becomes a complete revised artifact in the Work Order's own path with its history preserved.

| Field | Change from v1.1 (`0490718f47c31010e28cfb2b9e59f9ab1d77c7b8`) |
| --- | --- |
| Base | `adb89037ea1f166720659e188cf4e0d5e9f4482a` (documents differ from the old base; engine and tests do not) |
| Environment | The designated engine-development environment; `host:/path`, checkout and worktrees verified and recorded before approval |
| Pinned installed engine | The revision actually installed on that environment, recorded with digests and never written |
| Identity | Per the Architect's identity choice; recommended dedicated non-root `forgedev` as in v1.1 |
| Scope, defects, file list, roles, counters, acceptance criteria | Unchanged (D1–D6; AC1–AC13, with AC2 and AC11 base and engine identities updated) |
| Added evidence | Operating system release, `bubblewrap`, `socat`, Claude Code and secret-scanner versions; unprivileged namespace behaviour observed |

**Exclusions unchanged:** no runtime engine behaviour change; no change to installed engines, applications or host configuration.

**Blockers:** identity choice; environment authorisation; credential; `host:/path`; exact-version approval.
