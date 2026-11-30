# Design candidate — shared infrastructure commissioning

**Status: REVISED PROPOSAL. No definition, module or installation exists.** Implements the FOUNDRY candidate `standards/virgil-infrastructure.md` and correction A5.

## Canonical definitions

```text
infrastructure/virgil/
  graylog/          compose.yaml, configuration/, version.lock
  prometheus/       compose.yaml, configuration/, version.lock
  alertmanager/     compose.yaml, configuration/, version.lock
  opentelemetry/    compose.yaml, configuration/, version.lock
  commissioning/    modules
  tests/
  documentation/    installation, troubleshooting, recovery, security, upgrade, handover
  bundle.manifest   file digests; its digest identifies a release of the bundle
```

The files are plain Compose and configuration that deploy and verify without the ForgeV2 engine; a customer without ForgeV2 receives the same bundle by digest. Images are pinned by digest, never by tag alone. Grafana and tracing are added only for a stated need.

**Approved (ruling 6):** the canonical definitions live here and are consumable without the engineering engine.

**Roots (ruling 7):** each environment records its infrastructure root in its infrastructure record. `/srv/virgil/` is the preferred convention for our internal Linux deployments, subject to verified ownership and capacity. No absolute path is mandated globally. The record also names the host, which must hold the `shared_infrastructure` class.

**Present state:** no Compose file, configuration, lock or bundle digest exists. They are OCIP-17 engineering, which needs OCIP-02 and an approved Work Order; no dispatch is authorised.

**Other platforms:** existing log platforms on a host are outside this programme. Only port, name, volume, network and resource conflicts are checked; their data and configuration are not read, moved or changed.

## Modules

Installed with the root-owned engine, invoked by `forge-commission infra`. Module names equal checklist capabilities (`infra.discover` … `infra.licence`, section I).

| Required operation | Module contract |
| --- | --- |
| Discover | `discover`: read-only, states what it searched |
| Plan | `plan`: pure; exact changes, reversal, plan digest; "reuse" is a plan with no changes |
| Install, configure | `apply`: only an approved plan digest under a current grant; journalled |
| Verify | `verify`: behaviour with negative controls |
| Reuse | `plan` with no changes, confirmed by `verify` |
| Recover | Resume or reverse from the journal |
| Rollback | `rollback`: only resources the record owns |

## Behaviour by observed state

| State | Engine result | Changes allowed |
| --- | --- | --- |
| `absent` | `PROVISION_REQUIRED` with plan | Only under grant |
| `healthy` | `REUSE` | None |
| `unhealthy` | `REPORT` with diagnostics | None |
| `unsupported_version` | `UPGRADE_PROPOSED` | None |
| `drifted` | `REPORT` with differences | None |
| `conflict` (name, port, foreign labels) | `GATE_HELD` | None |
| External platform | Compatibility check, approval reference, then `REUSE` | None to that platform |
| Mandatory capability still missing | `GATE_HELD` | None |

Outcomes are written to the infrastructure record defined by FOUNDRY.

## Delivery-start readiness

`forge-start` runs `infra readiness` for bound projects: read-only, at most 30 seconds, using health endpoints with a read credential that specialists cannot read, plus the age and bundle digest of the current record. It records the result in the ledger and never installs, reconfigures or restarts.

**Limit:** image digests, labels and drift need container-engine inspection, which the PL must not have (it is equivalent to administrative access). Those are verified at commissioning and by an explicit operator verification run; readiness reports their age.

## Who executes installation

A named privileged operator runs `forge-commission infra apply --grant <reference>` outside any PL or specialist session. Verification runs from a different session. The engine checks that the grant names this environment and bundle digest, that the operation is listed and that it is unexpired. It cannot authenticate the approver where logins are shared.

## Candidate component pins

Assessed from vendor documentation and registry data on 2026-11-30. **Nothing was pulled or run; none is approved.**

| Component | Image and tag | Multi-architecture index digest | Licence | Support note |
| --- | --- | --- | --- | --- |
| Graylog server | `graylog/graylog:7.2.2-2` | `sha256:ab6bff1cb38d3aeee5273d71af76a453fcd2884035d417c0b2012551818f21dc` | SSPL-1.0 | 7.2 supported to 2027-10-13 |
| Graylog Data Node | `graylog/graylog-datanode:7.2.2-2` | `sha256:8aef39788a1ce22cb2c221ceaaedc65721ae41cab38464d7c17815f55943b7a6` | SSPL-1.0 | same version as server |
| MongoDB | `mongo:8.0.38-noble` | `sha256:52afee5c058069f3b4c1517eaf65a8326d9f58ce4ef4fd076043b8eab6905112` | SSPL-1.0 | supported by Graylog 7.2; 9.x is not |
| Prometheus (LTS) | `prom/prometheus:v3.13.5` | `sha256:aafa9d694e6a883c02db516d9f6e5b84e14195f49a2a6456a4cca815edda72b9` | Apache-2.0 | long-term support to 2027-07-31 |
| Alertmanager | `prom/alertmanager:v0.35.1` | `sha256:4e3d029e69c7f61dd53a2b31a3dc427a2b81736cffca185c0854075e07969e36` | Apache-2.0 | no end date published |
| OTel Collector core | `otel/opentelemetry-collector:0.166.0` | `sha256:5dfb40297a8da893e4e9b6b98d3ddbdd9082f73611170d6381e355e08b235334` | Apache-2.0 | 0.x, no long-term support |
| Grafana OSS | `grafana/grafana:13.3.2` | `sha256:81556409ba48b2b922e0adb69a2511337d8ba7578f11962eefa6149a2d815101` | AGPL-3.0 | optional |
| Tempo | `grafana/tempo:3.1.1` | `sha256:64e2fbd56d9c2b3412a4b430a58ea59e91a670b1e75f920a0c702213ad145044` | AGPL-3.0 | optional |

Constraints found, each to be resolved or accepted before approval:

- The log platform and its metadata store are source-available under SSPL; customer installation, managed or shared service use and redistribution need legal clearance. Dashboards and tracing are AGPL.
- The vendor documents a two-server Core topology for small or non-critical use; no statement was found that everything on one host is production-supported. Vendor reference sizing is about 40 GB of memory. A smaller single-host stack is a reference installation with undemonstrated capacity.
- Unattended first start exists in source but is not in the official configuration reference; it needs an acceptance test on the exact digests.
- Upstream example Compose files are described as for testing and use floating tags and an unauthenticated metadata store; they are not reused.
- No in-place downgrade was found for the log platform, search index upgrades can be irreversible and the community metadata store has no binary downgrade: rollback means restore.
- The alert manager's reload and profiling endpoints cannot be disabled, so authentication and network restriction are mandatory.
- The pinned metadata store release does not start on some recent Linux kernels; check the kernel before planning.

## Local model access

Directed by the Product Owner and Architect: VIRGIL has persistent access to approved local inference for development, qualification and operation.

| Property | Requirement |
| --- | --- |
| Identity | One dedicated gateway credential per environment, never shared with engineering or an application |
| Scope | Only approved model aliases; chat completion and model listing routes; all other routes and models refused |
| Resource control | Limits on concurrent requests and request rate, sized so that other inference users are not starved |
| Storage | A file readable only by the VIRGIL service identity; never in a repository, image, command line or log |
| Lifetime | No calendar expiry and no recurring manual step. Revocable alone; replaced on incident or change of ownership |
| Proof | Positive call; refused model, route and revoked credential; limit behaviour; absent from logs and process listings |

Local inference remains the default. The gateway owner issues the credential; details are in the restricted record.

## Tests

Isolated disposable Compose projects on the designated host, run by an operator (see [existing facilities](existing-facilities.md)); every automated check with a negative control.

| Case | Expected |
| --- | --- |
| Clean installation | All section I items evidenced |
| Existing healthy installation; second project | No change; no second stack |
| Incompatible version | Upgrade proposal, no change |
| Failed service | Reported; mandatory gate held |
| Port conflict; foreign `virgil-` name | Refused; foreign resource unchanged by digest |
| Configuration drift | Reported |
| Interruption at each step | Resume or rollback; never reported ready |
| Host reboot | Test V1: `NOT RUN` until observed at a planned reboot |
| Resource and platform faults | Component faults within enforced limits; host-level faults are test V3: `NOT RUN` |
| Backup and restore | Marked event and configuration recovered in a disposable instance |
| Upgrade and rollback | Exercised, irreversible steps recorded |
| Exposure | Unauthenticated and off-scope probes rejected locally; off-host probe is test V2 |
| Fresh Orchestrator instance | Commissions from canonical records only |

A change to definitions updates the dependency register, documentation and tests in the same Work Order.
