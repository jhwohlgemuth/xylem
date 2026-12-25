---
okf_version: "0.1"
execution: coordination
---

# Plan dependency network

Checked on 2026-12-22. Arrows are required contracts or gates, not whole-plan serialization. Evidence scope and unresolved blockers are in [the portfolio review](index.md#portfolio-review).

## Delivery paths

```text
SEC-08 -> SEC-09 -> SEC-10 -> SEC-07
SEC-11 -> SEC-07
owner review of advisories without a fix -> SEC-10
native Windows acceptance route -> SEC-07
GPU-06 -> GPU-04 -> GPU-07
GPU-04 + captured rocm-smi query -> GPU-05
Mac runner availability -> BRW-01 -> BRW-02 -> BRW-03
runner administration + maintenance window -> RBK-01 -> RBK-02 -> RBK-03
A/P/O rollout decision + corpus + credentials -> APO-01 -> APO-02
operator demand + cluster + shared storage + image path -> K8S-01 -> K8S-02 onward
SEC-10 -> K8S-02
GPU-04 (plan v16, summary v15) -> K8S-08 (plan v17, summary v16)
```

GPU-03 and SEC-11 have no prerequisite.

## Direct dependency edges

- [Dependency gate and Windows acquisition](refactors/secure-module-acquisition.md) repairs the policy check first, because no lockfile change can pass `make audit` until it accepts the crates.io ACORN pin.
- [GPU telemetry](features/gpu-telemetry.md) allocates the next schema versions in GPU-04.
- [Kubernetes execution](features/kubernetes-workflow-backend.md) starts with operator evidence. Its cross-plan prerequisites are SEC-10, for a passing dependency gate, and GPU-04, for schema versions.
- [Homebrew platform validation](features/homebrew-export.md), the [rootless BuildKit runner](refactors/rootless-buildkit-runner.md), and [A/P/O memory validation](features/memory-aware-scheduling.md) depend only on external gates and their own phases.

## Shared integration boundaries

| Boundary | Phase owners | Coordination rule |
| --- | --- | --- |
| `Cargo.toml`, `Cargo.lock`, `deny.toml`, `security/` policy files | SEC-08/09/10, K8S-02 | One dependency owner at a time. K8S-02 starts from a passing `make audit`. |
| `crates/xylem-lib/src/config/` | GPU-04, K8S-04 | Preserve batching, memory, resume, source nesting, and sandbox opt-in. |
| Plan, journal, run store, reporter, and schemas | GPU-04, GPU-05, K8S-07, K8S-08 | Allocate schema versions serially: GPU-04 first, then K8S-08. |
| `crates/xylem-tui/src/lib.rs` | GPU-03, K8S-08 | One owner at a time. |
| `crates/xylem-cli/src/cli/`, `main.rs`, `commands/run/` | GPU-04, GPU-07, K8S-03/08/09/11/12/13/14 | One CLI owner at a time; preserve exit mapping and dry-run purity. |
| `crates/xylem-cli/tests/workflow.rs` | GPU-06, GPU-04, GPU-07, GPU-05 | Serialized in that order. |
| `.gitlab-ci.yml`, `Makefile`, and release images | SEC-07, RBK-02/03, K8S-15/16/17/18 | Serialize CI and release wiring. |
| `docs/src/architecture.md`, `docs/src/cli-reference.md` | GPU-04, GPU-07, K8S-19 | Serialize shared files. |
| `scripts/homebrew/` | BRW-01/02/03 | Serialized by the plan's own order. |

All phases serialize shared wiki reconciliation.
