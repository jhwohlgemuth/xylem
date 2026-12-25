---
type: Plan
title: "Restore the dependency gate and qualify acquisition on Windows"
description: "Make the dependency audit pass again, fix local OCI paths on Windows, and record native Windows acquisition acceptance."
created: "2026-09-18"
updated: "2026-12-22"
difficulty: medium
impact: critical
package: [xylem-lib, xylem-cli, workspace, xtask]
tags: [security, acquisition, dependencies, os:windows, validation]
status: ready
execution: phased
phase_budget_hours: 5
---

# Goal

Make `make audit` pass on the committed lockfile, then qualify the landed
acquisition contracts on native Windows, preserving the existing verified
cache, transport policy, cancellation, and containment rules.

# Current evidence

Checked on 2026-12-22 at `89d7472`, workspace version 1.0.8. HTTP, Git, OCI,
offline cache, bounded transport, concurrency, and containment are implemented.
Linux amd64/arm64 and macOS acceptance is recorded in the
[platform evidence](../../security/acquisition-platform-evidence.md).

## Dependency gate

- `make audit` runs `cargo xtask audit`. Its first step, `validate_dependencies`
  in `xtask/src/dependency.rs`, requires each ACORN crate to be a Git dependency
  at the `ACORN_REVISION` in `security/dependency-baseline.env`. Commit
  `1cbe673` moved those crates to crates.io 0.8.1, so that check cannot pass.
- The `RUSTSEC-2026-0097` exception expired on 2026-10-28. The gate also fails
  on expired exceptions.
- `cargo audit` reports 24 vulnerabilities in `calamine`, `quinn-proto`,
  `quinn-udp`, `rustls-webpki`, `serde_json`, `url`, `webpki-root-certs`, and
  `zip`. `cargo deny` also rejects the yanked `pin-project-lite` 0.2.16.
- A scratch lockfile with ACORN 0.9.0, refreshed vulnerable packages, and
  `tokio` 1.53.3 has no known vulnerability. Three unmaintained crates remain,
  with no fixed release: `chrono`, `pin-utils`, and `ttf-parser`. The lockfile
  grows from 531 to 533 packages, above the current baseline limit of 531.
- With those versions, the library, CLI, and dashboard need one source change to
  compile: `crates/xylem-lib/src/script/mod.rs` must handle the new
  `Scheme::S3`. Tests, `xtask`, and `tools/memory-spike` were not built with
  ACORN 0.9.0.
- The CI `dependency-security` job is manual and allowed to fail, so none of
  this blocks a pipeline.

## Windows

- `cargo test -p xylem-lib --lib --locked acquisition::tests` ran natively on a
  Windows 11 x86_64 host: 16 passed and 12 failed.
- Six failures are a product defect. Canonical Windows paths start with `\\?\`,
  and `validate_oci_reference` in `crates/xylem-lib/src/acquisition/policy.rs`
  rejects any `oci-layout:` path containing `?`. Local OCI archives therefore
  do not work on Windows.
- The host lacked `oras`, which explains two more failures, and its Docker
  credential helper failed in a third. The last three registry-fixture failures
  are not diagnosed. Rerun with `oras` before treating them as defects.
- [ACORN v0.8.1](https://code.ornl.gov/research-enablement/acorn/-/tags/v0.8.1)
  assumes a Linux runner image for its Docker runner, and ACORN 0.9.0's runner
  provisioning rejects hosts other than Linux and macOS. ACORN does have a native
  Windows shell runner (55645), but its last recorded job could not report its
  final status.
- SEC-06 was accepted from a local macOS host rather than a CI runner. Whether
  SEC-07 may be accepted the same way is an owner decision.

# Project code boundaries

- **Update:** `xtask/src/dependency.rs`, dependency manifests and policy files,
  `crates/xylem-lib/src/acquisition/`, `.gitlab-ci.yml` only for Windows
  qualification wiring, and `security/acquisition-platform-evidence.md`.
- **Create:** native Windows runner registration, only if the owner requires CI
  acceptance.
- **Delete:** the `RUSTSEC-2026-0097` exception, once `rand` is updated.

# Dependencies and ordering

SEC-08 comes first because no lockfile change can pass the gate until the policy
check accepts the crates.io pin. SEC-11 touches only acquisition code and can run
beside it. SEC-07 closes the plan after both paths finish. K8S-02 waits for the
manifest lock.

# Decisions

- Pin ACORN by exact crates.io version, and require the crates.io source in
  `Cargo.lock`, in place of the Git revision.
- Fix vulnerable packages by upgrading them. Add an exception only when no fixed
  release exists, with the owner, review date, and removal condition that the
  dependency policy requires.

# Acceptance criteria

- `make audit` passes on the committed lockfile.
- Windows tests cover HTTP/Git/OCI, offline/cache integrity, concurrent immutable
  publication, cancellation, containment, and permissions where supported.
- The platform evidence records host, runtime, CLI, toolchain, source revision,
  commands, skips, and results. A skipped required case is an open gap.

# Execution phases

## SEC-08 — Accept the crates.io ACORN pin in the policy check

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `xtask/src/dependency.rs`, `security/dependency-baseline.env`, `security/DEPENDENCY_POLICY.md`
- Primary integration lock: dependency policy
- Outcome: The policy check requires the exact crates.io version of every ACORN crate in the manifest and lockfile, and rejects any other source or version.
- Focused validation: `cargo test -p xtask`, including a case that reads the repository's own manifest and lockfile
- Handoff: Record the pin format, prune SEC-08, and mark SEC-09 ready. The gate still fails on advisories until SEC-10.

## SEC-09 — Upgrade ACORN and the vulnerable packages

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: SEC-08
- Exact write set: `Cargo.toml`, `Cargo.lock`, `crates/xylem-lib/src/script/mod.rs`, `crates/xylem-lib/src/script/tests/mod.rs`, `deny.toml`, `security/dependency-baseline.env`, `security/advisory-exceptions.tsv`, `security/DEPENDENCY_POLICY.md`
- Primary integration lock: manifest
- Outcome: The lockfile has no known vulnerability and no yanked package, the `RUSTSEC-2026-0097` exception is gone, and `s3://` module sources stay unsupported.
- Focused validation: `cargo audit`, `cargo deny --locked check`, and `cargo test --workspace --locked`
- Handoff: Record the package counts and any advisory without a fixed release, prune SEC-09, and pass that list to SEC-10. Any other source change needed for ACORN 0.9.0 becomes a separate repair phase.

## SEC-10 — Review advisories without a fixed release

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: SEC-09 and a decision from the exception owner, `@research-enablement`, on each remaining unmaintained crate
- Exact write set: `deny.toml`, `security/advisory-exceptions.tsv`, `security/DEPENDENCY_POLICY.md`
- Primary integration lock: dependency policy
- Outcome: Each remaining advisory has a reviewed exception with a current review date, and the full gate passes.
- Focused validation: `make audit`
- Handoff: Record the passing revision and prune SEC-10.

## SEC-11 — Accept Windows paths for local OCI artifacts

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/acquisition/policy.rs`, `crates/xylem-lib/src/acquisition/tests.rs`
- Primary integration lock: acquisition
- Outcome: Local OCI archives and layouts plan and load from canonical Windows paths, while query and fragment characters stay rejected elsewhere.
- Focused validation: `cargo test -p xylem-lib --lib --locked acquisition::tests` on native Windows with `oras` 1.3.4 installed, and on Linux
- Handoff: Record both results and prune SEC-11. A failure with another cause becomes a new repair phase.

## SEC-07 — Qualify Windows and close the dependency gate

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: SEC-10, SEC-11, and an accepted native Windows route: either an owner decision that a local host run qualifies, or a working native Windows runner
- Exact write set: native Windows host or GitLab Xylem project runner registration, `.gitlab-ci.yml`, `security/acquisition-platform-evidence.md`
- Primary integration lock: acquisition platform matrix
- Outcome: Windows acquisition qualification and the accepted dependency audit have durable evidence.
- Focused validation: native Windows acquisition tests, `cargo tree -e features`, and `make audit`
- Handoff: Preserve platform and audit results outside `.wiki`, then retire this plan and its index, network, and lane entries. Any defect becomes a separate bounded repair phase.

Every phase also owns this plan, `.wiki/refactors/index.md`, `.wiki/index.md`,
`.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.
