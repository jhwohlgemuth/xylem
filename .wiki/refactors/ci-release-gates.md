---
type: Plan
title: "Make CI and release gates enforce what they check"
description: "Run tests on every relevant change, fail instead of repairing, and publish exactly when the version changes."
created: "2026-12-24"
updated: "2026-12-24"
difficulty: medium
impact: high
package: [workspace, xylem-cli]
tags: [ci, release, testing, linting]
status: ready
execution: phased
phase_budget_hours: 5
---

# Goal

A pipeline that passes means that the committed code passed, and a release job runs only for a new version.

# Current evidence

Checked in source on 2026-12-24 at `5d19f35` unless a line says otherwise.

- The `test` job in `.gitlab-ci.yml` has no merge-request rule. On `main` it runs only for changes to `crates/xylem-cli/`, `crates/xylem-lib/`, `Cargo.toml`, or one script, so TUI-only, `xtask`, and lockfile-only changes skip it. The remote CI template was not read.
- `make test-ci` depends on `make lint`, which runs `cargo fmt` and Clippy with `--fix --allow-dirty`. CI therefore repairs its checkout and tests the repaired tree.
- `scripts/check-process-spawns.sh` ignores a missing `rg` and does not search `crates/xylem-tui`.
- `make test-ci` runs no doctests or rustdoc. A review found no test that compares emitted JSON with `docs/schema/`.
- `upload-binaries` and `publish-release` run on any `Cargo.toml` change, and the upload refuses to replace an existing version. Commit `1cbe673` changed `Cargo.toml` without a version change; its pipeline failed, but the log was not read.
- `make changelog-release` replaces `CHANGELOG.md` with one release. The file now holds only 1.0.7, although 1.0.8 is tagged.
- The checksum files for the standalone binaries name `./bin/xylem-v<version>`, while the published files are `xylem` and `xylem.exe`.

# Project code boundaries

- **Update:** `.gitlab-ci.yml`, `Makefile`, `CHANGELOG.md`, `CONTRIBUTING.md`, and `scripts/check-process-spawns.sh`.
- **Create:** a schema conformance test in `crates/xylem-cli/tests/`.
- **Delete:** none.

# Dependencies and ordering

CIG-03 extends the target that CIG-02 creates. CIG-04 adds a development dependency, so it waits for the dependency gate. The rest have no prerequisite, but phases that edit `.gitlab-ci.yml` or `Makefile` run one at a time, together with SEC-07, WIN-07, and the BuildKit and Kubernetes phases.

# Decisions

- Keep `make lint` as the local command that fixes code, and add a separate check that only reports.
- Trigger release jobs from `CITATION.cff`, which already has to match the workspace version and changes with it.
- Keep a manual default-branch job for a version whose first pipeline failed.

# Acceptance criteria

- Every change to code, tests, lockfile, or build scripts runs the test job, on merge requests too.
- A formatting or lint defect fails the job and changes no file.
- A dependency edit without a version change starts no release job.
- A user can verify each published file with the documented command.

# Execution phases

## CIG-01 — Run tests for every relevant change

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `.gitlab-ci.yml`
- Primary integration lock: CI wiring
- Outcome: The test job runs on merge requests, and on `main` for all workspace crates, `xtask`, tools, examples, generated help, the lockfile, and build scripts.
- Focused validation: GitLab CI lint on the merged configuration, then one merge-request pipeline that changes only `crates/xylem-tui/`
- Handoff: Record the pipeline and prune CIG-01.

## CIG-02 — Fail on format and lint defects

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `Makefile`, `scripts/check-process-spawns.sh`, `CONTRIBUTING.md`
- Primary integration lock: build targets
- Outcome: `make test-ci` checks formatting and denies Clippy warnings without editing files, and the process check fails when `rg` is missing.
- Focused validation: the new target on a clean tree, then with one formatting and one Clippy defect added; `git status` stays unchanged
- Handoff: List any warnings that had to be fixed. If they need changes outside the write set, add a repair phase. Prune CIG-02 and mark CIG-03 ready.

## CIG-03 — Check doctests and rustdoc in CI

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: CIG-02
- Exact write set: `Makefile`, `CONTRIBUTING.md`
- Primary integration lock: build targets
- Outcome: `make test-ci` also runs doctests and builds rustdoc with broken links rejected.
- Focused validation: `make test-ci` on Linux, and once with a broken documentation link
- Handoff: Prune CIG-03.

## CIG-04 — Test emitted JSON against the published schemas

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: SEC-09
- Exact write set: `crates/xylem-cli/tests/schema.rs`, `crates/xylem-cli/Cargo.toml`, `Cargo.toml`, `Cargo.lock`
- Primary integration lock: manifest
- Outcome: A test validates a real dry-run plan and run summary against the current files in `docs/schema/`.
- Focused validation: `cargo test -p xylem-cli --test schema --locked` and `make audit`
- Handoff: Tell the GPU-04 and K8S-08 owners to update this test with each schema version. Prune CIG-04.

## CIG-05 — Release only when the version changes

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `.gitlab-ci.yml`, `CONTRIBUTING.md`
- Primary integration lock: CI wiring
- Outcome: Build, validation, upload, and publish jobs run together for a version change, and a manual job can publish a version whose first pipeline failed.
- Focused validation: GitLab CI lint, plus pipelines for a dependency-only and a version-only change that show the selected jobs
- Handoff: Record both pipelines and prune CIG-05.

## CIG-06 — Keep the full changelog on release

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `Makefile`, `CHANGELOG.md`, `CONTRIBUTING.md`
- Primary integration lock: build targets
- Outcome: `make changelog-release` adds the version being prepared above the existing entries, and the lost history is restored.
- Focused validation: the target on a scratch branch with a test version, comparing the older entries before and after
- Handoff: Prune CIG-06.

## CIG-07 — Name published files in their checksums

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `Makefile`
- Primary integration lock: build targets
- Outcome: Checksum files for the standalone binaries name `xylem` and `xylem.exe`.
- Focused validation: `make release-checksums` with placeholder binaries on Linux and Windows, then `sha256sum --check` beside the renamed files
- Handoff: Prune CIG-07.

Every phase also owns this plan, `.wiki/refactors/index.md`, `.wiki/index.md`, `.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.
