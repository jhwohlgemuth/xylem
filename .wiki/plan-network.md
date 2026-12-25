---
okf_version: "0.1"
execution: coordination
---

# Plan dependency network

Checked on 2026-12-24. Arrows are required contracts or gates, not whole-plan serialization. Evidence scope and unresolved blockers are in [the portfolio review](index.md#portfolio-review).

## Delivery paths

```text
SEC-08 -> SEC-09 -> SEC-07
SEC-11 -> SEC-07
ACQ-01 -> SEC-07
SEC-09 -> ACQ-02
SEC-09 -> CIG-04
CIG-02 -> CIG-03
RSM-02 -> RSM-03
RSM-01 + owner decision on later modules -> RSM-05
CTR-01 -> CTR-02 -> EXC-02
CTR-03 -> CTR-04
CTR-05 -> CTR-06
ACORN release with a standard input setting -> EXC-04
WIN-01 through WIN-06 + SEC-11 + native Windows runner -> WIN-07
GPU-06 -> WFS-01
native Windows acceptance route -> SEC-07
GPU-06 -> GPU-04 -> GPU-07
GPU-04 + captured rocm-smi query -> GPU-05
Mac runner availability -> BRW-01 -> BRW-02 -> BRW-03
runner administration + maintenance window -> RBK-01 -> RBK-02 -> RBK-03
A/P/O rollout decision + corpus + credentials -> APO-01 -> APO-02
operator demand + cluster + shared storage + image path -> K8S-01 -> K8S-02 onward
SEC-09 -> K8S-02
GPU-04 (plan v16, summary v15) -> K8S-08 (plan v17, summary v16)
```

Phases that do not appear on the right of an arrow have no prerequisite.

## Direct dependency edges

- [Dependency gate and Windows acquisition](refactors/secure-module-acquisition.md) repairs the policy check first, because no lockfile change can pass `make audit` until it accepts the crates.io ACORN pin.
- [Acquisition transport](refactors/acquisition-transport.md) needs SEC-09 only for ACQ-02, because clearing the inherited environment requires ACORN 0.9.0. SEC-07 waits for ACQ-01, so that Windows evidence covers verified Git connections.
- [CI and release gates](refactors/ci-release-gates.md) needs SEC-09 only for CIG-04, which adds a development dependency.
- [Container lifecycle](refactors/container-lifecycle.md) gives run preparation and cleanup one shared path in CTR-02. EXC-02 in [execution isolation](refactors/execution-isolation.md) then changes it.
- [Resume correctness](refactors/resume-correctness.md) changes the recorded identity in RSM-02 and RSM-03, in order.
- [Windows test suite](testing/windows-test-suite.md) adds its CI job last. SEC-11 fixes 12 of its failures.
- [Workflow test split](testing/workflow-suite-split.md) starts after GPU-06 makes that file pass.
- [Nested workflow contracts](refactors/nested-workflow-contracts.md), [run record durability](refactors/run-record-durability.md), [dashboard responsiveness](refactors/dashboard-responsiveness.md), [configuration limits](refactors/configuration-limits.md), and [instructions and documents](refactors/contract-documentation.md) have no prerequisites. Shared files still serialize them.
- [GPU telemetry](features/gpu-telemetry.md) allocates the next schema versions in GPU-04.
- [Kubernetes execution](features/kubernetes-workflow-backend.md) starts with operator evidence. Its cross-plan prerequisites are SEC-09, for a passing dependency gate, and GPU-04, for schema versions.
- [Homebrew platform validation](features/homebrew-export.md), the [rootless BuildKit runner](refactors/rootless-buildkit-runner.md), and [A/P/O memory validation](features/memory-aware-scheduling.md) depend only on external gates and their own phases.

## Shared integration boundaries

| Boundary | Phase owners | Coordination rule |
| --- | --- | --- |
| `Cargo.toml`, `Cargo.lock`, `deny.toml`, `security/` policy files | SEC-08/09, CIG-04, EXC-04, K8S-02 | One dependency owner at a time. K8S-02 starts from a passing `make audit`. |
| `crates/xylem-lib/src/acquisition/`, especially its test file | SEC-11, ACQ-01/02/03/04/05 | One owner at a time. ACQ-01 goes first. |
| `crates/xylem-lib/src/completion.rs` | RSM-01/02/03/04, NST-03 | One owner at a time. |
| `crates/xylem-lib/src/script/mod.rs` | SEC-09, EXC-01, EXC-04, CTR-06, CFG-02, WIN-02/03 | One owner at a time. |
| `crates/xylem-lib/src/workspace/`, `crates/xylem-lib/src/sandbox/` | CTR-01/02/07, EXC-02/03, WIN-06 | Phases that share a file run one at a time. |
| `crates/xylem-lib/src/config/` | SEC-09, RSM-01/02/03/05, NST-01/02/03, EXC-01, CFG-03/04, WIN-02/03/04, GPU-04, K8S-04 | Preserve batching, memory, resume, source nesting, and sandbox opt-in. |
| Plan, journal, run store, reporter, and schemas | JRN-01/02/03/05/06, TUI-02, CFG-02, GPU-04, GPU-05, K8S-07, K8S-08 | Allocate schema versions serially: GPU-04 first, then K8S-08. |
| `crates/xylem-tui/src/lib.rs` | TUI-01/02/03, GPU-03, K8S-08 | One owner at a time. |
| `crates/xylem-cli/src/cli/`, `main.rs`, `commands/run/` | JRN-04, CTR-01/02, EXC-02/03, GPU-04, GPU-07, K8S-03/08/09/11/12/13/14 | One CLI owner at a time; preserve exit mapping and dry-run purity. |
| `crates/xylem-cli/tests/workflow.rs` | GPU-06, GPU-04, GPU-07, GPU-05, NST-02, WIN-03, WFS-01 | The GPU phases run in that order. WFS-01 needs the file to itself. |
| `.gitlab-ci.yml`, `Makefile`, and release images | CIG-01/02/03/05/06/07, WIN-07, SEC-07, RBK-02/03, K8S-15/16/17/18 | Serialize CI and release wiring. |
| `docs/src/architecture.md`, `docs/src/cli-reference.md`, `docs/src/configuration.md`, `MODULE_SPEC.md` | DOC-02, RSM-02/03/05, NST-01/02/03, CFG-03/04, EXC-04, GPU-04, GPU-05, GPU-07, K8S-19 | Serialize shared files. |
| `scripts/homebrew/` | BRW-01/02/03 | Serialized by the plan's own order. |

All phases serialize shared wiki reconciliation.
