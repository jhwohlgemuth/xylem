---
type: Plan
title: "Pass the test suite on Windows"
description: "Fix the Windows defects behind the failing tests, then keep the suite passing in CI."
created: "2026-12-24"
updated: "2026-12-24"
difficulty: medium
impact: medium
package: [xylem-lib, xylem-cli]
tags: [testing, os:windows, export, containers]
status: ready
execution: phased
phase_budget_hours: 5
---

# Goal

The full test suite passes on native Windows and stays that way.

# Current evidence

Checked in source on 2026-12-24 at `5d19f35` unless a line says otherwise.

- On 2026-12-24, on Windows 11 x86_64 with Rust 1.99.0, 381 of 421 tests passed, 38 failed, and two hung. A second run of those 40 gave the same result.
- Sixteen of the failures belong to the [acquisition plan](../refactors/secure-module-acquisition.md): ten acquisition tests, and six configuration and sandbox tests that load a local OCI archive.
- Three failures are `export --gitlab`. `commands/export.rs` compares a canonical `\\?\` path with a plain current directory, so the command always fails on Windows. The code then writes native separators into the pipeline file.
- `config/validation.rs` checks container mount targets with host path rules. On Windows it rejects valid targets such as `/work`, which also fails the example-configuration test.
- The two hung tests, and the remote-binary test, put `127.0.0.1:<port>` in a folder name, which Windows does not allow. The hang fits a test server that waits for a request that is never sent; that link is an inference.
- `test_generated_help_is_current` compares help text with files that Git checked out with Windows line endings, and with `xylem` where Windows prints `xylem.exe`.
- Three CLI tests report that a module URI is not a supported kind, and a fourth exits with a configuration error instead of a spawn error. Three nested-workflow tests fail on Windows paths. Five sandbox tests fail while preparing artifacts or validating a policy. These causes are not diagnosed.

# Project code boundaries

- **Update:** `crates/xylem-cli/src/commands/export.rs`, `crates/xylem-lib/src/config/validation.rs`, `crates/xylem-lib/src/script/mod.rs`, `crates/xylem-lib/src/sandbox/`, the affected tests, and `.gitlab-ci.yml`.
- **Create:** a native Windows test job.
- **Delete:** none.

# Dependencies and ordering

WIN-01 through WIN-06 are independent, although WIN-02, WIN-03, and WIN-04 share configuration tests and run one at a time. WIN-07 needs all of them, SEC-11, and a runner.

# Decisions

- Fix product defects in the product and fixture defects in the test. Do not skip a failing test to make the suite pass.
- Container paths follow Linux rules on every host.
- Text files compared in tests ignore the line ending of the checkout.

# Acceptance criteria

- The full suite passes on native Windows with no hang.
- `export --gitlab` works on Windows and writes paths that a Linux runner can use.
- A Windows CI job runs the suite.

# Execution phases

## WIN-01 — Export GitLab pipelines on Windows

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-cli/src/commands/export.rs`, `crates/xylem-cli/tests/export.rs`
- Primary integration lock: export
- Outcome: Export accepts a workflow inside the current directory on Windows and writes forward slashes in every path.
- Focused validation: `cargo test -p xylem-cli --test export --locked` on Windows and Linux, with a workflow in a subfolder
- Handoff: Prune WIN-01.

## WIN-02 — Check mount targets with container path rules

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/config/validation.rs`, `crates/xylem-lib/src/script/mod.rs`, `crates/xylem-lib/src/config/tests/mod.rs`, `crates/xylem-lib/src/script/tests/mod.rs`
- Primary integration lock: configuration
- Outcome: Absolute Linux mount targets are valid on every host, and relative or root targets stay invalid.
- Focused validation: the managed-container, mount, and example-configuration tests on Windows and Linux
- Handoff: Prune WIN-02.

## WIN-03 — Load modules from Windows paths

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/script/mod.rs`, `crates/xylem-lib/src/config/tests/mod.rs`, `crates/xylem-cli/tests/workflow.rs`
- Primary integration lock: configuration
- Outcome: File URIs with Windows paths load at the root and in nested workflows, and a missing command reports a spawn error.
- Focused validation: the four CLI and three nested-workflow tests on Windows, and both suites on Linux
- Handoff: Record the diagnosed causes. A cause outside the write set becomes a repair phase. Prune WIN-03.

## WIN-04 — Use valid folder names in network tests

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/config/tests/mod.rs`
- Primary integration lock: configuration tests
- Outcome: Fixture folders contain no colon, and a test server stops waiting after a limit.
- Focused validation: the two hung tests, the remote-binary test, and the remote dry-run test on Windows
- Handoff: Prune WIN-04.

## WIN-05 — Compare help text on every platform

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-cli/tests/help.rs`
- Primary integration lock: CLI help tests
- Outcome: The help comparison ignores checkout line endings and the executable suffix.
- Focused validation: `cargo test -p xylem-cli --test help --locked` on Windows and Linux
- Handoff: Prune WIN-05.

## WIN-06 — Prepare sandbox artifacts on Windows

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/sandbox/mod.rs`, `crates/xylem-lib/src/sandbox/artifact.rs`, `crates/xylem-lib/src/sandbox/tests/mod.rs`
- Primary integration lock: sandbox policy
- Outcome: Artifact staging and managed run roots work with Windows paths.
- Focused validation: the five sandbox tests on Windows, and `sandbox::tests` on Linux
- Handoff: Record the diagnosed causes. A cause outside the write set becomes a repair phase. Prune WIN-06.

## WIN-07 — Run the suite in Windows CI

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: WIN-01, WIN-02, WIN-03, WIN-04, WIN-05, WIN-06, SEC-11, and a working native Windows runner
- Exact write set: `.gitlab-ci.yml`
- Primary integration lock: CI wiring
- Outcome: A Windows job runs the full suite for the same changes as the Linux test job.
- Focused validation: one passing pipeline on the Windows runner
- Handoff: Record the pipeline and retire this plan.

Every phase also owns this plan, `.wiki/testing/index.md`, `.wiki/index.md`, `.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.
