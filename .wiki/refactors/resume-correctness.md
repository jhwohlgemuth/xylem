---
type: Plan
title: "Make resume skip only current, complete work"
description: "Invalidate stale completion markers and base the marker on what a module actually runs."
created: "2026-12-24"
updated: "2026-12-24"
difficulty: high
impact: high
package: [xylem-lib]
tags: [resume, completion, correctness]
status: ready
execution: phased
phase_budget_hours: 5
---

# Goal

`--resume` skips a module only when its recorded outputs are complete and still match its inputs.

# Current evidence

Checked in source on 2026-12-24 at `5d19f35` unless a line says otherwise.

- `config/mod.rs` starts a module without removing its old marker, and `completion.rs` writes a marker only on success. After a failed run, the old marker can still match, and any nonempty output file counts as complete.
- The marker records the module, its variables, and its paths. A template given as a path is recorded only as that path, so an edited template does not change the identity.
- `VariableLookup::completion` removes only the run ID and work directory after other variables were expanded. A variable that uses either one changes on every run, so that module never resumes.
- `completion.rs` expands variables into output patterns without escaping them. A path that contains `[` or `*` is read as a pattern, and a marker path with those characters is rejected.
- Nothing links a module to the modules before it. Rerunning an earlier module does not make later ones run again.

# Project code boundaries

- **Update:** `crates/xylem-lib/src/completion.rs`, `crates/xylem-lib/src/config/mod.rs`, their tests, and the resume sections of `docs/src/configuration.md` and `MODULE_SPEC.md`.
- **Create:** none.
- **Delete:** none.

# Dependencies and ordering

RSM-01 is the most urgent and stands alone. RSM-02 and RSM-03 both change the recorded identity; doing them in order lets one release carry both, so users rerun modules once. RSM-05 waits for a product decision.

# Decisions

- Remove the old marker before a module starts, not after it fails, so an interrupted run is covered too.
- Replace run-specific values with fixed placeholders in the identity instead of dropping the variables that use them.
- Escape only values that come from variables. Patterns that the author writes stay patterns.

# Acceptance criteria

- A failed or interrupted rerun is never skipped by a later `--resume`.
- Editing a template reruns the module, and changing only the run ID does not.
- Inputs with special characters resume like any other input.

# Execution phases

## RSM-01 — Remove the old marker before a module runs

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/completion.rs`, `crates/xylem-lib/src/config/mod.rs`, `crates/xylem-lib/src/tests/completion.rs`, `crates/xylem-lib/src/config/tests/mod.rs`
- Primary integration lock: configuration
- Outcome: A module that fails or is cancelled has no valid marker, so the next resume runs it.
- Focused validation: `cargo test -p xylem-lib --lib --locked completion` and a test that succeeds, fails with partial output, then resumes
- Handoff: Prune RSM-01.

## RSM-02 — Resume modules that use run-specific variables

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/completion.rs`, `crates/xylem-lib/src/config/mod.rs`, `crates/xylem-lib/src/tests/completion.rs`, `docs/src/configuration.md`
- Primary integration lock: configuration
- Outcome: Two runs that differ only in run ID and work directory produce the same identity.
- Focused validation: completion tests with variables that contain the run ID and work directory
- Handoff: Raise the identity version, document that modules rerun once, prune RSM-02, and mark RSM-03 ready.

## RSM-03 — Include template content in the identity

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: RSM-02
- Exact write set: `crates/xylem-lib/src/completion.rs`, `crates/xylem-lib/src/config/mod.rs`, `crates/xylem-lib/src/tests/completion.rs`, `docs/src/configuration.md`
- Primary integration lock: configuration
- Outcome: The identity includes a digest of a template loaded from a file, and a changed template reruns its module.
- Focused validation: completion tests that edit a local template between runs
- Handoff: Prune RSM-03.

## RSM-04 — Treat special characters in inputs literally

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/completion.rs`, `crates/xylem-lib/src/tests/completion.rs`
- Primary integration lock: configuration
- Outcome: Values from variables match literally in output patterns, and marker paths may contain any valid file name character.
- Focused validation: completion tests for inputs that contain `[`, `]`, `*`, and `?` where the platform allows them
- Handoff: Prune RSM-04.

## RSM-05 — Rerun modules that follow a rerun

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: RSM-01 and an owner decision on whether a rerun module makes every later module in the same input run again
- Exact write set: `crates/xylem-lib/src/config/mod.rs`, `crates/xylem-lib/src/config/tests/mod.rs`, `MODULE_SPEC.md`, `docs/src/configuration.md`
- Primary integration lock: configuration
- Outcome: Resume follows the agreed rule for modules after a rerun one, and the contract states it.
- Focused validation: a three-module test in which only the first module reruns
- Handoff: Prune RSM-05.

Every phase also owns this plan, `.wiki/refactors/index.md`, `.wiki/index.md`, `.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.
