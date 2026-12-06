# GPU telemetry example

This example opts a workflow into run-wide NVIDIA GPU monitoring with
`options.gpu_monitor: true`. While the module runs, Xylem samples every visible
GPU once per second through `nvidia-smi` and records the readings in the run
journal. The console report and JSON summary then show per-device averages and
peaks for utilization and frame-buffer memory.

## Prerequisites

- An NVIDIA driver with `nvidia-smi` on `PATH`.
- A POSIX shell (`sh`).
- Optional: Python 3 with a CUDA-enabled PyTorch installation to generate GPU
  load. Without it, the example waits four seconds so the monitor still records
  several samples of the host's current GPU activity.

## Run it

From the repository root:

```shell
cargo run --example gpu-telemetry
```

With Xylem installed:

```shell
cd examples/gpu-telemetry
xylem run --no-progress
```

Export the versioned JSON summary, a copy of the raw journal, and a chartable
GPU sample series:

```shell
cd examples/gpu-telemetry
xylem run \
  --no-progress \
  --reporter console \
  --reporter json \
  --report-output reports
```

The console report ends with lines like:

```text
GPU monitoring: complete at 1000 ms
GPU 0 NVIDIA RTX A6000 (GPU-...): 12 samples, utilization avg 64%, max 99%, memory avg 8123 MiB, max 18432 MiB / 49140 MiB
```

The exact device count, sample count, and values depend on the host.

## Inspect the evidence

The summary in `reports/<run-id>.json` contains a `gpu_monitoring` object with
the monitoring status, interval, and per-device aggregates. The copied
`reports/<run-id>.journal.jsonl` retains the raw sequence:

- `gpu_monitoring_started` records the sampling interval.
- `gpu_inventory` records the stable device UUIDs, names, and total memory.
- `gpu_sample` records one timestamped reading per GPU.
- `gpu_monitoring_finished` records whether sampling completed cleanly.

`reports/<run-id>.gpu.jsonl` contains one JSON object per GPU per sample,
ordered by `timestamp` (Unix milliseconds) and device `index`. Each row has
`timestamp`, journal `sequence`, `index`, `name`, `uuid`, `utilization` (a
fraction from 0 to 1), `memory_used`, and `memory_total` (ACORN memory strings
such as `1024MB`). Unsupported readings are `null`.
The chart file is absent when GPU monitoring never started. Its readings cover
the whole device, including unrelated processes on a shared host.

The module also writes `output/gpu-telemetry.txt`, which contains the
`nvidia-smi` inventory before and after the workload. That file is useful for
confirming which devices the monitor sampled.

## What this example demonstrates

- GPU monitoring is explicit. Neither a configured GPU resource request nor a
  container GPU request enables it automatically.
- A missing or unusable `nvidia-smi` prevents module execution and records
  monitoring as `unavailable`.
- A sampling failure after startup marks monitoring as `degraded`; the workflow
  result is otherwise unchanged.
- Dry runs show `gpu_monitoring` in the execution plan without invoking
  `nvidia-smi`.

## Current limits

- Readings are device-wide. On a shared host they include work from unrelated
  processes, and the summary cannot attribute utilization to a Xylem module.
- Sampling uses a fixed one-second interval and NVIDIA tooling only.
- `options.gpu_monitor` is rejected when `sandbox: true`; this example runs a
  local module.
- The summary aggregates the whole run. Use the timestamped journal samples to
  correlate a spike with module start and finish events.
