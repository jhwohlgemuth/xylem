---
type: Plan
title: "Bound setup work and isolate runs on shared hosts"
description: "Let environment setup be stopped, give each user a private run folder, and release input folders early."
created: "2026-12-24"
updated: "2026-12-24"
difficulty: medium
impact: high
package: [xylem-lib, xylem-cli]
tags: [execution, cancellation, workspace, os:linux]
status: ready
execution: phased
phase_budget_hours: 5
---

# Goal

Setup can be interrupted, several users can share a host, and long batches do not hold every input's files.

# Current evidence

Checked in source on 2026-12-24 at `5d19f35` unless a line says otherwise.

- `config/mod.rs` prepares module environments through `run_checked_with_timeout(None)` in `script/mod.rs`, which passes no cancellation token and no timeout. The first Ctrl-C has no effect during that step. The second exits Xylem at once and can leave the package manager running.
- Runs are created under `<temp>/xylem/workspaces`. Only the run folder is made private, so on Linux the shared parent belongs to the first user and other users cannot create runs.
- `RunWorkspace` removes files only when the whole run ends. Input folders therefore stay on disk until the last input finishes.
- Modules inherit Xylem's standard input, so an interactive prompt can block a run. The execution options in ACORN 0.8.1 and 0.9.0 have no setting for it.

# Project code boundaries

- **Update:** `crates/xylem-lib/src/config/mod.rs`, `crates/xylem-lib/src/script/mod.rs`, `crates/xylem-lib/src/workspace/`, and the run preparation and dispatch code in `xylem-cli`.
- **Create:** none.
- **Delete:** none.

# Dependencies and ordering

EXC-01 and EXC-03 are independent. EXC-02 changes the path function that CTR-02 introduces. EXC-04 waits for an ACORN release.

# Decisions

- Use the run's existing cancellation token for setup. Module `timeout_seconds` keeps excluding setup, as documented.
- Give each user a separate parent folder instead of one that everyone can write to.
- Keep an input folder when the user asked to retain the workspace or the input failed and retention applies.

# Acceptance criteria

- One Ctrl-C during environment setup stops the package manager and ends the run cleanly.
- Two users can run Xylem on one Linux host at the same time.
- Disk use in a long batch follows the active inputs, not all inputs.

# Execution phases

## EXC-01 — Stop environment setup on cancellation

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/config/mod.rs`, `crates/xylem-lib/src/script/mod.rs`, `crates/xylem-lib/src/config/tests/mod.rs`, `crates/xylem-lib/src/script/tests/mod.rs`
- Primary integration lock: configuration
- Outcome: A cancellation request ends setup and its child processes, and the run reports cancelled.
- Focused validation: a test with a fake environment manager that waits, cancelled once
- Handoff: Prune EXC-01.

## EXC-02 — Give each user a private run folder

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: CTR-02
- Exact write set: `crates/xylem-lib/src/workspace/mod.rs`, `crates/xylem-lib/src/workspace/tests.rs`, `crates/xylem-cli/src/commands/run/preparation.rs`
- Primary integration lock: workspace
- Outcome: Runs use a parent folder that belongs to the current user, and Xylem refuses one owned by someone else.
- Focused validation: workspace tests, plus runs by two users in one Linux container
- Handoff: Record the new location in the user guide if it is documented there. Prune EXC-02.

## EXC-03 — Remove input folders as inputs finish

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/workspace/mod.rs`, `crates/xylem-lib/src/workspace/tests.rs`, `crates/xylem-cli/src/commands/run/dispatch.rs`
- Primary integration lock: workspace
- Outcome: A completed input's folder is removed before the run ends, unless retention applies.
- Focused validation: a test with several inputs that checks the folders while later inputs run
- Handoff: Prune EXC-03.

## EXC-04 — Close standard input for modules

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: an ACORN release whose execution options can set standard input
- Exact write set: `Cargo.toml`, `Cargo.lock`, `crates/xylem-lib/src/script/mod.rs`, `crates/xylem-lib/src/script/tests/mod.rs`, `docs/src/configuration.md`
- Primary integration lock: manifest
- Outcome: A module that reads standard input receives end-of-file instead of waiting.
- Focused validation: a script test that reads standard input, and `make audit`
- Handoff: Prune EXC-04.

Every phase also owns this plan, `.wiki/refactors/index.md`, `.wiki/index.md`, `.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.
