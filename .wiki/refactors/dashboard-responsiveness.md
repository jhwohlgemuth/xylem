---
type: Plan
title: "Make the dashboard current, light, and safe to crash"
description: "Show the newest samples, stop rereading everything on each redraw, and restore the terminal after a panic."
created: "2026-12-24"
updated: "2026-12-24"
difficulty: medium
impact: medium
package: [xylem-tui, xylem-lib]
tags: [tui, performance, telemetry]
status: ready
execution: phased
phase_budget_hours: 5
---

# Goal

The dashboard shows current data, uses little CPU, and never leaves the terminal unusable.

# Current evidence

Checked in source on 2026-12-24 at `5d19f35` unless a line says otherwise.

- `render_metric_chart` in `crates/xylem-tui/src/lib.rs` passes the whole series to a ratatui `Sparkline`, which draws only the first samples that fit. The chart stops changing once the panel is full.
- The dashboard refreshes before every redraw, every 200 ms. Each refresh lists all retained runs, which scans every host process and parses every manifest and summary, and then parses the selected journal and up to 50 others. CPU use was not measured.
- Terminal state is restored only by the `Drop` implementation of `TerminalGuard`. The release profile sets `panic = "abort"`, so that code does not run after a panic. No panic hook is installed. This was not reproduced.

# Project code boundaries

- **Update:** `crates/xylem-tui/src/lib.rs`, its tests, and the listing code in `crates/xylem-lib/src/run/store.rs`.
- **Create:** none.
- **Delete:** none.

# Dependencies and ordering

The phases have no prerequisites but share `crates/xylem-tui/src/lib.rs` with each other, [GPU-03](../features/gpu-telemetry.md), and K8S-08, so one runs at a time. GPU-03 is simpler after TUI-01 and TUI-02. TUI-02 also shares the run store with JRN-02 and JRN-05.

# Decisions

- Finished runs do not change, so cache them. Check active runs about once a second.
- Input handling and drawing stay at the current rate; only file reading slows down.

# Acceptance criteria

- Charts keep moving for a run longer than the panel is wide.
- With many retained runs, an idle dashboard does not reread unchanged files.
- After a panic, the shell works normally and shows the message.

# Execution phases

## TUI-01 — Show the newest samples in charts

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-tui/src/lib.rs`, `crates/xylem-tui/src/tests/mod.rs`
- Primary integration lock: TUI
- Outcome: Each chart shows the most recent samples that fit its width.
- Focused validation: `cargo test -p xylem-tui --locked` with more samples than columns
- Handoff: Check whether long wrapped log lines hide the newest records while following; add a repair phase if so. Prune TUI-01.

## TUI-02 — Read only what changed

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-tui/src/lib.rs`, `crates/xylem-tui/src/tests/mod.rs`, `crates/xylem-lib/src/run/store.rs`, `crates/xylem-lib/src/run/tests.rs`
- Primary integration lock: TUI
- Outcome: Finished runs are read once, active runs are polled about once a second, and process checks cover only runs without a summary.
- Focused validation: dashboard tests that count reads across redraws, and CPU use with 200 retained runs before and after
- Handoff: Record the measurement and prune TUI-02.

## TUI-03 — Restore the terminal after a panic

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-tui/src/lib.rs`, `crates/xylem-tui/src/tests/mod.rs`
- Primary integration lock: TUI
- Outcome: A panic leaves raw mode and the alternate screen before its message is printed.
- Focused validation: a hook test, plus a forced panic in a release build
- Handoff: Prune TUI-03.

Every phase also owns this plan, `.wiki/refactors/index.md`, `.wiki/index.md`, `.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.
