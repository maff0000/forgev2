# Existing facilities, tests that need more, and capacity

**Status: PROPOSAL.** Follows the Product Owner and Architect infrastructure simplification of 30 November 2026: no disposable virtual machine is a programme prerequisite. The third Architect ruling of that date approves component fault testing without one and accepts the engineering, disposable-stack and parallel-lane thresholds below.

## What the designated development host can prove with existing facilities

Container runs are performed by an operator: the engine socket is equivalent to administrative access, so specialists and the development identity do not receive it.

| Proof (earlier plan) | Existing facility | Covers |
| --- | --- | --- |
| Offline locked producer install (OCIP-03, was a virtual machine) | Container with no network, non-root, no capabilities | The whole proof |
| Builder isolation negative controls (OCIP-04) | Dedicated unprivileged identity and `bubblewrap` on the host kernel | The whole proof for this operating system |
| Specialist sandbox boundary (#5) | `forgev2-pl` on the host | The whole proof |
| Engine lifecycle, external merge, interruption (OCIP-05) | Disposable repositories | The whole proof |
| Stack first start, ingestion, metrics, alert, rejected unauthenticated access, restart persistence, idempotency, drift, port and name conflicts, interruption, backup and restore into empty volumes, upgrade and rollback (OCIP-17, 18; was a virtual machine) | A separate Compose project with its own network and volumes, ports bound to loopback, run from the bundle alone in a mount namespace that hides the installed engine | All of these |
| Fresh commissioning from records (OCIP-16, was a clean virtual machine) | Disposable base operating system container and a fresh unprivileged account | Package, file, identity and record steps |
| Scheduled reconciliation timer | Static unit verification and a transient unit on the host under grant | Execution, limits, interruption |

Fault injection runs only inside the disposable project, never against shared or running services, and only within enforced limits: a memory limit with the swap limit equal to it, processor and process-count limits, and disk-full only on a size-capped file system created for the test. Each limit is shown to hold by a negative control before the fault is injected; a fault whose limit cannot be enforced is `NOT RUN`. **Approved (third ruling §8)** for component-level fault testing: bounded disposable Compose projects, separate networks and volumes, restricted published ports, enforced processor, memory, process and storage limits, and independently verified fault containment. Container tests are not evidence for host-level faults, external exposure or reboot recovery, which stay `NOT RUN` until independently demonstrated.

## Tests that existing facilities cannot prove

| Test | Why they are insufficient | Minimum solution | Until then |
| --- | --- | --- | --- |
| V1: installed services and the timer return after a **host reboot** | Containers do not boot; rebooting the development host would interrupt unrelated work | Observe at the next planned maintenance reboot of the reference host. No new infrastructure. A virtual machine only if proof is required earlier | `NOT RUN`; blocks only the claim of reboot recovery |
| V2: exposure probed **from outside the host** | A container on the same host does not cross the host's external interface | A second machine that the host record gives the testing class, used read-only. No virtual machine | Listening-socket inspection and a separate-network probe, labelled as local only; off-host `NOT RUN` |
| V3: **host-level** faults: host memory or swap exhaustion, host file system full, storage saturation, kernel or container engine failure or restart | The disposable project shares the host's kernel, storage and engine, so these cannot be injected without affecting unrelated work | A dedicated disposable machine or virtual machine, requested only if an acceptance criterion requires one of these faults | `NOT RUN`; no claim about behaviour under them |

None of the three holds unrelated engineering. No other test identified so far needs more than existing facilities. If operator-run stack tests prove too slow for iteration, a rootless container engine for a testing identity or a virtual machine would be proposed with the observed cost; neither is requested.

## Capacity thresholds

Checked immediately before the activity and recorded. A failed check is `BLOCKED`; work is not moved to another host.

| Activity | Available memory | Memory pressure, `full avg300` | Free space / inodes used | Other |
| --- | --- | --- | --- | --- |
| Engineering Work Order | at least 8 GiB | below 1.0 | 20 GiB / below 90 % | |
| Disposable shared-stack test | at least 32 GiB | below 1.0 | 100 GiB / below 80 % | Five-minute load below 0.75 of processor count |
| Both lanes concurrently | at least 40 GiB | below 1.0 | 120 GiB / below 80 % | Same load limit |
| Persistent reference installation | Current evidence and representative stack measurements, with an appropriate reserve set in the installation package | Assessed | Sized from the installation package, with reserve | Assessment of swap activity and memory pressure; operator decision |

The first three rows are **accepted initial conservative limits (third ruling §9)**. The same ruling removes the earlier requirement for repeated measurements before a persistent installation; full swap alone is not a failure.

Stop a running disposable stack, only its own containers, if available memory falls below 8 GiB or `full avg60` exceeds 5.0. Exhausted swap alone is not a stop condition; sustained swap-in is investigated. The stack figures assume limits of about 16 GiB, **a configured intention that nothing has measured**. Dated host measurements are in the restricted record and are snapshots, not verification of future capacity.
