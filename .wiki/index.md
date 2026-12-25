---
okf_version: "0.1"
execution: coordination
---

# Xylem Planning Wiki

This directory is the authoritative home for Xylem implementation plans. It holds remaining work only; completed work is recorded in code, tests, documentation, and Git history.

## Contents

- [Plan dependency network](plan-network.md) - Prerequisites between phases and shared integration boundaries.
- [Parallel execution guide](parallel-execution.md) - Work lanes, integration locks, and start conditions.
- [Feature plans](features/index.md) - User-facing behavior.
- [Refactor plans](refactors/index.md) - Correctness, security, maintainability, and delivery work.
- [Migration plans](migrations/index.md) - Dependency and format migrations.
- [Testing plans](testing/index.md) - Unit, integration, and CLI coverage.

## Executable plans

The portfolio contains 18 executable plans. There are no Epics or proposed plans.

| Order | Plan | Status | Remaining outcome |
| ---: | --- | --- | --- |
| 1 | [Dependency gate and Windows acquisition](refactors/secure-module-acquisition.md) | ready | Make `make audit` pass again, fix local OCI paths on Windows, and qualify acquisition there. |
| 2 | [Acquisition transport](refactors/acquisition-transport.md) | ready | Restore Git certificate checks, isolate Git, and repair OCI logins, signed redirects, and the cache lock. |
| 3 | [CI and release gates](refactors/ci-release-gates.md) | ready | Test every relevant change, fail instead of repairing, and publish only new versions. |
| 4 | [Resume correctness](refactors/resume-correctness.md) | ready | Skip only modules whose recorded work is complete and current. |
| 5 | [Nested workflow contracts](refactors/nested-workflow-contracts.md) | ready | Keep nested output, reject an ignored sandbox request, and allow reuse. |
| 6 | [Run record durability](refactors/run-record-durability.md) | ready | Keep journals, logs, outcomes, and samples correct and cheap to write. |
| 7 | [Execution isolation](refactors/execution-isolation.md) | ready | Stop setup on request, separate users, and release input folders early. |
| 8 | [Container lifecycle](refactors/container-lifecycle.md) | ready | Clean up every created container and end container work on timeout. |
| 9 | [GPU telemetry](features/gpu-telemetry.md) | ready | Repair the journal test, chart samples in the TUI, and accept a bounded interval. |
| 10 | [Windows test suite](testing/windows-test-suite.md) | ready | Fix the Windows defects behind 38 failures and two hangs, then test in CI. |
| 11 | [Instructions and documents](refactors/contract-documentation.md) | ready | Repair `AGENTS.md` and documents that contradict the code. |
| 12 | [Dashboard responsiveness](refactors/dashboard-responsiveness.md) | ready | Show the newest samples, read only what changed, and survive a panic. |
| 13 | [Configuration limits](refactors/configuration-limits.md) | ready | Close the CEL cost gap, plan in linear time, and reject ambiguous configuration. |
| 14 | [Workflow test split](testing/workflow-suite-split.md) | planned | Divide the CLI workflow test file by feature. |
| 15 | [Homebrew platform validation](features/homebrew-export.md) | blocked | Qualify macOS, require both tap jobs, and verify clean consumer installs and upgrades. |
| 16 | [Rootless BuildKit runner](refactors/rootless-buildkit-runner.md) | blocked | Provision a dedicated runner, validate builds, and restore publication. |
| 17 | [A/P/O memory validation](features/memory-aware-scheduling.md) | blocked | Run the credentialed A/P/O holdout before enabling concurrent admission. |
| 18 | [Kubernetes execution backend](features/kubernetes-workflow-backend.md) | blocked | Qualify operator gates, then deliver the Job-based execution backend. |
## Portfolio review

Last full review: **2026-12-24** at commit `5d19f35` (workspace version 1.0.8). The next one is due in January 2027.

### Top 10 priorities

| Rank | Plan | Next phase | Primary lock |
| ---: | --- | --- | --- |
| **1** | [Dependency gate and Windows acquisition](refactors/secure-module-acquisition.md) | SEC-08 (ready), SEC-11 (ready) | dependency policy; acquisition |
| **2** | [Acquisition transport](refactors/acquisition-transport.md) | ACQ-01 (ready) | acquisition |
| **3** | [CI and release gates](refactors/ci-release-gates.md) | CIG-01 (ready), CIG-02 (ready) | CI wiring; build targets |
| 4 | [Resume correctness](refactors/resume-correctness.md) | RSM-01 (ready) | configuration |
| 5 | [Nested workflow contracts](refactors/nested-workflow-contracts.md) | NST-01 (ready) | configuration |
| 6 | [Run record durability](refactors/run-record-durability.md) | JRN-01 (ready), JRN-02 (ready) | journal; run store |
| 7 | [Execution isolation](refactors/execution-isolation.md) | EXC-01 (ready), EXC-03 (ready) | configuration; workspace |
| 8 | [Container lifecycle](refactors/container-lifecycle.md) | CTR-01 (ready), CTR-03 (ready) | sandbox lifecycle; container runtime |
| 9 | [GPU telemetry](features/gpu-telemetry.md) | GPU-06 (ready), GPU-03 (ready) | CLI tests; TUI |
| 10 | [Windows test suite](testing/windows-test-suite.md) | WIN-01 (ready), WIN-02 (ready) | export; configuration |

Ranks follow impact and readiness. On 2026-12-24 the owner asked to save all code review suggestions as plans. The twelve new plans rank by impact and then difficulty. Plans that wait only on external gates moved below them. No owner priority is recorded.
### Evidence scope

- **Repository:** code, tests, manifests, schemas, CI configuration, and Git history at `5d19f35`, which changed no Rust code after `89d7472`.
- **Linux amd64, Rust 1.98.0, container, 2026-12-22:** the workspace builds; format and Clippy exit successfully. The library suite passed 369 tests and failed 13 that need `oras` or `ssh-keygen`, which the image lacks. The CLI workflow suite passed 56 and failed one, which GPU-06 repairs. The other CLI, TUI, and `xtask` suites passed.
- **Windows 11 x86_64, Rust 1.99.0:** format passes and Clippy reports no errors. Of 421 tests, 381 passed, 38 failed, and two hung until stopped. The ten acquisition failures are explained in the [acquisition plan](refactors/secure-module-acquisition.md). The [Windows test plan](testing/windows-test-suite.md) covers the rest.
- **Dependencies:** `cargo audit` and `cargo deny` fail on the current lockfile. Both were also run on the scratch upgrade described in the acquisition plan. `cargo shear` last ran on 2026-12-22.
- **GitLab, 2026-12-22:** only the Xylem pipeline list and the tap's pipeline, merge request, and commit lists were read before the service began returning HTTP 403 for this network. Job logs, runner state, and [work item #13](https://code.ornl.gov/research-enablement/xylem/-/work_items/13) were not checked.

### Unresolved blockers

- Pipelines for `1cbe673` and `89d7472` failed on `main`. The logs are needed to confirm the causes.
- Homebrew needs a confirmed Mac runner and tap maintenance access.
- BuildKit needs runner administration and a maintenance window.
- A/P/O needs a rollout decision, the pinned corpus, and Earthdata credentials.
- Kubernetes needs an operator-owned cluster, shared storage, and an image path.
- Windows acceptance needs a decision on whether a local host run qualifies. WIN-07 needs a working native Windows runner.
- RSM-05 needs a decision on whether a rerun module makes later modules run again.
- EXC-04 needs an ACORN release that can set standard input for child processes.

## Planning gaps

Roadmap milestones and deferred ideas, such as process guards or another sandbox provider, are not schedulable. Record one as a `proposed` plan, or as a plan whose phases pass the phase test, before starting it.

## Adding and maintaining plans

Follow the [planning skill](../.agents/skills/planning/SKILL.md). It owns the front matter, status, phase, pruning, and review rules, and its `validate_wiki.py` checks them. When a plan changes, update its section index, this page, the [dependency network](plan-network.md), and the [parallel guide](parallel-execution.md) in the same change.
