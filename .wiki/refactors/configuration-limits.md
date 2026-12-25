---
type: Plan
title: "Enforce configuration limits and keep planning fast"
description: "Close the CEL cost gap, make input planning linear, and reject ambiguous configuration."
created: "2026-12-24"
updated: "2026-12-24"
difficulty: medium
impact: medium
package: [xylem-lib]
tags: [configuration, cel, planning, validation]
status: ready
execution: phased
phase_budget_hours: 5
---

# Goal

Configuration has one meaning, its limits hold, and planning time grows in step with the number of inputs.

# Current evidence

Checked in source on 2026-12-24 at `5d19f35` unless a line says otherwise.

- In `selection/cel/mod.rs`, the estimate for `list[index]` always has length zero. A macro over an inner list is therefore counted as no iterations, which avoids the evaluation cost limit.
- `normalize_inputs` in `plan.rs` compares each input with every earlier one, so its cost grows with the square of the input count. `script/mod.rs` compiles its placeholder patterns on each call. Neither was timed.
- `VariableLookup::expand` in `config/mod.rs` repeats once per variable and returns whatever it has at the end. Variables that refer to each other in a cycle give an unhelpful value instead of an error.
- JSON and JSONC files are parsed into a generic value first, which keeps the last of any repeated keys. YAML rejects repeated keys, as documented.

# Project code boundaries

- **Update:** `crates/xylem-lib/src/selection/cel/`, `crates/xylem-lib/src/plan.rs`, `crates/xylem-lib/src/script/mod.rs`, `crates/xylem-lib/src/config/mod.rs`, their tests, and `docs/src/configuration.md`.
- **Create:** none.
- **Delete:** none.

# Dependencies and ordering

The phases are independent. CFG-03 and CFG-04 share configuration code with the resume and nested-workflow plans.

# Decisions

- When a length is unknown, estimate it from the size of the enclosing value, so the limit errs on the safe side.
- A cycle is an error that names the variables. A variable that refers to itself to extend an inherited value needs a test before the rule is final.
- Reject repeated JSON keys, and say so in the release notes, because files that load today can fail.

# Acceptance criteria

- A nested-list expression over the cost limit is rejected before evaluation.
- Planning 100,000 inputs takes seconds and keeps their order.
- Cyclic variables and repeated keys give an error that names the cause.

# Execution phases

## CFG-01 — Count work on nested lists

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/selection/cel/mod.rs`, `crates/xylem-lib/src/selection/cel/tests.rs`
- Primary integration lock: selection engine
- Outcome: Indexing a nested list yields a nonzero, safe length estimate, and macros over it count toward the limit.
- Focused validation: `cargo test -p xylem-lib --lib --locked selection::cel`, with one expression over the limit and the documented examples under it
- Handoff: Prune CFG-01.

## CFG-02 — Plan large input lists in linear time

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/plan.rs`, `crates/xylem-lib/src/script/mod.rs`, `crates/xylem-lib/src/tests/plan.rs`
- Primary integration lock: planning
- Outcome: Input deduplication keeps first occurrences and order without repeated scans, and placeholder patterns compile once.
- Focused validation: plan tests, plus dry-run timing for 10,000 and 100,000 inputs before and after
- Handoff: Record the timing and prune CFG-02.

## CFG-03 — Report cyclic variables

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/config/mod.rs`, `crates/xylem-lib/src/config/tests/mod.rs`, `docs/src/configuration.md`
- Primary integration lock: configuration
- Outcome: A cycle fails with the names involved, and other variables expand to the same values as today.
- Focused validation: configuration tests for direct, indirect, and self references
- Handoff: Prune CFG-03.

## CFG-04 — Reject repeated JSON keys

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/config/mod.rs`, `crates/xylem-lib/src/config/tests/mod.rs`, `docs/src/configuration.md`
- Primary integration lock: configuration
- Outcome: JSON and JSONC files with a repeated key fail with the key and its position, as YAML files do.
- Focused validation: configuration tests for top-level and nested repeated keys in every format, and all repository examples
- Handoff: Prune CFG-04.

Every phase also owns this plan, `.wiki/refactors/index.md`, `.wiki/index.md`, `.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.
