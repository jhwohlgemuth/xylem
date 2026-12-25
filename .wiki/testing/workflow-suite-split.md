---
type: Plan
title: "Split the CLI workflow test file"
description: "Divide the 4,000-line workflow test file by feature so that phases can edit tests in parallel."
created: "2026-12-24"
updated: "2026-12-24"
difficulty: low
impact: low
package: [xylem-cli]
tags: [testing, maintainability]
status: planned
execution: phased
phase_budget_hours: 5
---

# Goal

CLI workflow tests are grouped by feature, and unrelated phases no longer wait for one file.

# Current evidence

Checked in source on 2026-12-24 at `5d19f35` unless a line says otherwise.

- `crates/xylem-cli/tests/workflow.rs` has about 4,000 lines and 60 tests.
- GPU-06, GPU-04, GPU-07, GPU-05, NST-02, and WIN-03 all change it, so they cannot overlap there.

# Project code boundaries

- **Update:** plan write sets that name the old file.
- **Create:** the module files that WFS-01 lists.
- **Delete:** `crates/xylem-cli/tests/workflow.rs`.

# Dependencies and ordering

WFS-01 follows GPU-06, which repairs a failing test in this file, so that the move starts from a passing suite. No other phase may have the file open during the move.

# Decisions

- Move tests without changing them, and keep one test program so that build time does not grow.

# Acceptance criteria

- The same tests exist, with the same names and results, before and after the move.

# Execution phases

## WFS-01 — Move workflow tests into feature modules

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: GPU-06
- Exact write set: `crates/xylem-cli/tests/workflow.rs`, `crates/xylem-cli/tests/workflow/main.rs`, `crates/xylem-cli/tests/workflow/support.rs`, `crates/xylem-cli/tests/workflow/configuration.rs`, `crates/xylem-cli/tests/workflow/execution.rs`, `crates/xylem-cli/tests/workflow/reporting.rs`, `crates/xylem-cli/tests/workflow/sandbox.rs`, `crates/xylem-cli/tests/workflow/gpu.rs`
- Primary integration lock: CLI tests
- Outcome: The tests are grouped by feature in one test program, with shared helpers in one module.
- Focused validation: compare `cargo test -p xylem-cli --test workflow --locked -- --list` before and after, then run the suite
- Handoff: Update every plan that names the old file, then retire this plan.

Every phase also owns this plan, `.wiki/testing/index.md`, `.wiki/index.md`, `.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.
