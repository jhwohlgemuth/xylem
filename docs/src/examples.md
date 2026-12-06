# Examples

The [`oci-local`](../../examples/oci-local/),
[`oci-local-registry`](../../examples/oci-local-registry/), and
[`oci-remote`](../../examples/oci-remote/) examples show digest-pinned OCI
artifact workflows. `oci-local` runs ORAS against a checked-in OCI image layout
directory without a registry; the same example includes an equivalent `.tar`
archive accepted by the same `oci-layout:` URI. `oci-local-registry` publishes
the layout to a local registry and uses Xylem's `oci://` registry acquisition.
`oci-remote` pulls a public artifact from Savannah.

The repository's [`examples/`](https://code.ornl.gov/research-enablement/xylem/-/tree/main/examples)
directory contains single-module and composed workflows.

Start with the offline smoke workflow. It uses only a checked-in POSIX shell
script and requires no environment manager, container runtime, or network:

```shell
cargo run --example offline-smoke
```

The equivalent CLI invocation uses automatic configuration discovery:

```shell
cd examples/offline-smoke
xylem run \
  --offline \
  --no-progress
```

The checked-in runnable examples below also have Cargo example targets, so they can be
run without spelling out a configuration path:

```shell
cargo run --example failure-logging
cargo run --example failure-policy
```

OCI workflow targets include:

```shell
cargo run --example oci-local        # local OCI layout bundle; no registry
cargo run --example oci-remote       # requires Savannah access
```

The local example can also run explicitly offline. From the repository root:

```shell
cd examples/oci-local
xylem run --offline --no-progress
```

Its configuration uses the directory form
`oci-layout:./module/bundle@sha256:<manifest-digest>`. Replace `bundle` with
`bundle.tar` to exercise the checked-in archive with the same manifest digest.
Both forms require ORAS but make no registry request. A dry-run validates the
reference without invoking ORAS:

```shell
xylem run --dry-run --offline --no-progress
```

The other runnable targets include:

```shell
cargo run --example offline-smoke
cargo run --example kitchensink
cargo run --example multi-module
cargo run --example python-with-conda
cargo run --example python-with-pixi
```

These targets work from any directory because they change into the workspace
root before reading the configuration. Listing `cargo run --example` without a
name shows every available target. They disable progress bars and pin the
verbose configuration dumps to `INFO` so the run reads as a workflow narrative;
set `XYLEM_LOG_LEVEL` to override the filter.

## Failure logging

The shell-only failure logging example runs four inputs through Prepare,
Validate, and Publish modules. Validation intentionally rejects `bravo` and
`delta`, while `alpha` and `charlie` finish the workflow. The command exits
with a failure status by design:

```shell
cargo run --example failure-logging
```

See the [example README](https://code.ornl.gov/research-enablement/xylem/-/blob/main/examples/failure-logging/README.md)
for a representative terminal transcript and the resulting module states.

## Failure policy

The shell-only failure policy example sets `batch: 1` and
`failure_policy: continue`. Its second input fails, but Xylem still admits and
runs the third input. The command exits with a failure status because the run
retains the failed input:

```shell
cargo run --example failure-policy
```

## GPU telemetry

The GPU telemetry example enables `options.gpu_monitor` and runs a local module
that samples an NVIDIA host before and after an optional CUDA workload. It
requires `nvidia-smi` on `PATH` and a POSIX shell. Python 3 with CUDA-enabled
PyTorch generates sustained GPU load; without it, the example waits briefly so
the one-second monitor still records host GPU activity.

```shell
cargo run --example gpu-telemetry
```

The console report lists the monitoring status and per-device average and peak
utilization and frame-buffer memory. Add `--reporter json --report-output
reports` to export the versioned summary, raw journal, and chartable
`<run-id>.gpu.jsonl` sample series. The journal keeps
one timestamped `gpu_sample` per second, while the summary aggregates the whole
run. Readings are device-wide, so shared hosts include activity from unrelated
processes. Monitoring is NVIDIA-only, uses a fixed one-second interval, and is
rejected in sandbox mode. See the
[example README](https://code.ornl.gov/research-enablement/xylem/-/blob/main/examples/gpu-telemetry/README.md)
for prerequisites, expected output, and evidence details.

## Multi-module

The multi-module example chains a Mamba Python module, Pixi Python module,
generic script module, and local binary module. Each stage reads the artifact
from the preceding stage and writes the next one. Install Mamba and Pixi, then
run:

```shell
cd examples/multi-module
xylem -vvvv run
```

## Kitchensink

The kitchensink example processes two inputs through Mamba-managed Conda, Pixi,
generic script, local binary, local OCI layout, and Docker modules. It also
demonstrates module-scoped variables, template-file loading, completion output
verification, and resume. Its Docker module uses an existing container and repository bind
mount; see the [kitchensink README](https://code.ornl.gov/research-enablement/xylem/-/blob/main/examples/kitchensink/README.md)
for setup.

```shell
cd examples/kitchensink
xylem -vvvv run
```

## Python with Pixi

The self-contained Python example demonstrates environment creation, variable
interpolation, and runs a Python module that prints a Polars DataFrame. Install
[Pixi](https://pixi.sh), then run it from the repository root:

```shell
cd examples/python-with-pixi
xylem -vvvv run
```

With Xylem installed:

```shell
xylem -vvvv run
```

The first execution creates the declared Pixi environment. Later executions
reuse it.

## Python with Conda

The Conda example creates the `example` environment from `environment.yml` and
runs the same interpolated module. Install
[Conda](https://docs.conda.io/projects/conda/en/latest/user-guide/install/),
then run it from the repository root:

```shell
cd examples/python-with-conda
xylem -vvvv run
```

## Geospatial pipelines

The atmospheric-correction, pansharpening, and orthorectification examples show
how ordered modules exchange paths through variables. Their module URIs are
deployment-specific placeholders and must be updated before use.

The
[`atmospheric_correction-pansharpening`](https://code.ornl.gov/research-enablement/xylem/-/tree/main/examples/atmospheric_correction-pansharpening)
variant removes Module O and includes the measured `module-a-p-v2` estimator,
`batch: 2`, and a 72 GiB memory budget. Its calibrated logical-input range and
pinned module revisions are documented in that example's README.
