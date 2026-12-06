---
type: Plan
title: "Finish GPU telemetry for real host use"
description: "Export a chartable NVIDIA sample series first, then prove the example, show that series in the TUI, and accept a bounded sampling interval."
created: "2026-12-06T02:01:47Z"
updated: "2026-12-06T02:39:22Z"
difficulty: mixed
impact: medium
package: [xylem-lib, xylem-cli, xylem-tui]
tags: [feature, gpu, telemetry, journal, tui, nvidia]
status: waiting-on-validation
priority: next
execution: phased
phase_budget_hours: 5
---

# Goal

Make the existing NVIDIA monitor easier to use and easier to trust, without turning it into per-process accounting or a GPU scheduler. The first outcome is a flat per-sample file that can be plotted as a line chart.

# Current evidence

At `df3b08d`, GPU-02's journal projection and JSONL export, and GPU-01's
non-Windows fake-host example test are implemented in the working tree. The
new tests have not run: this Windows environment cannot resolve `acorn-cmd`
from its offline Cargo cache, crates.io DNS lookup fails, and WSL access is
denied. `rustfmt` and `git diff --check` pass. Keep both phases pending until
their focused tests pass on a host with dependencies (and a non-Windows host
for GPU-01). Implementation alone is not acceptance evidence.

Rechecked on 2026-12-05 against the working tree, including uncommitted example and schema edits. `cargo check --workspace --all-targets` passed after the crates.io ACORN 0.8.1 switch. The GPU example dry-run test passed. The later full nextest run was killed after hanging on two local HTTP configuration tests; it is not acceptance evidence for this plan.

- Monitoring starts only from `--gpu-monitor` or `options.gpu_monitor`. Sandbox mode rejects that option. `verify_resources` does not inspect GPU requests.
- `GPU_SAMPLE_INTERVAL_MS` is 1000. Execution-plan schemas v8 through v15 pin that constant. Run-summary schemas v8 through v10 already say 1000. The working tree corrects v11 through v14, which had said 1100. That correction is not a new schema version.
- `GpuMonitor` shells out to `nvidia-smi`, journals inventory plus readings, and aggregates by UUID. `JournalRecord.timestamp` is the sample time. `GpuReading` has no timestamp of its own.
- The console summary and `RunSummary.gpu_monitoring` expose status, interval, and per-device average and maximum. `GpuRecovery::sample` folds each reading into those aggregates; the new journal projection recovers chart rows from the original records. `--report-output` now writes a GPU JSONL series when monitoring started, pending validation.
- A Windows example run on 2026-12-03 (`3OmwG898Xg`) printed only those aggregates: 6 samples, utilization avg 29%, max 40%. The journal for that run still holds the `gpu_sample` events.
- The TUI system tab charts `metrics.jsonl`. It does not read `gpu_monitoring`.
- POSIX CLI tests cover a missing `nvidia-smi` and a fake successful probe. Windows has no equivalent. The checked-in `examples/gpu-telemetry/` example has a dry-run test and a new unvalidated non-Windows fake-host test.
- `unsafe_code` is forbidden, so an NVML binding is out of scope.
- Execution plans are schema 15. Journals and summaries are schema 14 (`JOURNAL_SCHEMA_VERSION`). `docs/src/architecture.md` still says journal schema 13; GPU-04 corrects that sentence when it allocates the next versions.

# Decisions

## Samples stay device-wide

`nvidia-smi` readings include other host processes. The chart file does not name a module or treat a sample as belonging to a workflow step. Do not add a timestamp to `GpuReading`; copy `JournalRecord.timestamp` into each export row.

## The chart file is a journal projection

GPU-02 does not sample again and does not change schema 14. With `--report-output`, a monitored run writes `<run-id>.gpu.jsonl`: one JSON object per device per sample, ordered by `timestamp` and then device `index`. Each object has `timestamp` (ACORN `Milliseconds`), `sequence`, `index`, `name`, `uuid`, `utilization` (ACORN `Noul`, a fraction from 0 to 1), `memory_used`, and `memory_total` (ACORN `Memory`). Time and sequence come from the journal record. Name, index, and total memory come from the inventory event. An unsupported utilization or memory reading stays null. Monitoring that never starts writes no file. Dry-run writes no file and does not call `nvidia-smi`. The summary and console aggregate stay as they are. The one-second interval is unchanged, so a spike shorter than that interval is flattened into the sample that caught it.

## The interval is configuration, with a floor

Add optional `options.gpu_sample_interval_ms` and `--gpu-sample-interval`. Allowed values are 1000 through 60000 milliseconds. The default remains 1000. An interval without monitoring is a configuration error. Monitoring without an interval keeps today's cadence.

Published schemas pin the interval at 1000, so this contract is execution-plan v16 and run-summary v15. Leave v8 through v15 in place after the 1100 correction. Dry-run still must not spawn `nvidia-smi`.

## The TUI reads persisted evidence

The dashboard does not probe the GPU. It renders the recovered summary and the same sample series used by the export.

## NVML and other vendors wait

NVML is rejected while the workspace forbids unsafe code. A later provider has to be a separate process with a checked-in fixture. GPU-05 is that slot for `rocm-smi`, and it stays blocked until a real query sample exists.

# Non-goals

This plan does not add GPU passthrough, sandbox monitoring, `config.resources` enforcement, a configurable vendor list, per-process accounting, or a live TUI probe.

# Project code boundaries

- **Update:** the GPU monitor, journal recovery and reporting, run preparation, CLI help, TUI system tab, user docs, and the example text that describes evidence.
- **Create:** `docs/schema/execution-plan-v16.schema.json`, `docs/schema/run-summary-v15.schema.json`, and, only in GPU-05, `crates/xylem-lib/src/gpu/fixtures/rocm-smi.csv`.
- **Delete:** none.

# Dependencies and ordering

GPU-02 is the first phase to start. It does not allocate a schema version. GPU-01 may run beside it because `crates/xylem-cli/tests/workflow.rs` is outside GPU-02's write set. GPU-03 needs the chart file from GPU-02. GPU-04 needs GPU-01 and GPU-02 because it edits the same test and journal files while allocating schema versions. Do not run GPU-04 beside K8S-08. GPU-05 waits for a captured `rocm-smi` query and for GPU-04, so the provider does not invent a second interval contract.

# Acceptance criteria

- A non-Windows test runs `examples/gpu-telemetry/` with the existing fake `nvidia-smi` and checks journal samples plus summary aggregates.
- `--report-output` writes `<run-id>.gpu.jsonl` with one row per device per sample, using journal timestamps and inventory identity, and leaves unsupported metrics null. The summary aggregates remain.
- The TUI system tab shows monitoring status and per-device aggregates for a stored run, and omits that panel when monitoring was off.
- A configured or flagged interval in the allowed range appears in plan v16 and summary v15. Values outside that range fail before module execution. The default run remains 1000 ms and does not probe during dry-run.
- GPU-05 is not started from a guessed `rocm-smi` format.

# Execution phases

## GPU-02 - Export a chartable GPU sample series

- Status: waiting-on-validation
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/journal/mod.rs`, `crates/xylem-lib/src/journal/tests/mod.rs`, `crates/xylem-cli/src/commands/run/reporting.rs`, `crates/xylem-cli/src/commands/run/tests/mod.rs`, `docs/src/cli-reference.md`, `docs/src/examples.md`, `examples/gpu-telemetry/README.md`
- Primary integration lock: run reporting
- Outcome: With `--report-output`, a monitored run writes `<run-id>.gpu.jsonl` with one object per device per sample (`timestamp`, `sequence`, `index`, `name`, `uuid`, `utilization`, `memory_used`, `memory_total`), ordered by time then index. The typed values serialize as Unix milliseconds, a fractional utilization, and ACORN memory strings. Unsupported metrics stay null. The summary aggregates are unchanged, and a run without monitoring writes no chart file.
- Focused validation: `cargo nextest run -p xylem-lib --lib journal::tests::test_gpu_sample_series_exports_chart_rows` and `cargo nextest run -p xylem-cli --test workflow test_gpu_telemetry_example_records_samples_and_aggregates` on a non-Windows host
- Handoff: Record the filename and row fields, prune GPU-02, and mark GPU-03 ready.

## GPU-01 - Prove the example against a fake nvidia-smi

- Status: waiting-on-validation
- Budget: 5 active hours maximum
- Prerequisites: `examples/gpu-telemetry/.xylem.jsonc`, `examples/gpu-telemetry/module/run.sh`, and `crates/xylem-cli/examples/gpu-telemetry.rs` are present.
- Exact write set: `crates/xylem-cli/tests/workflow.rs`
- Primary integration lock: CLI tests
- Outcome: On non-Windows hosts, the example runs under the existing fake `nvidia-smi`, records samples, and reports aggregates. The test does not require a GPU.
- Focused validation: `cargo nextest run -p xylem-cli --test workflow test_gpu_telemetry_example_records_samples_and_aggregates` on a non-Windows host
- Handoff: Record the test name, prune GPU-01, and leave GPU-04 planned.

## GPU-03 - Show stored GPU evidence in the TUI

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: GPU-02
- Exact write set: `crates/xylem-tui/src/lib.rs`, `crates/xylem-tui/src/tests/mod.rs`
- Primary integration lock: TUI
- Outcome: The system tab renders monitoring status, interval, and per-device aggregates from the stored summary, plus the exported sample series. Runs without monitoring omit the panel.
- Focused validation: `cargo nextest run -p xylem-tui --lib test_system_renders_metric_charts`
- Handoff: Record the panel fields, prune GPU-03, and leave the schema phase untouched.

## GPU-04 - Accept a bounded sampling interval

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: GPU-01, GPU-02, and K8S-08 not in progress.
- Exact write set: `crates/xylem-lib/src/config/mod.rs`, `crates/xylem-lib/src/config/tests/mod.rs`, `crates/xylem-lib/src/gpu/mod.rs`, `crates/xylem-lib/src/plan.rs`, `crates/xylem-lib/src/tests/plan.rs`, `crates/xylem-lib/src/journal/mod.rs`, `crates/xylem-lib/src/journal/tests/mod.rs`, `crates/xylem-cli/src/cli/mod.rs`, `crates/xylem-cli/src/cli/tests.rs`, `crates/xylem-cli/src/main.rs`, `crates/xylem-cli/src/commands/run/mod.rs`, `crates/xylem-cli/src/commands/run/preparation.rs`, `crates/xylem-cli/src/commands/run/execution.rs`, `crates/xylem-cli/tests/workflow.rs`, `docs/schema/execution-plan-v16.schema.json`, `docs/schema/run-summary-v15.schema.json`, `docs/src/configuration.md`, `docs/src/cli-reference.md`, `docs/src/architecture.md`, `docs/src/generated/xylem-run-help.txt`, `examples/gpu-telemetry/README.md`
- Primary integration lock: run state
- Outcome: Operators can select 1000 to 60000 ms. Plan v16 and summary v15 record that choice. The default remains 1000 ms, dry-run does not probe, and out-of-range values fail before module execution.
- Focused validation: `cargo nextest run -p xylem-lib --lib plan::test_execution_plan_reports_gpu_monitoring_without_host_queries` and `make help-cli` followed by `git diff --exit-code -- docs/src/generated/xylem-run-help.txt`
- Handoff: Record the schema versions and accepted interval bounds, prune GPU-04, and leave GPU-05 blocked.

## GPU-05 - Add a rocm-smi provider from a captured fixture

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: GPU-04 and a captured `rocm-smi` query supplied by the operator. Do not invent the fixture.
- Exact write set: `crates/xylem-lib/src/gpu/mod.rs`, `crates/xylem-lib/src/gpu/tests.rs`, `crates/xylem-lib/src/gpu/fixtures/rocm-smi.csv`, `crates/xylem-lib/src/plan.rs`, `docs/src/configuration.md`, `crates/xylem-cli/tests/workflow.rs`
- Primary integration lock: GPU provider
- Outcome: A safe `rocm-smi` probe produces the same reading shape as `nvidia-smi`, using the captured fixture as the parser contract.
- Focused validation: `cargo nextest run -p xylem-lib --lib gpu::tests`
- Handoff: Record the fixture source and host tool version, then retire the plan if every acceptance criterion has passed.

Every phase also owns this plan, `.wiki/features/index.md`, `.wiki/index.md`, `.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.

## Handoff

- Verified baseline: clean `df3b08d`; schema 14 journal records retain GPU inventory and timestamped samples.
- Changed files: `crates/xylem-lib/src/journal/mod.rs`, `crates/xylem-lib/src/journal/tests/mod.rs`, `crates/xylem-cli/src/commands/run/reporting.rs`, `crates/xylem-cli/tests/workflow.rs`, `docs/src/cli-reference.md`, `docs/src/examples.md`, `examples/gpu-telemetry/README.md`, and this plan's coordination entries.
- Validation run: `rustfmt` and `git diff --check` pass. Offline Cargo fails resolving `acorn-cmd`; online Cargo cannot resolve crates.io. WSL is denied. The non-Windows example test could not run on this Windows host.
- Remaining evidence: compile and pass the focused GPU-02 journal test and GPU-01 end-to-end example test; verify the report directory has the chart file for monitored runs and none for unmonitored runs.
- Next action: on a non-Windows build host with resolved dependencies, run the two focused tests, repair any failures within these write sets, then prune GPU-02/GPU-01 and mark GPU-03 ready.
