---
okf_version: "0.1"
execution: coordination
---

# Plan dependency network

Rechecked on 2026-12-06 for the portfolio compliance and currency pass; the
prior recheck was 2026-11-16 after configuration-expansion qualification and
plan retirement. Arrows denote a
required contract or gate, not whole-plan serialization. Execution-plan v15,
run-summary v14, immutable contexts, cancellation, verified acquisition,
owned workspaces, sandbox providers, memory admission, and run storage are
accepted baselines. External evidence scope and remaining uncertainty are in
[the root review](index.md#portfolio-review).

## Delivery paths

```text
execution-plan v15 + run-summary v14 + immutable contexts -> K8S-03 onward
operator demand + cluster/PVC/image path -> K8S-01 -> K8S-02 onward
assigned Mac runner -> successful macOS job BRW-01 -> BRW-02 -> BRW-03
A/P/O rollout + corpus + credentials -> APO-01 -> APO-02
runner administration + narrow seccomp profile -> RBK-01 -> RBK-02 -> RBK-03
journal record timestamps -> GPU-02 -> GPU-03
gpu example present -> GPU-01
GPU-01 + GPU-02, and K8S-08 not in progress -> GPU-04 -> GPU-05
```

SEC-07 remains blocked on native Windows runner support and a Windows host.
ACORN v0.8.1, now pinned from crates.io, still assumes the POSIX socket for its
local Docker runner and a Linux runner image. The completed environment phases
are not queued dependencies of Kubernetes worker/schema work.

## Direct dependency edges

- [Secure module acquisition](refactors/secure-module-acquisition.md) owns
  only remaining Windows qualification and audit; accepted platform evidence
  remains in `security/acquisition-platform-evidence.md`.
- [Kubernetes workflow execution](features/kubernetes-workflow-backend.md)
  begins with operator demand and storage qualification; executable runtime
  phases preserve the already-landed immutable context and v15/v14 contracts.
- [A/P/O memory validation](features/memory-aware-scheduling.md) has no runtime
  implementation dependency and waits for a rollout decision and credentials.
- [Homebrew platform validation](features/homebrew-export.md) has an assigned
  online Mac runner; BRW-01 qualifies the published v1.0.8 formula, BRW-02
  requires both jobs, and BRW-03 verifies clean consumers. Release MR !6 is merged.
- [Rootless BuildKit runner](refactors/rootless-buildkit-runner.md) owns the
  dedicated runner security boundary and phased re-enablement of four
  temporarily skipped sandbox image jobs.
- [GPU telemetry follow-ups](features/gpu-telemetry.md) has implemented the
  GPU-02 chartable sample projection and GPU-01 example proof, both awaiting
  focused validation on a non-Windows build host with resolved dependencies.
  GPU-02 does not allocate a schema version. GPU-03 and GPU-04 wait for their
  prerequisite phases to be accepted. GPU-05 stays blocked on a captured
  `rocm-smi` fixture.

## Shared integration boundaries

| Boundary | Phase owners | Coordination rule |
|---|---|---|
| Manifests and `Cargo.lock` | K8S-02 | One dependency owner at a time; inspect feature tree and audit the accepted lockfile. |
| `crates/xylem-lib/src/config/` | K8S-04 | One configuration owner at a time; preserve batching, memory, resume, source nesting, and sandbox opt-in. |
| `crates/xylem-lib/src/execution.rs` and `commands/run/dispatch.rs` | K8S-03 | Preserve ordered fixed and memory-aware admission. |
| Plan, journal, run store, projection, telemetry, reporter, and TUI | K8S-08, GPU-02, GPU-04 | Allocate schema revisions serially. GPU-02 may export current v14 records. GPU-04 owns the v16/v15 interval contract and must not run beside K8S-08. |
| CLI roots and `commands/run/` | K8S-03/09/10/11/14 | One CLI integration owner at a time; preserve exit mapping and dry-run purity. |
| Delivery files and release images | SEC-07, RBK-02/03, BRW-02, K8S-15/16/17/18 | Serialize CI/release wiring; RBK-01 owns only the dedicated external runner. |
| User documentation and examples | BRW-01/02/03, K8S-19, GPU-02, GPU-04 | Serialize shared files. GPU-04 and K8S-19 both write `docs/src/architecture.md` and `docs/src/cli-reference.md`. |

All phases serialize shared wiki reconciliation.

## Handoff checklist

Before a phase starts, record its exact write set, primary lock, baseline
commit, external prerequisites, and focused validation. At handoff, record
changed files, public/schema changes, validation outcomes, and the next
eligible phase. Remove completed phases and retire plans with no work left.
