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

The portfolio contains 6 executable plans. There are no Epics or proposed plans.

| Order | Plan | Status | Remaining outcome |
| ---: | --- | --- | --- |
| 1 | [Dependency gate and Windows acquisition](refactors/secure-module-acquisition.md) | ready | Make `make audit` pass again, fix local OCI paths on Windows, and qualify acquisition there. |
| 2 | [GPU telemetry](features/gpu-telemetry.md) | ready | Repair the journal test, chart samples in the TUI, and accept a bounded interval. |
| 3 | [Homebrew platform validation](features/homebrew-export.md) | blocked | Qualify macOS, require both tap jobs, and verify clean consumer installs and upgrades. |
| 4 | [Rootless BuildKit runner](refactors/rootless-buildkit-runner.md) | blocked | Provision a dedicated runner, validate builds, and restore publication. |
| 5 | [A/P/O memory validation](features/memory-aware-scheduling.md) | blocked | Run the credentialed A/P/O holdout before enabling concurrent admission. |
| 6 | [Kubernetes execution backend](features/kubernetes-workflow-backend.md) | blocked | Qualify operator gates, then deliver the Job-based execution backend. |

## Portfolio review

Last full review: **2026-12-22** at commit `89d7472` (workspace version 1.0.8). The next one is due in January 2027.

### Top 10 priorities

| Rank | Plan | Next phase | Primary lock |
| ---: | --- | --- | --- |
| **1** | [Dependency gate and Windows acquisition](refactors/secure-module-acquisition.md) | SEC-08 (ready), SEC-11 (ready) | dependency policy; acquisition |
| **2** | [GPU telemetry](features/gpu-telemetry.md) | GPU-06 (ready), GPU-03 (ready) | CLI tests; TUI |
| **3** | [Homebrew platform validation](features/homebrew-export.md) | BRW-01 (blocked: Mac runner availability) | tap validation |
| 4 | [Rootless BuildKit runner](refactors/rootless-buildkit-runner.md) | RBK-01 (blocked: runner administration and maintenance window) | runner security policy |
| 5 | [A/P/O memory validation](features/memory-aware-scheduling.md) | APO-01 (blocked: rollout decision, corpus, credentials) | A/P/O measurement evidence |
| 6 | [Kubernetes execution backend](features/kubernetes-workflow-backend.md) | K8S-01 (blocked: cluster, shared storage, deployment owner) | Kubernetes deployment assumptions |

Ranks follow impact and readiness. On 2026-12-22 the dependency gate moved from fourth to first because its new repair phases are critical and ready; no owner priority is recorded.

### Evidence scope

- **Repository:** code, tests, manifests, schemas, CI configuration, and Git history at `89d7472`.
- **Linux amd64, Rust 1.98.0, container:** the workspace builds; format and Clippy exit successfully. The library suite passed 369 tests and failed 13 that need `oras` or `ssh-keygen`, which the image lacks. The CLI workflow suite passed 56 and failed one, which GPU-06 repairs. The other CLI, TUI, and `xtask` suites passed.
- **Windows 11 x86_64:** 16 acquisition tests passed and 12 failed natively; causes are in the [acquisition plan](refactors/secure-module-acquisition.md).
- **Dependencies:** `cargo audit`, `cargo deny`, and `cargo shear` ran against the current lockfile.
- **GitLab:** only the Xylem pipeline list and the tap's pipeline, merge request, and commit lists were read before the service began returning HTTP 403 for this network. Job logs, runner state, and [work item #13](https://code.ornl.gov/research-enablement/xylem/-/work_items/13) were not checked.

### Unresolved blockers

- Pipelines for `1cbe673` and `89d7472` failed on `main`. The logs are needed to confirm the causes.
- Homebrew needs a confirmed Mac runner and tap maintenance access.
- BuildKit needs runner administration and a maintenance window.
- A/P/O needs a rollout decision, the pinned corpus, and Earthdata credentials.
- Kubernetes needs an operator-owned cluster, shared storage, and an image path.
- SEC-10 needs the exception owner's review of advisories that have no fixed release.
- Windows acceptance needs a decision on whether a local host run qualifies.

## Planning gaps

Roadmap milestones and deferred ideas, such as process guards or another sandbox provider, are not schedulable. Record one as a `proposed` plan, or as a plan whose phases pass the phase test, before starting it.

## Adding and maintaining plans

Follow the [planning skill](../.agents/skills/planning/SKILL.md). It owns the front matter, status, phase, pruning, and review rules, and its `validate_wiki.py` checks them. When a plan changes, update its section index, this page, the [dependency network](plan-network.md), and the [parallel guide](parallel-execution.md) in the same change.
