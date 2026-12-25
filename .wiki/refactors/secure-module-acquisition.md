---
type: Plan
title: "Restore the dependency gate and qualify acquisition on Windows"
description: "Make the dependency audit pass again, fix local OCI paths on Windows, and record native Windows acquisition acceptance."
created: "2026-09-18"
updated: "2026-12-24"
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

Checked on 2026-12-24 at `5d19f35`, workspace version 1.0.8. HTTP, Git, OCI,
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
- Xylem enables the `std` feature of `acorn-core`, which pulls in a document
  parser (`anydoc`) that Xylem does not use. `calamine`, `zip`, `chrono`, and
  `ttf-parser` arrive only through it.
- A scratch copy with ACORN 0.9.0, `acorn-core` features `alloc` and `digest`,
  and a full `cargo update` has no known vulnerability, no unmaintained crate,
  and no yanked package. The lockfile shrinks from 531 to 458 packages, with 26
  duplicate names. `cargo deny` then reports only that the
  `RUSTSEC-2026-0097` exception no longer matches anything.
- That copy needs two source changes for every workspace target to compile.
  `crates/xylem-lib/src/script/mod.rs` must handle the new `Scheme::S3`. The
  `to_absolute_path` calls there and in `crates/xylem-lib/src/config/mod.rs`
  need a local replacement, because `acorn-core` provides that method only with
  `std`. Its tests were not run, and it was not built with Rust 1.98.0.
- `security/DEPENDENCY_POLICY.md` still quotes baselines of 376 packages and 23
  duplicate names; the enforced limits are 531 and 37.
- `xtask` reads the date by running `date`, so `make audit` on Windows needs a
  Unix-style `date` on `PATH`.
- The CI `dependency-security` job is manual and allowed to fail, so none of
  this blocks a pipeline.

## Windows

- `cargo test -p xylem-lib --lib --locked acquisition::tests` ran natively on a
  Windows 11 x86_64 host on 2026-12-22: 16 passed and 12 failed. On 2026-12-24
  ten failed, and all ten are explained below.
- Six failures are a product defect. Canonical Windows paths start with `\\?\`,
  and `validate_oci_reference` in `crates/xylem-lib/src/acquisition/policy.rs`
  rejects any `oci-layout:` path containing `?`. Local OCI archives therefore
  do not work on Windows.
- Two failures only mean that the host lacks `oras`.
- Two registry failures come from the checkout. The repository has no
  `.gitattributes`, so `core.autocrlf` adds eight bytes to a text blob in
  `examples/oci-local/module/bundle`, which then exceeds its declared size.

## Known transport defects

These affect every platform. The [transport plan](acquisition-transport.md)
repairs them in ACQ-01 and ACQ-03.

- `git_environment` in `crates/xylem-lib/src/acquisition/git.rs` sets
  `GIT_SSL_NO_VERIFY=false`. Git checks only that the variable exists, so HTTPS
  Git fetches skip certificate verification. This was reproduced against a
  self-signed host. Setting `http.sslVerify=true` does not override it; the
  variable must be absent. The commit pin still protects content.
- `crates/xylem-lib/src/acquisition/oci_registry.rs` treats any failing Docker
  credential helper as fatal, including one that has no login for the registry.

## Windows acceptance route

- [ACORN v0.8.1](https://code.ornl.gov/research-enablement/acorn/-/tags/v0.8.1)
  assumes a Linux runner image for its Docker runner, and ACORN 0.9.0's runner
  provisioning rejects hosts other than Linux and macOS. ACORN does have a native
  Windows shell runner (55645), but its last recorded job could not report its
  final status.
- SEC-06 was accepted from a local macOS host rather than a CI runner. Whether
  SEC-07 may be accepted the same way is an owner decision.

# Project code boundaries

- **Update:** `xtask/src/dependency.rs`, dependency manifests and policy files,
  the affected calls in `crates/xylem-lib/src/config/` and `script/`,
  `crates/xylem-lib/src/acquisition/`, `.gitlab-ci.yml` only for Windows
  qualification wiring, and `security/acquisition-platform-evidence.md`.
- **Create:** `.gitattributes`, and native Windows runner registration only if
  the owner requires CI acceptance.
- **Delete:** the `RUSTSEC-2026-0097` exception, once `rand` is updated.

# Dependencies and ordering

SEC-08 comes first because no lockfile change can pass the gate until the policy
check accepts the crates.io pin. SEC-11 touches only acquisition code and can run
beside it. SEC-07 closes the plan after both paths and ACQ-01 finish, so that the
Windows evidence covers verified Git connections. K8S-02 waits for the
manifest lock.

# Decisions

- Pin ACORN by exact crates.io version, and require the crates.io source in
  `Cargo.lock`, in place of the Git revision.
- Drop the `std` feature of `acorn-core` instead of reviewing exceptions for
  crates that only its document parser needs.
- Fix vulnerable packages by upgrading them. Add an exception only when no fixed
  release exists, with the owner, review date, and removal condition that the
  dependency policy requires.

# Acceptance criteria

- `make audit` passes on the committed lockfile.
- Windows tests cover HTTP/Git/OCI, offline/cache integrity, concurrent immutable
  publication, cancellation, containment, and permissions where supported.
- The platform evidence does not claim verified HTTPS for Git until the
  certificate check is restored.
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
- Handoff: Record the pin format, prune SEC-08, and mark SEC-09 ready. The gate still fails on advisories until SEC-09.

## SEC-09 — Upgrade ACORN and the vulnerable packages

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: SEC-08
- Exact write set: `Cargo.toml`, `Cargo.lock`, `crates/xylem-lib/src/config/mod.rs`, `crates/xylem-lib/src/script/mod.rs`, `crates/xylem-lib/src/script/tests/mod.rs`, `deny.toml`, `security/dependency-baseline.env`, `security/advisory-exceptions.tsv`, `security/DEPENDENCY_POLICY.md`
- Primary integration lock: manifest
- Outcome: `make audit` passes with no advisory exception. `acorn-core` is used without `std`, absolute paths resolve as before, the package limits match the smaller lockfile, and `s3://` module sources stay unsupported.
- Focused validation: `make audit`, and `cargo test --workspace --locked` with the minimum supported Rust version
- Handoff: Record the package counts and passing revision, and prune SEC-09. An advisory with no fixed release becomes a separate phase that needs review by the exception owner, `@research-enablement`. Any other source change needed for ACORN 0.9.0 becomes a separate repair phase.

## SEC-11 — Accept Windows paths for local OCI artifacts

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/acquisition/policy.rs`, `crates/xylem-lib/src/acquisition/tests.rs`, `.gitattributes`
- Primary integration lock: acquisition
- Outcome: Local OCI archives and layouts plan and load from canonical Windows paths, while query and fragment characters stay rejected elsewhere. Git checks out the OCI example blobs byte for byte on every platform.
- Focused validation: `cargo test -p xylem-lib --lib --locked acquisition::tests` on native Windows from a fresh checkout with `oras` 1.3.4 installed, and on Linux
- Handoff: Record both results and prune SEC-11. A failure with another cause becomes a new repair phase.

## SEC-07 — Qualify Windows and close the dependency gate

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: SEC-09, SEC-11, ACQ-01, and an accepted native Windows route: either an owner decision that a local host run qualifies, or a working native Windows runner
- Exact write set: native Windows host or GitLab Xylem project runner registration, `.gitlab-ci.yml`, `security/acquisition-platform-evidence.md`
- Primary integration lock: acquisition platform matrix
- Outcome: Windows acquisition qualification and the accepted dependency audit have durable evidence.
- Focused validation: native Windows acquisition tests, `cargo tree -e features`, and `make audit`
- Handoff: Preserve platform and audit results outside `.wiki`, then retire this plan and its index, network, and lane entries. Any defect becomes a separate bounded repair phase.

Every phase also owns this plan, `.wiki/refactors/index.md`, `.wiki/index.md`,
`.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.
