---
type: Plan
title: "Keep run records correct and inexpensive"
description: "Make journals, logs, outcomes, and resource samples trustworthy after errors and cheap to write."
created: "2026-12-24"
updated: "2026-12-24"
difficulty: medium
impact: high
package: [xylem-lib, xylem-cli]
tags: [journal, logs, telemetry, durability]
status: ready
execution: phased
phase_budget_hours: 5
---

# Goal

A retained run can always be read, reports what really happened, and does not slow its modules down.

# Current evidence

Checked in source on 2026-12-24 at `5d19f35` unless a line says otherwise.

- `journal/mod.rs` advances the record sequence only after the file sync succeeds. If a record is written but its sync fails, the next record reuses the number, and recovery then rejects the whole journal.
- `run/store.rs` opens and syncs the log file for each output line, and buffers a line without limit until a newline arrives.
- `bounded_error` in `journal/mod.rs` keeps the first 4,096 bytes. The end of stderr, where a traceback names the failure, is lost.
- `execution.rs` marks a finished run as cancelled when the request arrives after the last input completes. In `crates/xylem-cli/src/commands/run/execution.rs`, an error writing metrics turns a successful run into a failed one.
- `run/store.rs` treats a matching process ID as proof that a run is active, so a reused ID keeps an old run and its sandbox leases active.
- `run/telemetry.rs` uses a sysinfo refresh that includes Linux threads as separate entries, which inflates memory, CPU, and process counts.

# Project code boundaries

- **Update:** `crates/xylem-lib/src/journal/`, `crates/xylem-lib/src/run/`, `crates/xylem-lib/src/execution.rs`, their tests, and the CLI run execution path.
- **Create:** none.
- **Delete:** none.

# Dependencies and ordering

The phases have no prerequisites. JRN-01 and JRN-03 share the journal, which GPU-04 and K8S-08 also change. JRN-02 and JRN-05 share the run store, which TUI-02 also changes. Run each group one phase at a time.

# Decisions

- Keep the journal and summary schema versions. These fixes change when and what Xylem writes, not the record format.
- Sync logs at intervals and at the end of each module. The journal, not the log, is the durable record.
- When both ends of an error matter, keep the start and the end and mark the cut.
- A telemetry failure is a warning on the run, not its outcome.

# Acceptance criteria

- A write or sync error never makes earlier journal records unreadable.
- A module that prints many lines does not wait for a sync per line.
- A run that finished its work is not reported as cancelled or failed.
- Process memory on Linux counts each process once.

# Execution phases

## JRN-01 — Keep the journal readable after a failed sync

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/journal/mod.rs`, `crates/xylem-lib/src/journal/tests/mod.rs`
- Primary integration lock: journal
- Outcome: After a write or sync error, the next append neither repeats a sequence number nor follows a partial record.
- Focused validation: `cargo test -p xylem-lib --lib --locked journal::tests`, with injected write and sync failures
- Handoff: Prune JRN-01.

## JRN-02 — Write module logs in batches

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/run/store.rs`, `crates/xylem-lib/src/run/tests.rs`
- Primary integration lock: run store
- Outcome: Log files stay open, sync at a bounded interval and at module end, and a line without a newline is written in bounded pieces.
- Focused validation: `cargo test -p xylem-lib --lib --locked run::tests`, plus a timing comparison for 100,000 short lines
- Handoff: Record the timing and prune JRN-02.

## JRN-03 — Keep the end of long errors

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/journal/mod.rs`, `crates/xylem-lib/src/journal/tests/mod.rs`
- Primary integration lock: journal
- Outcome: A shortened error keeps its beginning and end within the same byte limit.
- Focused validation: journal tests with long and multibyte messages
- Handoff: Prune JRN-03.

## JRN-04 — Report completed runs as completed

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/execution.rs`, `crates/xylem-lib/src/tests/execution.rs`, `crates/xylem-cli/src/commands/run/execution.rs`
- Primary integration lock: run outcome
- Outcome: A cancellation after all inputs finish, or a failed metrics write, leaves the outcome successful, with a warning.
- Focused validation: execution tests that cancel after the last input, and one with published artifacts and an unwritable metrics file
- Handoff: Prune JRN-04.

## JRN-05 — Tell a reused process ID from a live run

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/run/store.rs`, `crates/xylem-lib/src/run/tests.rs`
- Primary integration lock: run store
- Outcome: A run counts as active only when both the process ID and its start time match. Older manifests without a start time stay readable.
- Focused validation: run store tests with a matching, reused, and missing process, and an older manifest
- Handoff: Prune JRN-05.

## JRN-06 — Count each process once in samples

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/run/telemetry.rs`, `crates/xylem-lib/src/run/tests.rs`
- Primary integration lock: telemetry
- Outcome: Linux samples exclude thread entries from memory, CPU, and process counts.
- Focused validation: a Linux test that samples a process with several threads
- Handoff: Prune JRN-06.

Every phase also owns this plan, `.wiki/refactors/index.md`, `.wiki/index.md`, `.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.
