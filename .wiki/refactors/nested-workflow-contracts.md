---
type: Plan
title: "Honor output, sandbox, and reuse in nested workflows"
description: "Keep nested output, refuse an ignored sandbox request, and allow one workflow to be used twice."
created: "2026-12-24"
updated: "2026-12-24"
difficulty: medium
impact: high
package: [xylem-lib]
tags: [nested-workflows, configuration, sandbox]
status: ready
execution: phased
phase_budget_hours: 5
---

# Goal

A nested workflow keeps its files, never runs with less isolation than it asked for, and can be reused.

# Current evidence

Checked in source on 2026-12-24 at `5d19f35` unless a line says otherwise.

- `config/mod.rs` copies a child's relative `output` into its modules unchanged. Tracing the path shows that it then resolves inside the temporary workspace, which is deleted after the run. This was not reproduced.
- The same expansion uses a child's modules, requirements, and acquisitions, but not its `sandbox` value. A child that sets `sandbox: true` runs on the host with no warning, although `docs/src/configuration.md` says that a requested sandbox never falls back to the host.
- `config/validation.rs` requires unique module names after expansion, so using one workflow twice fails even though each module has its own `module_path`.
- The default completion marker is built from the module name alone, so two uses with the same output directory would share a marker.

# Project code boundaries

- **Update:** `crates/xylem-lib/src/config/`, `crates/xylem-lib/src/completion.rs`, their tests, `MODULE_SPEC.md`, and `docs/src/configuration.md`.
- **Create:** none.
- **Delete:** none.

# Dependencies and ordering

The phases are independent but share configuration code, so they run one at a time with each other and with the resume and Kubernetes configuration phases.

# Decisions

- Reject a child that asks for a sandbox when the root does not use one. Do not turn on a sandbox for the whole run from a nested file.
- Resolve a child's relative `output` the same way as the root's.
- Module names stay unique within one workflow file. Across nesting, `module_path` is the identity.

# Acceptance criteria

- Files written to a nested `output` remain after the run.
- No workflow that asks for a sandbox runs on the host.
- One workflow can appear twice with different variables, and each use resumes on its own.

# Execution phases

## NST-01 — Reject a sandbox request that would be ignored

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/config/mod.rs`, `crates/xylem-lib/src/config/tests/mod.rs`, `MODULE_SPEC.md`, `docs/src/configuration.md`
- Primary integration lock: configuration
- Outcome: A run or dry run fails with the child's module path when the child asks for a sandbox and the root does not.
- Focused validation: `cargo test -p xylem-lib --lib --locked config::tests`, with root and child sandbox combinations
- Handoff: Prune NST-01.

## NST-02 — Keep files from a nested output directory

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/config/mod.rs`, `crates/xylem-lib/src/config/tests/mod.rs`, `crates/xylem-cli/tests/workflow.rs`, `docs/src/configuration.md`
- Primary integration lock: configuration
- Outcome: A nested relative `output` resolves to a lasting directory, the same way as the root's.
- Focused validation: a CLI test that runs a nested workflow and reads its output afterwards
- Handoff: Record the reproduced failure in the test and prune NST-02.

## NST-03 — Allow one workflow to be nested twice

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/config/mod.rs`, `crates/xylem-lib/src/config/validation.rs`, `crates/xylem-lib/src/completion.rs`, `crates/xylem-lib/src/config/tests/mod.rs`, `crates/xylem-lib/src/tests/completion.rs`, `MODULE_SPEC.md`
- Primary integration lock: configuration
- Outcome: Modules are identified by `module_path`, two uses of one workflow validate, and their default markers differ.
- Focused validation: configuration and completion tests with one child used twice; existing markers for unnested modules still match
- Handoff: If reports or journals also depend on unique names, add a repair phase for them. Prune NST-03.

Every phase also owns this plan, `.wiki/refactors/index.md`, `.wiki/index.md`, `.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.
