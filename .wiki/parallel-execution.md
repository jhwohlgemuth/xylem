---
okf_version: "0.1"
execution: coordination
---

# Parallel execution guide

This guide assigns phases to lanes on top of the [plan dependency network](plan-network.md). Start a phase only after confirming its prerequisites, exact write set, primary lock, baseline commit, and focused validation. Disjoint locks are necessary for parallel work; shared files still serialize.

## Work lanes

| Lane | Phases | Runs beside |
| --- | --- | --- |
| Dependency gate | [SEC-08, SEC-09, SEC-07](refactors/secure-module-acquisition.md) | Every other lane, except K8S-02, CI wiring, and SEC-09 beside GPU-04 or K8S-04, which also edit configuration code |
| Acquisition transport | [ACQ-01 through ACQ-05](refactors/acquisition-transport.md) | Every other lane, except Windows acquisition |
| CI and release | [CIG-01 through CIG-07](refactors/ci-release-gates.md) | Every other lane, except CI wiring; CIG-04 also needs the manifest |
| Resume and nesting | [RSM-01 through RSM-05](refactors/resume-correctness.md), [NST-01, NST-02, NST-03](refactors/nested-workflow-contracts.md), [CFG-01 through CFG-04](refactors/configuration-limits.md) | Lanes that do not edit configuration code |
| Run records | [JRN-01 through JRN-06](refactors/run-record-durability.md) | Every other lane, except TUI-02, CTR-01, and schema phases |
| Execution and containers | [EXC-01 through EXC-04](refactors/execution-isolation.md), [CTR-01 through CTR-07](refactors/container-lifecycle.md) | Subject to the shared boundaries in the dependency network |
| Dashboard | [TUI-01, TUI-02, TUI-03](refactors/dashboard-responsiveness.md) | Everything except GPU-03, K8S-08, and run store phases |
| Windows tests | [WIN-01 through WIN-07](testing/windows-test-suite.md) | Subject to the shared boundaries in the dependency network |
| CLI test layout | [WFS-01](testing/workflow-suite-split.md) | Lanes that do not edit the CLI workflow tests |
| Documents | [DOC-01, DOC-02](refactors/contract-documentation.md) | Every other lane, except phases that edit the same documents |
| Windows acquisition | [SEC-11](refactors/secure-module-acquisition.md) | Every other lane, except acquisition transport |
| GPU telemetry | [GPU-06, GPU-04, GPU-07, GPU-05](features/gpu-telemetry.md) | GPU-03 and every other lane, except Kubernetes phases that share its files |
| GPU dashboard | [GPU-03](features/gpu-telemetry.md) | Everything except K8S-08 and the dashboard lane |
| Homebrew | [BRW-01, BRW-02, BRW-03](features/homebrew-export.md) | Every other lane |
| BuildKit runner | [RBK-01, RBK-02, RBK-03](refactors/rootless-buildkit-runner.md) | Every other lane, except CI wiring |
| A/P/O measurement | [APO-01, APO-02](features/memory-aware-scheduling.md) | Every other lane |
| Kubernetes runtime | [K8S-01 through K8S-19](features/kubernetes-workflow-backend.md) | Subject to the shared boundaries in the dependency network |

## Ready work

Phases on different rows of the first column can run at the same time, except where the last column says otherwise. Phases on one row run one at a time, in any order unless their plan gives one. The exact write sets are in the plans.

| Primary lock | Ready phases | Also avoid |
| --- | --- | --- |
| Dependency policy | SEC-08 | |
| Acquisition | ACQ-01, then ACQ-03, ACQ-04, ACQ-05, SEC-11 | |
| Configuration | RSM-01, NST-01, EXC-01, RSM-02, RSM-04, NST-02, NST-03, WIN-02, WIN-03, WIN-04, CFG-03, CFG-04 | CFG-02 beside EXC-01, WIN-02, or WIN-03; GPU-06 beside NST-02 or WIN-03; DOC-02 beside phases that edit its documents |
| CI wiring | CIG-01, CIG-05 | CIG-06 or CIG-02 beside CIG-05, which share `CONTRIBUTING.md` |
| Build targets | CIG-02, CIG-06, CIG-07 | |
| Journal | JRN-01, JRN-03 | |
| Run store and telemetry | JRN-02, JRN-05, JRN-06 | TUI-02 |
| Run outcome | JRN-04 | CTR-01, which shares the CLI run execution file |
| Workspace | EXC-03 | |
| Sandbox lifecycle | CTR-01 | WIN-06, which shares the sandbox tests |
| Container runtime | CTR-03, CTR-05 | |
| Sandbox provider | CTR-07 | |
| CLI tests | GPU-06 | |
| TUI | TUI-01, TUI-02, TUI-03, GPU-03 | |
| Export | WIN-01 | |
| CLI help tests | WIN-05 | |
| Sandbox policy | WIN-06 | |
| Selection engine | CFG-01 | |
| Planning | CFG-02 | |
| Agent instructions | DOC-01 | |
| Documentation | DOC-02 | |
## Conditional starts

| Phase | Primary lock | Start condition |
| --- | --- | --- |
| BRW-01 | tap validation | Mac runner 54626 is available and the formula commit is pinned. |
| RBK-01 | runner security policy | Runner administration and an amd64 host maintenance window are confirmed. |
| APO-01 | A/P/O measurement evidence | Rollout decision, corpus, and credentials are supplied. |
| K8S-01 | Kubernetes deployment assumptions | Operator demand, cluster, storage, and image owner are supplied. |
| SEC-07 | acquisition platform matrix | SEC-09, SEC-11, and ACQ-01 are complete and a native Windows acceptance route is confirmed. |
| RSM-05 | configuration | RSM-01 is complete and the owner has decided how a rerun affects later modules. |
| EXC-04 | manifest | An ACORN release can set standard input for child processes. |
| WIN-07 | CI wiring | WIN-01 through WIN-06 and SEC-11 are complete and a native Windows runner works. |
| GPU-05 | GPU provider | GPU-04 is complete and a captured `rocm-smi` query is supplied. |

## Start and handoff

- Name one plan and phase, its files or external systems, and its primary lock.
- If a defect crosses the current outcome or lock, stop and add a bounded repair phase.
- At handoff, record the changed files, validation results, and next eligible phase; release the lock and remove the completed phase.
