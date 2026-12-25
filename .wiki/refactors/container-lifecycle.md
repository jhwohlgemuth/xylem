---
type: Plan
title: "Make container cleanup and termination reliable"
description: "Stop one bad container from blocking runs, remove what Xylem creates, and end container work on timeout."
created: "2026-12-24"
updated: "2026-12-24"
difficulty: high
impact: high
package: [xylem-lib, xylem-cli]
tags: [containers, sandbox, cleanup, cancellation]
status: ready
execution: phased
phase_budget_hours: 5
---

# Goal

A run cleans up every container and folder it created, and stopping a run stops its work inside containers.

# Current evidence

Checked in source on 2026-12-24 at `5d19f35` unless a line says otherwise.

- `sandbox/reconcile.rs` gathers all inspections into one result, so a single failure stops cleanup. `crates/xylem-cli/src/commands/run/execution.rs` then fails the new run.
- Crash cleanup removes `<temp>/xylem/<run>`, but `commands/run/preparation.rs` creates runs under `<temp>/xylem/workspaces/<run>`. A missing folder counts as success, so the wrong path goes unnoticed.
- `container.rs` records a managed container only after its start command succeeds. A container that was created but failed to start is not removed.
- `container.rs` runs every runtime command without a timeout.
- Modules in a container run through `docker exec` or `podman exec`. A timeout or cancellation ends that client process. Docker does not end the process inside the container in that case; this was not reproduced in Xylem.
- `sandbox/docker_sandbox/mod.rs` builds `env -i NAME=value -- command`. GNU `env` treats that `--` as the command name; a review run confirmed it with coreutils 8.32. Which `env` the sandbox template uses is unknown.

# Project code boundaries

- **Update:** `crates/xylem-lib/src/container.rs`, `crates/xylem-lib/src/sandbox/`, and the run execution path in `xylem-cli`.
- **Create:** container tests in `crates/xylem-lib/src/tests/container.rs`.
- **Delete:** none.

# Dependencies and ordering

CTR-01 comes before CTR-02 because both rewrite reconciliation results. CTR-05 decides how CTR-06 works. EXC-02 changes the folder that CTR-02 repairs, so it follows CTR-02.

# Decisions

- A container that cannot be inspected is reported and left alone. It does not stop a new run.
- Crash cleanup and run preparation use one shared function for the workspace path.
- How to end a process inside a container is decided in CTR-05 from a reproduction, because containers may be shared by later modules or owned by the user.

# Acceptance criteria

- One unreadable container does not stop cleanup or a new run.
- After a crash or failed start, the next run removes what Xylem created and nothing else.
- No runtime command can wait forever.
- After a timeout or cancellation, no module process remains in the container.

# Execution phases

## CTR-01 — Continue cleanup past an unreadable container

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/sandbox/reconcile.rs`, `crates/xylem-lib/src/sandbox/tests/mod.rs`, `crates/xylem-cli/src/commands/run/execution.rs`
- Primary integration lock: sandbox lifecycle
- Outcome: Each inspection failure is recorded against its container, the others are cleaned up, and the new run starts.
- Focused validation: `cargo test -p xylem-lib --lib --locked sandbox::tests` with one failing inspection among several
- Handoff: Check whether run IDs that start or end with `_` or `-` fail identity validation in OpenShell; add a repair phase if so. Prune CTR-01 and mark CTR-02 ready.

## CTR-02 — Clean up the workspace folder that runs use

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: CTR-01
- Exact write set: `crates/xylem-lib/src/sandbox/reconcile.rs`, `crates/xylem-lib/src/workspace/mod.rs`, `crates/xylem-lib/src/workspace/tests.rs`, `crates/xylem-lib/src/sandbox/tests/mod.rs`, `crates/xylem-cli/src/commands/run/preparation.rs`
- Primary integration lock: sandbox lifecycle
- Outcome: Reconciliation removes the stale workspace that run preparation created.
- Focused validation: a test that prepares a run, abandons it, and reconciles; active runs stay untouched
- Handoff: Prune CTR-02 and mark EXC-02 ready.

## CTR-03 — Remove containers that fail to start

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/container.rs`, `crates/xylem-lib/src/tests/container.rs`, `crates/xylem-lib/src/tests/mod.rs`
- Primary integration lock: container runtime
- Outcome: A managed container is tracked before it starts and removed after a failed start.
- Focused validation: tests with a fake runtime that creates a container and then fails
- Handoff: Prune CTR-03 and mark CTR-04 ready.

## CTR-04 — Bound container runtime commands

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: CTR-03
- Exact write set: `crates/xylem-lib/src/container.rs`, `crates/xylem-lib/src/tests/container.rs`
- Primary integration lock: container runtime
- Outcome: Inspect, start, and remove commands end after a limit, with an error that names the command.
- Focused validation: tests with a fake runtime that never returns
- Handoff: Prune CTR-04.

## CTR-05 — Reproduce surviving container work and choose a fix

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-cli/tests/container.rs`
- Primary integration lock: container runtime
- Outcome: An ignored-by-default test shows whether module work survives a timeout, for managed and user-owned containers, and this plan records the chosen way to end it.
- Focused validation: the ignored test on a Linux host with Docker and with Podman
- Handoff: Record the results and decision here, prune CTR-05, and refine the CTR-06 write set if needed.

## CTR-06 — End container work on timeout and cancellation

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: CTR-05
- Exact write set: `crates/xylem-lib/src/container.rs`, `crates/xylem-lib/src/script/mod.rs`, `crates/xylem-lib/src/tests/container.rs`, `crates/xylem-cli/tests/container.rs`
- Primary integration lock: container runtime
- Outcome: A timed-out or cancelled module leaves no process in its container, and the container stays usable for other modules.
- Focused validation: the CTR-05 test on Docker and Podman, now passing
- Handoff: Prune CTR-06.

## CTR-07 — Run Docker Sandbox commands with any env

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/sandbox/docker_sandbox/mod.rs`, `crates/xylem-lib/src/sandbox/docker_sandbox/tests.rs`
- Primary integration lock: sandbox provider
- Outcome: Sandbox commands start under both GNU and BusyBox `env`, including commands whose arguments contain `=`.
- Focused validation: `cargo test -p xylem-lib --lib --locked sandbox::docker_sandbox`, plus the generated command run under GNU `env`
- Handoff: Prune CTR-07.

Every phase also owns this plan, `.wiki/refactors/index.md`, `.wiki/index.md`, `.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.
