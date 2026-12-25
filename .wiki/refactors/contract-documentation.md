---
type: Plan
title: "Align instructions and documents with the code"
description: "Point agents at skills that exist and correct documents that contradict current behavior."
created: "2026-12-24"
updated: "2026-12-24"
difficulty: low
impact: medium
package: [workspace]
tags: [documentation, agents]
status: ready
execution: phased
phase_budget_hours: 5
---

# Goal

Agent instructions load, and the documents describe what Xylem does now.

# Current evidence

Checked in source on 2026-12-24 at `5d19f35` unless a line says otherwise.

- `AGENTS.md` requires the `guidelines`, `rust-best-practices`, and `rust-review` skills and links to a license file at the old path. Commit `5d19f35` replaced them with `.agents/skills/praxis/`.
- `AGENTS.md` says that the repository has a CodeGraph index. `.codegraph/` holds only a `.gitignore`.
- `MODULE_SPEC.md` says that Xylem only validates module timeouts, although it also describes them as execution limits and the code enforces them.
- `docs/src/configuration.md` says that fail-fast lets active work settle. `execution.rs` cancels it.
- `ARCHITECTURE.md` lists a `check` command that does not exist and omits `xylem-tui`. `docs/src/overview.md` says that the workspace has two packages.

# Project code boundaries

- **Update:** `AGENTS.md`, `MODULE_SPEC.md`, `ARCHITECTURE.md`, `docs/src/configuration.md`, and `docs/src/overview.md`.
- **Create:** none.
- **Delete:** none.

# Dependencies and ordering

Neither phase has a prerequisite. GPU-04 owns the outdated schema version numbers in `docs/src/architecture.md` and `docs/src/configuration.md`.

# Decisions

- Document current behavior. If a described behavior is preferred, plan a code change instead.

# Acceptance criteria

- Every link in `AGENTS.md` resolves.
- No reviewed document contradicts the code on timeouts, fail-fast, commands, or packages.

# Execution phases

## DOC-01 — Repair the agent instructions

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `AGENTS.md`
- Primary integration lock: agent instructions
- Outcome: `AGENTS.md` names the `praxis` and `planning` skills, links the license at its current path, and describes CodeGraph as optional.
- Focused validation: every relative link in `AGENTS.md` resolves
- Handoff: Prune DOC-01.

## DOC-02 — Correct contradictory documents

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `MODULE_SPEC.md`, `ARCHITECTURE.md`, `docs/src/configuration.md`, `docs/src/overview.md`
- Primary integration lock: documentation
- Outcome: The four documents match the code on timeouts, fail-fast, commands, and packages.
- Focused validation: `mdbook build docs`, and a reading of each corrected statement against its code
- Handoff: Prune DOC-02.

Every phase also owns this plan, `.wiki/refactors/index.md`, `.wiki/index.md`, `.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.
