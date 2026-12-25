---
type: Plan
title: "Finish GPU telemetry for real host use"
description: "Repair the GPU journal test, show the exported NVIDIA sample series in the TUI, and accept a bounded sampling interval."
created: "2026-12-03"
updated: "2026-12-24"
difficulty: mixed
impact: medium
package: [xylem-lib, xylem-cli, xylem-tui]
tags: [feature, gpu, telemetry, journal, tui, nvidia]
status: ready
execution: phased
phase_budget_hours: 5
---

# Goal

Make the existing NVIDIA monitor easier to use and easier to trust, without turning it into per-process accounting or a GPU scheduler. The per-sample chart file has landed; the remaining work is a test repair, the TUI view, and a configurable interval.

# Current evidence

Checked on 2026-12-22 at `89d7472`, from an LF export of that commit in a Linux amd64 container with Rust 1.98.0. Source references were rechecked on 2026-12-24 at `5d19f35`, which changed no Rust code:

- The sample export and the fake-host example proof are accepted. `journal::tests::test_gpu_sample_series_exports_chart_rows` and `test_gpu_telemetry_example_records_samples_and_aggregates` pass. An unmonitored run with `--report-output` wrote no `.gpu.jsonl`, and `--dry-run` rejects `--report-output` and did not call `nvidia-smi`. The file format is documented in [the CLI reference](../../docs/src/cli-reference.md).
- The export broke an older test. `test_gpu_monitoring_journals_samples_and_reports_aggregates` picks the first `*.jsonl` file as the journal, so it can now pick `<run-id>.gpu.jsonl` instead. It failed in both runs. GPU-06 repairs the test.
- Pipeline [1073368](https://code.ornl.gov/research-enablement/xylem/-/pipelines/1073368) for `89d7472` failed. Its job logs could not be read (HTTP 403), so the cause is not confirmed.
- Monitoring starts only from `--gpu-monitor` or `options.gpu_monitor`. Sandbox mode rejects that option. `verify_resources` does not inspect GPU requests.
- `GPU_SAMPLE_INTERVAL_MS` is 1000. Execution-plan schemas v8 through v15 pin that constant. Run-summary schemas v8 through v14 say 1000.
- `GpuMonitor` shells out to `nvidia-smi`, journals inventory plus readings, and aggregates by UUID. `JournalRecord.timestamp` is the sample time. `GpuReading` has no timestamp of its own.
- The console summary and `RunSummary.gpu_monitoring` expose status, interval, and per-device average and maximum. `RunJournal::gpu_sample_series` recovers chart rows from the original records, and `--report-output` writes them when monitoring started.
- The TUI system tab charts `metrics.jsonl`. It does not read `gpu_monitoring`. The dashboard redraws every 200 ms and re-reads its files on each redraw, and `RunJournal::gpu_sample_series` parses the whole journal.
- `render_metric_chart` hands the full series to a ratatui `Sparkline`, which draws only the first samples that fit the panel. A long series therefore stops moving once the panel is full. The [dashboard plan](../refactors/dashboard-responsiveness.md) repairs the existing charts in TUI-01 and the file reading in TUI-02.
- CI runs no test job for a change that touches only `crates/xylem-tui/`, and none of the CLI workflow tests on merge requests.
- POSIX CLI tests cover a missing `nvidia-smi` and a fake successful probe. Windows has no equivalent. `examples/gpu-telemetry/` has a dry-run test on every platform and a fake-host test on non-Windows hosts.
- `unsafe_code` is forbidden, so an NVML binding is out of scope.
- Execution plans are schema 15. Journals and summaries are schema 14 (`JOURNAL_SCHEMA_VERSION`). `docs/src/architecture.md` still says journal schema 13, and `docs/src/configuration.md` twice says execution-plan schema v13; GPU-04 corrects those sentences when it allocates the next versions.

# Decisions

## Samples stay device-wide

`nvidia-smi` readings include other host processes. The chart file does not name a module or treat a sample as belonging to a workflow step. Do not add a timestamp to `GpuReading`; copy `JournalRecord.timestamp` into each export row.

## The chart file is a journal projection

The export does not sample again and does not change schema 14. With `--report-output`, a monitored run writes `<run-id>.gpu.jsonl`: one JSON object per device per sample, ordered by `timestamp` and then device `index`. Each object has `timestamp` (ACORN `Milliseconds`), `sequence`, `index`, `name`, `uuid`, `utilization` (ACORN `Noul`, a fraction from 0 to 1), `memory_used`, and `memory_total` (ACORN `Memory`). Time and sequence come from the journal record. Name, index, and total memory come from the inventory event. An unsupported utilization or memory reading stays null. Monitoring that never starts writes no file. Dry-run writes no file and does not call `nvidia-smi`. The summary and console aggregate stay as they are. The one-second interval is unchanged, so a spike shorter than that interval is flattened into the sample that caught it.

## The interval is configuration, with a floor

Add optional `options.gpu_sample_interval_ms` and `--gpu-sample-interval`. Allowed values are 1000 through 60000 milliseconds. The default remains 1000. An interval without monitoring is a configuration error. Monitoring without an interval keeps today's cadence.

Published schemas pin the interval at 1000, so this contract is execution-plan v16 and run-summary v15. Leave v8 through v15 in place. Dry-run still must not spawn `nvidia-smi`.

## The TUI reads persisted evidence

The dashboard does not probe the GPU. It renders the recovered summary and the same sample series used by the export. It must not parse the whole journal on every redraw: read the series once for a finished run, and only when the journal has grown for an active one. Charts show the most recent samples that fit the panel.

## NVML and other vendors wait

NVML is rejected while the workspace forbids unsafe code. A later provider has to be a separate process with a checked-in fixture. GPU-05 is that slot for `rocm-smi`, and it stays blocked until a real query sample exists.

# Non-goals

This plan does not add GPU passthrough, sandbox monitoring, `config.resources` enforcement, a configurable vendor list, per-process accounting, or a live TUI probe.

# Project code boundaries

- **Update:** the GPU monitor, journal recovery and reporting, run preparation, CLI help, TUI system tab, user docs, and the example text that describes evidence.
- **Create:** `docs/schema/execution-plan-v16.schema.json`, `docs/schema/run-summary-v15.schema.json`, and, only in GPU-05, `crates/xylem-lib/src/gpu/fixtures/rocm-smi.csv`.
- **Delete:** none.

# Dependencies and ordering

GPU-06 and GPU-03 can run beside each other: their write sets are disjoint. GPU-04 follows GPU-06 because both edit `crates/xylem-cli/tests/workflow.rs`, and it allocates v16/v15 before K8S-08 takes v17/v16. GPU-07 adds the flag on top of the GPU-04 option. GPU-05 waits for a captured `rocm-smi` query and for GPU-04, so the provider does not invent a second interval contract.

# Acceptance criteria

- Every GPU test in `crates/xylem-cli/tests/workflow.rs` passes on a non-Windows host, whatever order the report directory lists its files in.
- The TUI system tab shows monitoring status, per-device aggregates, and the newest samples for a stored run, and omits that panel when monitoring was off.
- A configured or flagged interval in the allowed range appears in plan v16 and summary v15. Values outside that range fail before module execution. The default run remains 1000 ms and does not probe during dry-run.
- GPU-05 is not started from a guessed `rocm-smi` format.

# Execution phases

## GPU-06 — Select the GPU journal by its full suffix

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-cli/tests/workflow.rs`
- Primary integration lock: CLI tests
- Outcome: `test_gpu_monitoring_journals_samples_and_reports_aggregates` selects `.journal.jsonl` explicitly and no longer depends on directory order.
- Focused validation: `cargo test -p xylem-cli --test workflow gpu` on a non-Windows host
- Handoff: Record the result, prune GPU-06, and mark GPU-04 ready.

## GPU-03 — Show stored GPU evidence in the TUI

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-tui/src/lib.rs`, `crates/xylem-tui/src/tests/mod.rs`
- Primary integration lock: TUI
- Outcome: The system tab renders monitoring status, interval, and per-device aggregates from the stored summary, plus the newest samples from `RunJournal::gpu_sample_series`. An unchanged journal is not parsed again on redraw. Runs without monitoring omit the panel.
- Focused validation: `cargo nextest run -p xylem-tui --lib system`, covering a monitored run, an unmonitored run, and a series longer than the panel is wide. Run it locally, because CI does not test TUI-only changes
- Handoff: Record the panel fields, prune GPU-03, and leave the schema phase untouched.

## GPU-04 — Accept a bounded sampling interval

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: GPU-06
- Exact write set: `crates/xylem-lib/src/config/mod.rs`, `crates/xylem-lib/src/config/validation.rs`, `crates/xylem-lib/src/config/tests/mod.rs`, `crates/xylem-lib/src/gpu/mod.rs`, `crates/xylem-lib/src/plan.rs`, `crates/xylem-lib/src/tests/plan.rs`, `crates/xylem-lib/src/journal/mod.rs`, `crates/xylem-lib/src/journal/tests/mod.rs`, `crates/xylem-cli/src/commands/run/execution.rs`, `crates/xylem-cli/tests/workflow.rs`, `docs/schema/execution-plan-v16.schema.json`, `docs/schema/run-summary-v15.schema.json`, `docs/src/configuration.md`, `docs/src/architecture.md`
- Primary integration lock: run state
- Outcome: `options.gpu_sample_interval_ms` accepts 1000 to 60000 ms. Plan v16 and summary v15 record that choice. The default remains 1000 ms, dry-run does not probe, and out-of-range values fail before module execution.
- Focused validation: `cargo nextest run -p xylem-lib --lib plan::test_execution_plan_reports_gpu_monitoring_without_host_queries`, plus configuration tests for the bounds and for an interval without monitoring
- Handoff: Record the schema versions and accepted interval bounds, prune GPU-04, mark GPU-07 ready, and leave GPU-05 blocked.

## GPU-07 — Add the sampling-interval flag

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: GPU-04
- Exact write set: `crates/xylem-cli/src/cli/mod.rs`, `crates/xylem-cli/src/cli/tests.rs`, `crates/xylem-cli/src/main.rs`, `crates/xylem-cli/src/commands/run/mod.rs`, `crates/xylem-cli/src/commands/run/preparation.rs`, `crates/xylem-cli/tests/workflow.rs`, `docs/src/cli-reference.md`, `docs/src/generated/xylem-run-help.txt`, `examples/gpu-telemetry/README.md`
- Primary integration lock: CLI
- Outcome: `--gpu-sample-interval` overrides the configured interval with the same bounds, and is rejected when neither the flag nor the configuration enables monitoring.
- Focused validation: `cargo nextest run -p xylem-cli gpu` and `make help-cli` followed by `git diff --exit-code -- docs/src/generated/xylem-run-help.txt`
- Handoff: Record the flag and precedence, then prune GPU-07.

## GPU-05 — Add a rocm-smi provider from a captured fixture

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: GPU-04 and a captured `rocm-smi` query supplied by the operator. Do not invent the fixture.
- Exact write set: `crates/xylem-lib/src/gpu/mod.rs`, `crates/xylem-lib/src/gpu/tests.rs`, `crates/xylem-lib/src/gpu/fixtures/rocm-smi.csv`, `crates/xylem-lib/src/plan.rs`, `docs/src/configuration.md`, `crates/xylem-cli/tests/workflow.rs`
- Primary integration lock: GPU provider
- Outcome: A safe `rocm-smi` probe produces the same reading shape as `nvidia-smi`, using the captured fixture as the parser contract.
- Focused validation: `cargo nextest run -p xylem-lib --lib gpu::tests`
- Handoff: Record the fixture source and host tool version, then retire the plan if every acceptance criterion has passed.

Every phase also owns this plan, `.wiki/features/index.md`, `.wiki/index.md`, `.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.
