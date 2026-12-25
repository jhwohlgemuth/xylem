---
okf_version: "0.1"
execution: coordination
---

# Parallel execution guide

This guide assigns phases to lanes on top of the [plan dependency network](plan-network.md). Start a phase only after confirming its prerequisites, exact write set, primary lock, baseline commit, and focused validation. Disjoint locks are necessary for parallel work; shared files still serialize.

## Work lanes

| Lane | Phases | Runs beside |
| --- | --- | --- |
| Dependency gate | [SEC-08, SEC-09, SEC-10, SEC-07](refactors/secure-module-acquisition.md) | Every other lane, except K8S-02 and CI wiring |
| Windows acquisition | [SEC-11](refactors/secure-module-acquisition.md) | Every other lane |
| GPU telemetry | [GPU-06, GPU-04, GPU-07, GPU-05](features/gpu-telemetry.md) | GPU-03 and every other lane, except Kubernetes phases that share its files |
| GPU dashboard | [GPU-03](features/gpu-telemetry.md) | Everything except K8S-08 |
| Homebrew | [BRW-01, BRW-02, BRW-03](features/homebrew-export.md) | Every other lane |
| BuildKit runner | [RBK-01, RBK-02, RBK-03](refactors/rootless-buildkit-runner.md) | Every other lane, except CI wiring |
| A/P/O measurement | [APO-01, APO-02](features/memory-aware-scheduling.md) | Every other lane |
| Kubernetes runtime | [K8S-01 through K8S-19](features/kubernetes-workflow-backend.md) | Subject to the shared boundaries in the dependency network |

## Ready work

| Phase | Primary lock | Write set |
| --- | --- | --- |
| SEC-08 | dependency policy | `xtask/src/dependency.rs`, `security/` policy files |
| SEC-11 | acquisition | `crates/xylem-lib/src/acquisition/policy.rs`, `crates/xylem-lib/src/acquisition/tests.rs` |
| GPU-06 | CLI tests | `crates/xylem-cli/tests/workflow.rs` |
| GPU-03 | TUI | `crates/xylem-tui/src/` |

These four have disjoint write sets and can run at the same time.

## Conditional starts

| Phase | Primary lock | Start condition |
| --- | --- | --- |
| BRW-01 | tap validation | Mac runner 54626 is available and the formula commit is pinned. |
| RBK-01 | runner security policy | Runner administration and an amd64 host maintenance window are confirmed. |
| APO-01 | A/P/O measurement evidence | Rollout decision, corpus, and credentials are supplied. |
| K8S-01 | Kubernetes deployment assumptions | Operator demand, cluster, storage, and image owner are supplied. |
| SEC-10 | dependency policy | SEC-09 is complete and the exception owner has reviewed the remaining advisories. |
| SEC-07 | acquisition platform matrix | SEC-10 and SEC-11 are complete and a native Windows acceptance route is confirmed. |
| GPU-05 | GPU provider | GPU-04 is complete and a captured `rocm-smi` query is supplied. |

## Start and handoff

- Name one plan and phase, its files or external systems, and its primary lock.
- If a defect crosses the current outcome or lock, stop and add a bounded repair phase.
- At handoff, record the changed files, validation results, and next eligible phase; release the lock and remove the completed phase.
