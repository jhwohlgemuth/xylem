---
type: Plan
title: "Add an explicit Kubernetes workflow execution backend"
description: "Submit one complete Xylem run as a Kubernetes Job with a shared PVC, reconnectable lifecycle commands, durable run evidence, and a versioned runner contract."
created: "2026-09-30"
updated: "2026-12-24"
difficulty: high
impact: critical
package: [xylem-lib, xylem-cli, workspace]
tags: [feature, kubernetes, execution, job, pvc, orchestration, runner, release]
status: blocked
execution: phased
phase_budget_hours: 5
---

# Goal

Add Kubernetes as an explicit workflow execution target. A local Xylem CLI
acts as the trusted controller, submits one `batch/v1` Job for one complete
workflow run, observes its lifecycle, and renders the durable result written by
the in-cluster Xylem worker.

The first release preserves Xylem's current execution semantics:

- one run owns one journal and one ordered configuration;
- top-level inputs use the existing bounded rolling admission policy;
- modules remain sequential within one input;
- completion, resume, GPU monitoring, reporters, and exit-code selection keep
  their existing meanings;
- local execution remains the default and requires no kubeconfig, cluster, or
  Kubernetes executable at runtime;
- a Kubernetes run is explicit and never selected as a fallback.

Kubernetes is an execution target, not a new `ContainerRuntime` and not a
generic security boundary. Cluster scheduling determines where the Xylem
process runs. A later sandbox policy may constrain workflow-controlled
processes inside that target, but Kubernetes support must not claim controls
that an arbitrary cluster does not enforce.

# Non-goals

The first release does not:

- translate Docker, Podman, or Apptainer module declarations into Pods;
- run one Job per input or one Job per module;
- upload a local workspace into cluster-only storage;
- download artifacts through the Kubernetes API;
- add object-store staging;
- accept arbitrary Pod or Job manifest patches;
- add a CRD, operator, controller Deployment, Helm chart, or admission webhook;
- inject Kubernetes Secrets or ambient controller credentials into the worker;
- provide automatic workflow retries after a Pod or node failure;
- claim that a Pod, namespace, service account, or security context is a
  qualified sandbox;
- make Xylem's remote-source allowlist an egress `NetworkPolicy`;
- mount a host Docker or Podman socket into the worker;
- support a submitter that cannot access the same underlying shared filesystem
  as the configured PVC.

# Current evidence

Rechecked on 2026-12-22 at `89d7472`: no Rust source or manifest mentions
Kubernetes, execution plans are still v15, journals and summaries are still v14,
and the CLI definitions now live in `crates/xylem-cli/src/cli/mod.rs`. The
design evidence below was last reviewed in full on 2026-11-13.
Kubernetes operator demand, shared storage, cluster access, and image runners
still need owner-provided evidence before implementation starts.

- Run orchestration is split across preparation, execution, dispatch, executor,
  progress, and reporting modules. This is a useful composition seam, but
  execution still creates a local random run root and has no reusable
  controller/worker request boundary.
- `Config::run_workflow_recorded` and `Script::run_checked` execute on the local
  host. Working directories, local module URIs, input paths, completion paths,
  and report paths are therefore host paths.
- `ContainerEnvironment` wraps module commands in `docker exec`, `podman exec`,
  or `apptainer exec`. Managed Docker and Podman containers are created and
  inspected through local runtime CLIs. Adding `Kubernetes` to
  `ContainerRuntime` would leave path, storage, lifecycle, reporting, and
  concurrency behavior undefined.
- Managed containers are deduplicated by `(ContainerRuntime, name)`, prepared
  once per run, journaled as run-scoped resources, and cleaned after input
  dispatch. A Kubernetes Job cannot safely inherit this behavior through a
  new match arm.
- `ExecutionPlan` is deterministic and write-free, but v15 describes local
  acquisition, module commands, local containers, resume, GPU monitoring,
  memory admission, policy, timeout, context identity, and sandbox intent
  without an execution target.
- Journal/run-summary v14 retains selection, cancellation, sandbox lifecycle,
  atomic artifacts, memory evidence, and durable dashboard state. Kubernetes
  must allocate new plan and durable-state versions after the current
  accepted version allocation, preserving the current v15/v14 baseline instead
  of modifying current artifacts in place.
- `RunJournal` is append-only, flushed at every transition, and recovered into
  `RunSummary`. It is the correct authoritative worker result once its path is
  placed on durable shared storage.
- `RunWorkspace` owns a run root under the controller's temporary directory.
  That root cannot be assumed to exist in a Pod and has no controller/worker
  mapping contract.
- Dry-run intentionally performs no writes, network requests, process spawns,
  or runtime actions. Kubernetes dry-run must preserve that contract.
- The CLI exposes generated help as a checked-in contract. New target and
  lifecycle commands require regenerated snapshots and explicit tests.
- `RunCancellation`, managed child cancellation, and headless CLI signal
  handling are landed. Kubernetes still needs controller and worker signal
  lifecycle integration.
- The workspace publishes sandbox workload images, not a Kubernetes Xylem
  worker image or controller/worker protocol. The rigorously supported binary
  target remains Linux amd64; Kubernetes would deliberately add Linux amd64
  and arm64 worker images.
- OCI, OpenShell, and Docker Sandbox providers now distinguish the outer
  isolation session from application containers. Kubernetes target types must
  remain separate from `ContainerEnvironment` and sandbox provider policy.
- Run IDs are ten characters from `nanoid`'s `SAFE` alphabet
  (`crates/xylem-cli/src/commands/run/preparation.rs`), which includes uppercase
  letters, `_`, and `-`. Such an ID is not always a valid label value, because
  one can start or end with `_` or `-`, and it is not a valid DNS name.
- Nothing in Xylem stops a command inside a container when its client process is
  killed, so local cancellation does not prove in-Pod cleanup.
- No Kubernetes target/profile/protocol module, kube client dependency,
  controller, worker, runner image, or Kind fixture has landed. The existing
  phase sequence remains wholly active.

# Core decisions

## One Job represents one complete run

Use one Kubernetes Job with one worker container for the complete Xylem run.
The worker executes the existing input scheduler and module sequence inside
the Pod.

This keeps one journal owner, preserves run-wide monitoring and fail-fast
semantics, and avoids distributed journal aggregation. One-Job-per-input and
one-Job-per-module designs would need idempotent distributed retries, artifact
handoffs, cross-Job completion state, and a new scheduling contract; they are
deferred.

The Job contract is fixed:

- `apiVersion: batch/v1`;
- `completions: 1`;
- `parallelism: 1`;
- Pod `restartPolicy: Never`;
- Job `backoffLimit: 0`;
- no automatic workflow retry;
- one Xylem worker container;
- one configured PVC mounted read-write;
- read-only ConfigMap, Secret, host-path, runtime-socket, and device mounts are
  not generated by Xylem v1.

Kubernetes documents that a Job can sometimes start the same program more than
once even with one completion and one parallel Pod. The shared run directory
therefore carries an execution lock; scheduler settings alone are not treated
as exactly-once execution. See the upstream
[Job execution model](https://kubernetes.io/docs/concepts/workloads/controllers/job/).

## The controller and worker use the same PVC-backed filesystem

Require an operator-provisioned PVC and a shared filesystem visible to both
the submitting host and the Job. An operator profile defines one canonical host
root and its Pod mount root.

The controller reads, validates, and writes run files through the host root.
The worker reads and writes the same files through the Pod root. No artifact is
encoded into a ConfigMap, log stream, annotation, or termination message.

This choice is intended for large research data. It avoids API-streamed tar
archives, ConfigMap size limits, result truncation, and a second data-transfer
protocol. Kubernetes Volumes provide storage whose lifetime is independent of
one container instance; PVC provisioning and durability remain operator
responsibilities. See the upstream
[volume documentation](https://kubernetes.io/docs/tasks/configure-pod-container/configure-volume-storage/).

## Cluster authority lives in an operator profile

Do not place kubeconfig context, namespace, service account, PVC, node
placement, or runner-image authority in workflow configuration. A workflow is
portable input; the target profile is trusted operator input.

The CLI selects the profile explicitly. Workflow configuration cannot broaden
the profile, substitute another image, request a service-account token, add
mounts, or weaken the generated security context.

## Kubernetes is not a sandbox claim

Generate conservative Pod defaults, record them in the plan, and document what
they do. Do not claim that those defaults enforce tenant isolation, egress
rules, disk quotas, artifact safety, or protection from a compromised node.

The execution target and sandbox policy remain orthogonal:

```text
workflow semantics
  -> execution target: local | kubernetes
  -> optional sandbox policy inside that target
  -> process runner
```

A future sandbox implementation may qualify a particular cluster profile. The
initial Kubernetes target advertises scheduling and process-placement
capabilities only.

## Support Kubernetes 1.31 and newer

Use only stable `core/v1`, `batch/v1`, and authorization APIs available in
Kubernetes 1.31. Test the minimum version and the newest supported upstream
release. Do not use alpha or beta fields, restartable sidecars, Indexed Jobs,
custom scheduling APIs, or a CRD.

The live preflight rejects an API server below 1.31. A newer server is accepted
when discovery confirms the required stable resources. The compatibility claim
is wire/API compatibility, not a promise that every CSI driver, scheduler,
network plugin, or admission policy behaves identically.

# User-facing contract

## Run target selection

Add a closed execution-target enum:

```text
local
kubernetes
```

`local` is the default. The explicit Kubernetes invocation is:

```shell
xylem run \
  --target kubernetes \
  --kubernetes-profile ./kubernetes-target.yaml \
  --config ./config.json
```

Add `--detach` only to `run`:

```shell
xylem run \
  --target kubernetes \
  --kubernetes-profile ./kubernetes-target.yaml \
  --config ./config.json \
  --detach
```

CLI validation rules:

- `--kubernetes-profile` is required exactly when `--target kubernetes` is
  selected;
- `--detach` is valid only for Kubernetes;
- `--env` is rejected for Kubernetes in the first release;
- existing workflow options retain their precedence and are serialized into
  the worker request after resolution;
- `--artifact-output`, `--report-output`, the configuration path, and every
  other known host path must satisfy the workspace mapping rules;
- `--dry-run` parses and validates the profile but performs no API call and
  creates no run directory;
- `--no-progress` affects the controller presentation and is always applied to
  the non-interactive worker;
- the selected reporters are rendered by the controller after it validates the
  shared journal; the worker does not compete for controller stdout.

## Lifecycle commands

Add a top-level `kubernetes` command with these subcommands:

```shell
xylem kubernetes check --profile PROFILE
xylem kubernetes status RUN_ID --profile PROFILE
xylem kubernetes logs RUN_ID --profile PROFILE
xylem kubernetes logs RUN_ID --profile PROFILE --follow
xylem kubernetes cancel RUN_ID --profile PROFILE
```

Behavior:

- `check` validates the local profile and mapping, connects to the selected
  cluster, verifies its version, resolves the namespace, verifies the PVC, and
  checks required caller permissions. It does not create a Job.
- `status` reads the shared request/result when present, queries the labeled
  Job and Pods when they still exist, and returns one stable state:
  `submitted`, `pending`, `running`, `succeeded`, `failed`, `cancelled`, or
  `unknown`.
- `logs` selects every Pod carrying the exact run-ID label. A normal run has
  one Pod; multiple Pods are shown with Pod prefixes in stable creation order.
- `logs --follow` reconnects from the last observed timestamp/resource without
  silently dropping the transition to a replacement or duplicate Pod.
- `cancel` is idempotent. It records controller cancellation intent in the
  shared run record, deletes the Job with foreground propagation, observes the
  configured termination grace period, and reports the final shared result if
  the worker produced one.
- Cancelling a terminal run does not rewrite its result.
- If the Job TTL has removed Kubernetes objects, `status` still reports the
  validated durable result from the shared run directory.

Attached `run` submits, follows logs, waits for a terminal result, renders the
summary, and returns the worker exit code. A controller network failure or
process crash does not delete the Job. An explicit interrupt of an attached run
requests cancellation; users who want disconnect-tolerant operation select
`--detach`.

## Operator profile schema

Use strict YAML with this initial shape:

```yaml
api_version: xylem.ornl.gov/v1alpha1
kind: KubernetesTarget
context: research-cluster
namespace: xylem
runner:
  image: registry.example/xylem-runner@sha256:0123456789abcdef...
  image_pull_secrets:
    - research-registry
  service_account_name: xylem-runner
workspace:
  claim: xylem-workspace
  host_root: /shared/xylem
  mount_root: /workspace
resources:
  requests:
    cpu: "1"
    memory: 1Gi
  limits:
    cpu: "4"
    memory: 8Gi
    nvidia.com/gpu: "1"
scheduling:
  node_selector:
    accelerator: nvidia
  tolerations:
    - key: accelerator
      operator: Equal
      value: nvidia
      effect: NoSchedule
  priority_class_name: research-batch
  runtime_class_name: null
job:
  active_deadline_seconds: 86400
  termination_grace_period_seconds: 30
  ttl_seconds_after_finished: 86400
```

Required fields:

- `api_version`, exactly `xylem.ornl.gov/v1alpha1`;
- `kind`, exactly `KubernetesTarget`;
- `runner.image`, including an OCI digest;
- `workspace.claim`;
- `workspace.host_root`;
- `workspace.mount_root`.

Defaults:

- `context`: the active kubeconfig context;
- `namespace`: the context namespace, then `default`;
- `runner.image_pull_secrets`: empty;
- `runner.service_account_name`: namespace default service account;
- `resources.requests` and `resources.limits`: empty;
- `scheduling.node_selector` and `scheduling.tolerations`: empty;
- priority and runtime class: absent;
- `job.active_deadline_seconds`: absent;
- `job.termination_grace_period_seconds`: 30;
- `job.ttl_seconds_after_finished`: 86400.

Validation:

- deny unknown fields at every level;
- reject empty names and values;
- validate namespace, claim, service account, Secret, priority-class,
  runtime-class, label, and toleration fields with Kubernetes syntax;
- validate resources as Kubernetes quantities without changing their string
  representation;
- require non-zero positive time values;
- require `mount_root` to be an absolute, normalized, non-root POSIX path;
- canonicalize `host_root`, require it to be a directory, and reject a symlink
  or special-file root;
- require the runner image to contain exactly one digest and reject tag-only
  images;
- compute a deterministic digest of the canonical profile, excluding no
  fields because credentials are referenced by name rather than embedded;
- never accept inline kubeconfig credentials or registry tokens.

The profile intentionally omits affinity, topology-spread constraints,
host networking, host namespaces, devices, arbitrary volumes, env vars,
container commands, probes, security-context overrides, and PodSpec patches.
Add a field only after a concrete scheduling requirement and merge policy are
defined.

## Runner compatibility contract

The controller writes a versioned request and launches the same Xylem binary in
worker mode:

```text
xylem __kubernetes-worker --request /workspace/.xylem/kubernetes/<run-id>/request.json
```

The hidden command is an implementation protocol, not a user-facing workflow
API. The request contains:

- protocol version;
- exact controller Xylem version;
- run ID;
- canonical profile digest;
- mapped configuration path;
- mapped run root, artifact root, report root, journal path, and result path;
- the resolved ordered input set;
- resolved CLI-over-configuration booleans and lists;
- thread and batch limits;
- reporter-independent execution options;
- expected static-plan digest, excluding filesystem observations that may
  legitimately change before the worker starts;
- Kubernetes namespace, Job name, runner image digest, and PVC claim.

The worker rejects a request unless its Xylem version and protocol version
match exactly. It never reads kubeconfig or calls the Kubernetes API.

# Path and storage contract

## Run-directory layout

Every real submission owns this durable directory:

```text
<host_root>/.xylem/kubernetes/<run-id>/
├── config.json
├── request.json
├── submission.json
├── worker.lock/
├── journal.jsonl
├── result.json
└── work/
```

The same directory appears to the worker beneath `mount_root`.

- `config.json` is the flattened, canonical, Pod-path configuration.
- `request.json` is immutable once the Job is created.
- `submission.json` is an atomic controller-owned record of API identity,
  submission time, cancellation intent, and the last observed Job/Pod state.
- `worker.lock/` is acquired with atomic directory creation before any workflow
  side effect.
- `journal.jsonl` is the existing authoritative workflow journal.
- `result.json` is written atomically after journal finalization and contains
  protocol version, run ID, terminal status, stable exit code, journal path,
  bounded error text, and completion timestamp.
- `work/` replaces the worker's operating-system temporary run root and holds
  acquired modules and preparation state.

Do not automatically delete this directory when the Job TTL expires. Artifact
and run-data retention are shared-storage policy, distinct from Kubernetes
object cleanup.

## Mapping algorithm

Implement host-to-Pod and Pod-to-host mapping as pure component-aware
functions.

For an existing host source:

1. canonicalize `host_root` and the source;
2. reject special files and symlink escapes;
3. strip the exact root by path components;
4. append the relative components to normalized `mount_root`;
5. preserve the source's file/directory role in the plan.

For a future output:

1. resolve it according to the existing configuration and CLI precedence;
2. lexically normalize it without requiring the final file to exist;
3. canonicalize the nearest existing parent;
4. reject traversal or a parent outside `host_root`;
5. map the remaining components beneath `mount_root`.

Apply mapping to:

- the root configuration and every resolved local configuration source;
- local script and binary module URIs;
- path-based input directories and their discovered entries;
- absolute values supplied through input lists or `--input`;
- workflow output and CLI artifact/report output;
- completion markers and output patterns after expansion;
- template paths and module working directories;
- the generated run root and all protocol files.

Preserve relative and non-path input values literally. Treat an absolute input
value as a filesystem path: it must map beneath `host_root` or validation
fails. Preserve remote URIs unchanged.

Dry-run builds the host plan and projected Pod plan in memory. It must expose
both sides of each mapping without canonicalizing a non-existent output leaf,
writing the canonical configuration, or contacting the cluster.

# Plan, journal, and result schemas

## Next execution-plan version

Add a required `target` object to every plan.

Local:

```json
{
  "backend": "local"
}
```

Kubernetes:

```json
{
  "backend": "kubernetes",
  "namespace": "xylem",
  "job_name_prefix": "xylem-workflow-",
  "profile_digest": "sha256:...",
  "runner_image": "registry.example/xylem-runner@sha256:...",
  "workspace_claim": "xylem-workspace",
  "host_root": "/shared/xylem",
  "mount_root": "/workspace",
  "resources": {
    "requests": {},
    "limits": {}
  },
  "scheduling": {},
  "job": {
    "active_deadline_seconds": null,
    "termination_grace_period_seconds": 30,
    "ttl_seconds_after_finished": 86400
  }
}
```

The dry-run plan omits a random run ID, concrete Job name, Pod identity, and
live server observations so repeated planning remains deterministic.

Retain the existing containers array. Kubernetes validation requires it to be
empty for every selected module and emits a module-qualified error otherwise.

Allocate the next execution-plan version at implementation time and make it the
only supported runtime plan schema. Retain older schema documents as historical
references while removing superseded readers.

## Next journal and run-summary version

Extend run metadata and recovered summary with target evidence:

- backend;
- profile digest;
- namespace;
- concrete Job name;
- runner image digest;
- workspace claim;
- Kubernetes server version observed by the controller;
- Pod name and UID supplied by the downward API;
- worker protocol and Xylem version.

Local runs record `backend: local` and no Kubernetes fields. Kubernetes worker
events remain ordinary module, input, container, completion, and GPU events;
do not duplicate Kubernetes watch events into the append-only workflow
journal. Controller observations belong in `submission.json`.

Allocate the next journal/run-summary version from the then-current durable
contract. Preserve bounded error behavior
and never record kubeconfig content, access tokens, registry credentials, or
credential-bearing URLs.

# Controller architecture

## Native Kubernetes client

Use the Rust `kube` client rather than a `kubectl` subprocess. Kubernetes lists
`kube-rs` as a community-maintained client, so its version, feature set, and
transitive dependencies require explicit ownership and audit. See
[Kubernetes client libraries](https://kubernetes.io/docs/reference/using-api/client-libraries/).

Keep API-client dependencies in `xylem-cli`. `xylem-lib` owns only
API-independent target/profile/plan/protocol types.

Enable only the features required for:

- kubeconfig loading and context selection;
- rustls TLS;
- stable typed `core/v1`, `batch/v1`, version, and authorization resources;
- list/get/create/watch/delete and streaming Pod logs.

Do not enable controller-runtime, CRD derive, admission, WebSocket exec,
port-forward, OAuth flows, or OpenSSL unless a supported authentication path
proves they are required. Use a current-thread Tokio runtime at the synchronous
CLI boundary; do not introduce a second long-lived application runtime.

Support kubeconfig client certificates, bearer tokens, and exec credential
plugins. Respect standard kubeconfig path selection. Do not invent a separate
credential store.

## Internal client boundary

Define an internal client trait around the exact operations Xylem uses:

- discover server version;
- perform self-access reviews;
- get namespace and PVC;
- create/get/watch/delete Job;
- list/get/watch Pods by exact labels;
- stream one Pod's logs;
- read terminal container state and scheduling events needed for diagnostics.

Production uses the native adapter. Unit and CLI tests use a deterministic fake
that can inject watch closure, resource-version expiry, duplicate Pods,
permission denial, scheduling failure, image-pull failure, Job deletion, and
network interruption.

## Preflight

Real submission performs these checks before writing `request.json` or creating
a Job:

1. load and validate the profile;
2. validate and canonicalize the local shared root;
3. connect through the selected kubeconfig context;
4. require server minor version 31 or newer;
5. resolve and read the namespace;
6. read the PVC and require `Bound` phase;
7. verify the controller identity can create/get/watch/delete Jobs and
   get/list/watch Pods and Pod logs in that namespace;
8. validate that no selected module declares a module container;
9. validate and plan all host-to-Pod paths;
10. create the durable run directory and protocol files;
11. create the Job with server-side collision protection.

Do not treat self-access review as permanent authorization. Every API failure
still returns a typed operation and resource context.

If filesystem creation succeeds and Job creation fails, write a terminal
submission failure to `submission.json`, do not create a workflow journal, and
retain the run directory for diagnosis. A repeated submission never adopts or
overwrites a foreign Job with the same name.

# Job specification

## Identity and ownership

Derive a DNS-safe name from the configured workflow ID or configuration stem
plus the random run ID. Enforce Kubernetes length limits after normalization.
Normalization must not make two run IDs collide: lowercasing a `SAFE` ID alone
loses information. Either give Kubernetes runs an ID from a lowercase
alphanumeric alphabet or add a short digest of the original ID. K8S-07 owns that
choice, and the `run-id` label must select exactly one run.

Apply stable labels:

```text
app.kubernetes.io/name=xylem
app.kubernetes.io/component=workflow-runner
app.kubernetes.io/managed-by=xylem
xylem.ornl.gov/run-id=<run-id>
xylem.ornl.gov/version=<sanitized-version>
xylem.ornl.gov/profile=<short-profile-digest>
```

Use exact run-ID and Job UID selectors when following Pods. Never delete a
resource that lacks the expected managed-by, run-ID, and profile labels.

Set `ttlSecondsAfterFinished` from the profile. The upstream TTL controller
removes the Job and dependent Pods after the configured terminal retention
period; shared run data remains. See
[TTL-after-finished](https://kubernetes.io/docs/concepts/workloads/controllers/ttlafterfinished/).

## Container and Pod security defaults

Generate these non-configurable defaults:

- Pod and container `runAsNonRoot: true`;
- `allowPrivilegeEscalation: false`;
- drop all Linux capabilities;
- `seccompProfile.type: RuntimeDefault`;
- read-only container root filesystem;
- no privileged mode;
- no host PID, IPC, network, users, devices, or runtime sockets;
- `automountServiceAccountToken: false`;
- explicit `terminationGracePeriodSeconds`;
- writable memory- or disk-backed `emptyDir` mounts for `/tmp` and the runner
  home/cache only;
- PVC mounted once at `mount_root` read-write;
- worker command and arguments generated by Xylem, never supplied by the
  workflow or profile.

The optional service account still affects admission and image-pull policy,
but its API token is not mounted. Image pull Secret names are references only;
their contents never pass through Xylem.

These are defense-in-depth defaults, not a sandbox claim. Admission may make
them stricter. If admission rejects the Job, surface the exact API status and
do not weaken the spec automatically.

## Resources and scheduling

Copy validated resource requests and limits without interpreting business
meaning. This supports standard CPU/memory/ephemeral-storage quantities and
extended resources such as `nvidia.com/gpu`.

Copy only the typed scheduling subset:

- node selector;
- tolerations;
- priority class name;
- runtime class name.

The execution plan records this effective subset. Admission-time mutation is
outside Xylem's control; the controller records returned Job/Pod identity but
does not claim that the submitted and admitted PodSpecs are identical.

`--threads` and `options.batch` retain their Xylem meanings. Do not derive them
from CPU requests or silently clamp them. Documentation must tell operators to
configure consistent values.

## Offline behavior

When Xylem's resolved offline option is true:

- set runner `imagePullPolicy: Never`;
- preserve existing rejection of remote acquisition;
- do not claim the cluster itself is network-isolated;
- fail clearly when the digest-pinned runner image is not already present on a
  scheduled node.

When offline is false, use `IfNotPresent`. Never use `Always` with a digest.

# Worker lifecycle

## Exactly-one run claim

Before creating the journal, the worker atomically creates `worker.lock/` and
writes its Pod name, UID, and start time inside it.

- The winner validates the request, creates the journal, and executes.
- A second Pod never runs workflow code. It waits for a valid `result.json`
  until the Job deadline or a bounded duplicate-worker timeout, then exits with
  the recorded status.
- If the winner disappears without a result, the duplicate fails closed. It
  does not take over an ambiguous partial run.
- The controller reports a missing-result infrastructure failure and leaves the
  journal/work directory for `--resume` or manual diagnosis.

This contract assumes atomic directory creation and rename on the shared
filesystem. Document that storage requirement and exercise it in integration
tests.

## Execution

The winning worker:

1. reads immutable `request.json` and canonical `config.json`;
2. verifies protocol, exact Xylem version, run ID, profile digest, and expected
   static-plan digest;
3. verifies its downward-API Job/Pod identity matches the request labels;
4. sets its explicit run/work/journal paths from the request;
5. creates the current-version journal with Kubernetes target evidence;
6. verifies requirements inside the runner image;
7. acquires and prepares selected modules inside the shared work directory;
8. starts GPU monitoring when requested;
9. dispatches the resolved inputs through the existing batch/thread scheduler;
10. finalizes container-free workflow state, monitoring, and journal;
11. writes `result.json` with a temporary file, flush, sync, and atomic rename;
12. exits with the stable Xylem exit code recorded in the result.

The worker never renders a JSON reporter to Kubernetes logs as the durable
result. Logs are diagnostics; the shared journal and result are authoritative.

## Termination and cancellation

Install a worker cancellation token and handle Pod termination:

- on `SIGTERM`, stop admitting inputs;
- terminate and reap owned child processes through the process-execution
  contract;
- stop GPU monitoring;
- transition active input/module state to interrupted or failed according to
  the journal vocabulary;
- finalize an interrupted run when the grace period permits;
- atomically write the interrupted result;
- exit before Kubernetes sends `SIGKILL`.

If the process cannot finalize before the grace period, journal recovery and
the controller's Pod terminal state expose the interruption. Do not fabricate
a succeeded or cleanly cancelled result.

# Existing feature interactions

## Module containers

Reject every selected inline or file-backed template that resolves to a
`ContainerEnvironment`, whether managed or external. Report the qualified
module path and runtime before submission.

Do not:

- invoke Docker, Podman, or Apptainer inside the runner;
- mount a runtime socket;
- create sidecars from module declarations;
- reinterpret `container.name` as a Pod or container name;
- silently ignore the declaration.

A future module-image design needs its own plan covering Pod composition,
per-module images, environment managers, shared volumes, command dispatch,
readiness, and reporting.

## Requirements and environments

Run `verify_requirements` in the worker, because the runner image—not the
controller host—owns executable availability.

The reference image supplies only its documented baseline. Conda, Mamba, Pixi,
Poetry, NVIDIA tools, and domain applications require a custom compatible
image. Virtual-environment preparation continues in the worker's shared work
directory and writable home/cache.

## Remote acquisition and allowed hosts

The controller resolves reusable configuration modules before it writes the
flattened canonical configuration. Executable module acquisition remains a
worker operation.

`options.allowed` continues to constrain Xylem's own HTTP/Git source handling.
It does not create or verify Pod DNS, IP, port, protocol, redirect, private
network, or metadata-endpoint policy. Namespace/network policy is an operator
responsibility until a qualified sandbox backend can enforce and attest it.

Private remote credentials are unsupported in the first Kubernetes release.
Do not forward ambient controller environment variables, SSH agents, home
directories, kubeconfig credentials, or dotenv values.

## Resume and completion

Resolve the ordered input set on the controller and persist it in the request.
The worker uses that exact list rather than rediscovering a changing directory.

The controller's dry-run may inspect completion through host paths. Before
execution, the worker rebuilds the mapped plan and validates its digest. A
changed configuration, input list, module template, variables, or completion
declaration fails closed. Output existence may legitimately change between
planning and execution; the worker performs the authoritative resume
inspection immediately before module execution and records the final decision.

## GPU monitoring

The existing explicit GPU-monitor option is forwarded to the worker. The
worker owns `nvidia-smi` discovery and samples because only the scheduled Pod
has the effective device assignment.

Xylem does not automatically enable GPU monitoring from an extended-resource
request and does not automatically request a GPU from `--gpu-monitor`. The
profile and workflow option must both be configured intentionally. Missing
GPU tooling retains the existing typed monitoring failure behavior.

# Failure and exit semantics

Classify failures by stage:

- profile/configuration/path errors: usage or data errors before API access;
- kubeconfig/authentication/RBAC/API availability: unavailable errors;
- namespace/PVC/preflight failures: unavailable with exact resource context;
- durable run-directory creation: cannot-create or I/O errors;
- Job admission or scheduling: unavailable;
- image pull and startup: unavailable;
- worker protocol/version mismatch: configuration/software error;
- worker requirement/preparation failure: existing unavailable classification;
- module failure: existing software classification;
- deadline, eviction, OOM, signal, cancellation, or missing result: typed
  infrastructure/interrupted outcomes with Pod termination context;
- controller reporting failure after a valid worker result: preserve the
  worker failure as primary and attach reporting failure as secondary.

Attached mode returns the worker's recorded exit code when `result.json` and
the journal validate. If no trustworthy result exists, derive a controller exit
code from the Job/Pod failure category and state that workflow completion is
unknown.

Never infer success solely from Job `Complete`; require a valid matching result
and recoverable finalized journal. Never infer workflow failure solely from a
lost log stream.

# Reference runner image

Publish an OCI manifest list for Linux amd64 and arm64 with every Xylem release.

The reference image contains:

- the exact release's static Xylem binary;
- a POSIX shell;
- Git;
- CA certificates;
- a numeric non-root user and group;
- an empty non-root home directory;
- OCI labels for source revision, Xylem version, worker protocol, licenses, and
  documentation.

It does not contain:

- Docker, Podman, Apptainer, containerd, or a runtime socket;
- Conda, Mamba, Pixi, Poetry, CUDA, or `nvidia-smi`;
- kubeconfig, service-account tokens, registry credentials, or SSH keys;
- example data or a writable application root.

Build each architecture from the corresponding static binary in a pinned
minimal base. Run as the non-root user in the image metadata. Publish:

- per-architecture digests;
- the manifest-list digest;
- an SBOM;
- provenance tying the image to the release commit and binary checksums;
- a sample profile pinned to the manifest-list digest.

Profiles may select a custom image. Compatibility requires the exact Xylem
version, worker protocol, non-root/read-only-root behavior, and documented
writable paths. The controller does not probe an image by launching an
untracked Pod; incompatibility fails in the versioned worker handshake.

# Project code boundaries

## Update

- CLI command definitions, main dispatch, generated help, and run
  orchestration.
- Configuration/planning types and semantic validation needed for target
  selection, mapped plans, and module-container rejection.
- Journal metadata, recovery, reporters, and newly versioned schemas.
- Workspace and CLI manifests, lockfile, dependency policy, Makefile, and
  GitLab CI.
- Architecture, CLI, configuration, module, examples, release, and operator
  documentation.
- Existing CLI, plan, journal, and workflow tests where the target becomes a
  required field or orchestration is extracted.

## Create

- API-independent execution-target, Kubernetes profile, path-mapping,
  request/result, and plan-evidence modules in `xylem-lib`.
- Native Kubernetes adapter and controller lifecycle modules in `xylem-cli`.
- Fake Kubernetes client and API fixtures.
- Versioned execution-plan and run-summary schemas.
- Reference runner Containerfile/build scripts and multi-architecture release
  metadata.
- Kind fixtures for shared storage, namespace, Role/RoleBinding, PVC, success,
  failure, cancellation, and duplicate-worker cases.
- A Kubernetes operator guide and runnable offline-smoke example profile.

## Delete

- Superseded execution-plan, journal, and summary readers and successful
  compatibility fixtures when the new versions become current. Retain prior
  schema documents as historical references.

Local execution and existing container runtimes remain supported on their
current path.

# Dependencies and coordination

## Prerequisites

- The immutable run context, lossless process results, timeouts, managed child
  cancellation/reaping, execution-plan v15, and journal/run-summary v14 are
  landed baselines. Preserve those contracts and allocate later schema versions
  serially: GPU-04 takes v16/v15, so K8S-08 takes v17/v16.
- K8S-01 still needs an operator-owned cluster, shared PVC/filesystem, accepted
  demand/authentication, and image publication path. No operator evidence or
  Kubernetes target/profile/client/worker/Kind implementation was found.
- Kubernetes-specific request injection, worker execution, and signal handling
  remain K8S-03/12/13/14 outcomes; existing local cancellation does not complete them.
- Coordinate kube-rs/Tokio additions under the manifest lock and existing
  dependency-security policy, after SEC-09 restores the dependency gate.

All nineteen K8S phases remain. No cluster tests or current upstream support
qualification were run; the proposed 1.31 floor is a plan decision, not a claim
that an upstream-maintained 1.31 release or qualified Xylem backend exists.

## Relationship to sandboxing

The landed sandbox runtime and Kubernetes target do not replace one another:

- Kubernetes target chooses where the Xylem engine runs.
- Sandbox policy chooses how workflow-controlled work is constrained.

Preserve the current sandbox policy, provider, lifecycle, and evidence
contracts while adding target evidence. Do not make Kubernetes implement the
sandbox provider trait unless a later cluster-profile qualification plan
defines enforceable capabilities.

## Delivery dependency

Default fake-client tests can land with ordinary unit/CLI CI. Required Kind and
multi-architecture image jobs consume the repaired CI/release pipeline and its
immutable release identity. Do not publish a reference image from an untagged,
unverified binary.

# Recommendation

Do not start the controller or worker implementation yet. First confirm an
operator-owned shared filesystem and cluster, accepted Kubernetes demand,
required authentication, and an image publication path through K8S-01.
Pure profile, mapping, protocol, and Job construction work may begin
only with those deployment assumptions recorded.

# Execution phases

The following phases have one primary integration lock each. A blocked phase
names its missing external evidence; waiting for a host, reviewer, or CI queue
does not consume its five active hours. A newly found defect receives a separate
bounded repair phase instead of expanding a phase below.

## K8S-01 — Qualify operator demand and shared storage

- Status: blocked
- Budget: 5 active hours maximum
- Prerequisites: an operator-owned cluster, Kubernetes 1.31+ access, shared filesystem/PVC, and named first deployment owner
- Exact write set: operator cluster and PVC, `docs/src/kubernetes.md`
- Primary integration lock: Kubernetes deployment assumptions
- Outcome: Record accepted authentication, atomic filesystem semantics, target storage class, image path, and operator demand.
- Focused validation: controller- and Pod-side create/rename probe on the intended shared volume and read-only API discovery.
- Handoff: Record cluster/version/storage evidence and decisions; remove K8S-01 only after the deployment assumptions are accepted.

## K8S-02 — Pin a native client and prove its supported builds

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-01 and SEC-09
- Exact write set: `Cargo.toml`, `Cargo.lock`, `crates/xylem-cli/Cargo.toml`, `deny.toml`
- Primary integration lock: manifest
- Outcome: A kube-rs/k8s-openapi/Tokio combination supports the required stable APIs, MSRV, musl, Windows controller build, and accepted authentication.
- Focused validation: feature-tree and audit review plus Linux musl and Windows checks; record dependency count, build time, and binary size.
- Handoff: Record selected versions and cost evidence; remove K8S-02 after the dependency/security review passes.

## K8S-03 — Extract a reusable local run request

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-02
- Exact write set: `crates/xylem-cli/src/commands/run/mod.rs`, `crates/xylem-cli/src/commands/run/preparation.rs`, `crates/xylem-cli/src/commands/run/execution.rs`
- Primary integration lock: run orchestration
- Outcome: Local execution accepts an explicit immutable request, injected run identity, workspace, and cancellation handle without changing local behavior.
- Focused validation: focused local CLI/workflow tests and output snapshots.
- Handoff: Record the reusable boundary and local regression result; remove K8S-03 when accepted.

## K8S-04 — Model target and operator profile

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-01 and K8S-03
- Exact write set: `crates/xylem-lib/src/lib.rs`, `crates/xylem-lib/src/kubernetes/mod.rs`, `crates/xylem-lib/src/kubernetes/profile.rs`, `crates/xylem-lib/src/config/validation.rs`
- Primary integration lock: configuration
- Outcome: Strict target and profile types validate digest images, namespace, PVC, resources, and scheduling inputs.
- Focused validation: pure profile parsing, defaults, unknown fields, canonical hash, and unsupported-module tests.
- Handoff: Record the accepted profile contract; remove K8S-04 when accepted.

## K8S-05 — Map host and Pod paths safely

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-04
- Exact write set: `crates/xylem-lib/src/kubernetes/mod.rs`, `crates/xylem-lib/src/kubernetes/paths.rs`, `crates/xylem-lib/src/kubernetes/tests.rs`
- Primary integration lock: workspace path mapping
- Outcome: Host/PVC paths map to Pod paths only under the configured roots, with reverse mapping for durable evidence.
- Focused validation: root, nested, sibling-prefix, `..`, symlink, non-UTF-8, missing-leaf, and reverse-mapping cases.
- Handoff: Record accepted mapping examples and rejected paths; remove K8S-05 when accepted.

## K8S-06 — Persist the controller/worker protocol

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-05
- Exact write set: `crates/xylem-lib/src/kubernetes/mod.rs`, `crates/xylem-lib/src/kubernetes/protocol.rs`, `crates/xylem-lib/src/kubernetes/tests.rs`
- Primary integration lock: worker protocol
- Outcome: Strict v1 request, submission, and result files persist atomically and reject wrong identity, version, digest, or partial content.
- Focused validation: protocol round trips, concurrent replacement, mismatched identity, truncation, and duplicate-claim fixtures.
- Handoff: Record the accepted wire contract; remove K8S-06 when accepted.

## K8S-07 — Build deterministic plans and Jobs

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-05 and K8S-06
- Exact write set: `crates/xylem-lib/src/plan.rs`, `crates/xylem-lib/src/kubernetes/mod.rs`, `crates/xylem-lib/src/kubernetes/job.rs`, `crates/xylem-lib/src/kubernetes/tests.rs`
- Primary integration lock: Kubernetes plan construction
- Outcome: Pure plan and Job construction render deterministic target/path evidence without writes or API calls.
- Focused validation: Job names and labels for run IDs with uppercase, `_`, and leading or trailing punctuation; Job spec snapshots for default, resources, GPU, offline, scheduling, deadline, and security contexts; dry-run purity tests.
- Handoff: Record rendered examples and rejected inputs; remove K8S-07 when accepted.

## K8S-08 — Version durable target evidence

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-07 and GPU-04
- Exact write set: `crates/xylem-lib/src/plan.rs`, `crates/xylem-lib/src/journal/mod.rs`, `crates/xylem-lib/src/run/store.rs`, `crates/xylem-tui/src/lib.rs`, `crates/xylem-cli/src/commands/run/reporting.rs`, `docs/schema/execution-plan-v17.schema.json`, `docs/schema/run-summary-v16.schema.json`
- Primary integration lock: run state
- Outcome: Local and Kubernetes artifacts carry target, profile, image, Job, PVC, and Pod evidence without credentials.
- Focused validation: current-version round trips, recovery, old-version rejection, and local default regression tests.
- Handoff: Record version and reader coverage; remove K8S-08 when accepted.

## K8S-09 — Register the target and write-free dry-run

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-07 and K8S-08
- Exact write set: `crates/xylem-cli/src/cli/mod.rs`, `crates/xylem-cli/src/main.rs`, `crates/xylem-cli/src/commands/mod.rs`, `crates/xylem-cli/src/commands/kubernetes/mod.rs`, `crates/xylem-cli/src/commands/kubernetes/tests.rs`, `docs/src/generated/xylem-help.txt`, `docs/src/generated/xylem-run-help.txt`
- Primary integration lock: CLI
- Outcome: Explicit target selection and dry-run render deterministic plans without creating a run directory or contacting Kubernetes.
- Focused validation: CLI parsing, local-default regression, generated help, and write-free dry-run tests.
- Handoff: Record the exposed target contract; remove K8S-09 when accepted.

## K8S-10 — Preflight and submit one Job

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-02 and K8S-09
- Exact write set: `, `crates/xylem-cli/src/commands/kubernetes/tests.rs`
- Primary integration lock: Kubernetes controller
- Outcome: Native client validates server, namespace, PVC, RBAC, profile, and paths before creating exactly one owned Job.
- Focused validation: fake-client denied/missing-resource cases, foreign-name conflict, and idempotent submission.
- Handoff: Record preflight and submitted-identity evidence; remove K8S-10 when accepted.

## K8S-11 — Reconnect status and logs

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-10
- Exact write set: `crates/xylem-cli/src/cli/mod.rs`, `crates/xylem-cli/src/main.rs`, `
- Primary integration lock: Kubernetes controller
- Outcome: Attached and detached runs can reconnect status and logs after watch expiry or controller exit.
- Focused validation: fake-client watch disconnect, resource-version expiry, terminal races, Pod ordering, and TTL recovery.
- Handoff: Record reconnect behavior and remove K8S-11 when accepted.

## K8S-12 — Claim a run once inside the worker

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-06 and K8S-10
- Exact write set: `crates/xylem-cli/src/cli/mod.rs`, `crates/xylem-cli/src/main.rs`, `, `crates/xylem-cli/src/commands/kubernetes/tests.rs`
- Primary integration lock: worker protocol
- Outcome: A hidden worker validates its request and downward identity and only one Pod claims a run.
- Focused validation: duplicate Pod winner/waiter, stale winner, timeout, and wrong-version cases.
- Handoff: Record claim evidence and remove K8S-12 when accepted.

## K8S-13 — Execute the workflow and finalize its result

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-03, K8S-08, and K8S-12
- Exact write set: `crates/xylem-cli/src/commands/kubernetes/worker.rs`, `crates/xylem-cli/src/commands/run/execution.rs`, `crates/xylem-cli/src/commands/kubernetes/tests.rs`
- Primary integration lock: worker execution
- Outcome: The worker runs requirement checks, acquisition, preparation, dispatch, and journal finalization, then writes one atomic result.
- Focused validation: fake worker success/failure, journal/result identity, and missing-result cases.
- Handoff: Record durable result evidence and remove K8S-13 when accepted.

## K8S-14 — Cancel and recover terminal runs

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-11 and K8S-13
- Exact write set: `crates/xylem-cli/src/cli/mod.rs`, `crates/xylem-cli/src/main.rs`, `, `crates/xylem-cli/src/commands/kubernetes/tests.rs`
- Primary integration lock: Kubernetes lifecycle
- Outcome: Cancel and Pod termination attempt bounded child cleanup and journal finalization while preserving the primary worker failure.
- Focused validation: fake-client cancellation before scheduling, during execution, after success, after TTL, and with controller reporting failure.
- Handoff: Record terminal-state matrix and remove K8S-14 when accepted.

## K8S-15 — Build the immutable amd64 runner image

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-13 and an accepted immutable release-binary path
- Exact write set: `packaging/kubernetes/Containerfile`, `packaging/kubernetes/build.sh`, `Makefile`
- Primary integration lock: delivery
- Outcome: A tagged amd64 binary produces a non-root, read-only runner image whose handshake matches its release identity.
- Focused validation: amd64 image smoke, binary version/checksum comparison, and container security settings.
- Handoff: Record amd64 digest and build evidence; remove K8S-15 when accepted.

## K8S-16 — Publish the arm64 image and release manifest

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-15 and a capable arm64 builder
- Exact write set: `packaging/kubernetes/build.sh`, `.gitlab-ci.yml`
- Primary integration lock: delivery
- Outcome: Verified arm64 and amd64 images publish under one immutable manifest-list digest with SBOM and provenance.
- Focused validation: arm64 image smoke plus manifest-member version, checksum, SBOM, and provenance inspection.
- Handoff: Record manifest digest and both architecture results; remove K8S-16 when accepted.

## K8S-17 — Qualify the Kubernetes 1.31 lifecycle

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-14, K8S-16, and a schedulable Kind 1.31 runner
- Exact write set: `tests/kubernetes/kind/v1-31.sh`, `tests/kubernetes/kind/fixtures.yaml`, `.gitlab-ci.yml`
- Primary integration lock: cluster CI
- Outcome: The required 1.31 job covers success, failure, detach/reconnect, cancellation, duplicate worker, PVC, RBAC, and TTL.
- Focused validation: required Kind 1.31 matrix with the amd64 reference image.
- Handoff: Record cluster and image versions and failure evidence; remove K8S-17 when accepted.

## K8S-18 — Qualify the newest cluster and arm64 image

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-17 and schedulable newest-version and arm64 runners
- Exact write set: `tests/kubernetes/kind/latest.sh`, `.gitlab-ci.yml`
- Primary integration lock: cluster CI
- Outcome: The same lifecycle contract passes on the newest supported cluster, and the arm64 image passes required smoke.
- Focused validation: newest-version Kind matrix and arm64 image smoke on a capable runner or required emulation.
- Handoff: Record version and architecture matrix; remove K8S-18 when accepted.

## K8S-19 — Publish operator guidance and retire the plan

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: K8S-18
- Exact write set: `docs/src/kubernetes.md`, `docs/src/architecture.md`, `docs/src/cli-reference.md`, `docs/src/SUMMARY.md`, `examples/kubernetes-offline-smoke/README.md`
- Primary integration lock: documentation
- Outcome: Operator guide, RBAC/PVC/profile fixtures, compatibility table, and offline smoke example reflect verified behavior.
- Focused validation: documentation links, offline smoke on both image architectures, and required release checks.
- Handoff: Preserve accepted support matrix in user docs and release history, then retire this plan and its index, network, and lane entries.

# Validation

## Pure unit tests

- JSON/YAML profile equivalence, defaults, unknown fields, empty values, and
  deterministic profile hashing.
- Kubernetes names, quantities, durations, tolerations, resource maps, digest
  references, and namespace resolution.
- Host/Pod path mapping for exact roots, nested paths, sibling prefix attacks,
  `..`, symlinks, non-UTF-8 paths, missing output leaves, special files, and
  reverse mapping.
- Absolute path inputs versus literal relative input values.
- Run-ID and Job-name normalization, truncation, collision resistance, and
  label values.
- Job spec snapshots for default, resource/GPU, scheduling, offline, deadline,
  image-pull Secret, and service-account profiles.
- Security-context invariants that cannot be weakened by profile data.
- Request/result/submission round trips, version mismatch, digest mismatch,
  wrong run ID, partial files, truncation, and atomic replacement.
- Duplicate-worker winner, waiter, matching result, winner disappearance, and
  timeout cases.
- Newly allocated current-version schemas for both local and Kubernetes runs.

## Fake-client tests

- Kubeconfig/context/namespace resolution and authentication errors.
- Server below 1.31 and discovery missing a required stable resource.
- Missing/unbound PVC and every required RBAC denial.
- Job name conflict with Xylem-owned and foreign resources.
- Watch disconnect, expired resource version, reconnect, and terminal-state
  races.
- Pending scheduling diagnostics, admission rejection, image-pull failure,
  OOMKilled, active deadline, eviction, signal, non-zero worker exit, and Job
  completion without a result.
- Multiple Pods ordered and labeled correctly.
- Attached log interruption without workflow cancellation.
- Controller crash followed by status/log reconnection.
- Idempotent cancellation before scheduling, while running, while terminating,
  after success, and after TTL cleanup.
- Valid worker failure plus controller reporting failure preserves the worker
  error as primary.

## Kind integration matrix

Run required integration against:

- Kubernetes 1.31;
- the newest supported upstream minor;
- the reference amd64 image on the normal CI host;
- the reference arm64 image on a native arm64 runner or under required QEMU
  smoke when native capacity is unavailable.

Configure Kind with an explicit host directory mounted into the node and a
matching static PV/PVC. Do not use an implicit repository bind mount.

Scenarios:

- live `check` with allowed and denied identities;
- write-free dry-run proves no Kubernetes object or run directory is created;
- attached offline-smoke success and local summary rendering;
- detached submission, controller exit, status/log reconnection, and success;
- deterministic module failure and stable exit code;
- requirement failure inside the custom runner rather than on the controller;
- cancellation during preparation and execution;
- active deadline and forced termination recovery;
- missing runner image in offline mode;
- module-container rejection before Job creation;
- duplicate worker lock behavior;
- Job TTL removes resources while durable status remains readable;
- GPU request/profile propagation, with monitoring exercised only on a capable
  runner;
- custom compatible image success and version-mismatch failure.

## Regression and release checks

- All existing local unit, CLI, workflow, example, schema, and help tests pass.
- Local execution requires no kubeconfig and performs no Kubernetes discovery.
- Linux musl, Windows controller, amd64 image, and arm64 image builds pass.
- Dependency count, binary size, build time, duplicate versions, audit, and
  license policy are recorded and accepted.
- Reference images run as non-root with a read-only root filesystem.
- Manifest-list members match the published per-architecture binary versions
  and checksums.
- CI leaves the worktree clean after help, schemas, docs, image metadata, and
  generated artifacts are checked.

# Documentation and operations

Document:

- controller versus worker responsibilities;
- why Kubernetes is a target rather than a module runtime or sandbox;
- shared host/PVC filesystem requirements, supported semantics, and retention;
- exact controller RBAC verbs and a namespace-scoped Role/RoleBinding example;
- runner service-account token behavior;
- profile fields, defaults, and immutable image requirement;
- local-to-Pod path mapping with valid and rejected examples;
- reference versus custom runner contents;
- unsupported module containers and private credentials;
- interaction among resources, `--threads`, `options.batch`, GPU requests, and
  monitoring;
- attached, detached, reconnect, cancellation, TTL, and recovery workflows;
- Kubernetes 1.31+ compatibility and tested-version policy;
- debugging admission, scheduling, PVC, image-pull, worker, journal, and result
  failures;
- remaining security risks and the separate sandbox roadmap.

Provide a self-contained Kubernetes offline-smoke example that uses placeholder
namespace/PVC values, a digest placeholder updated at release time, no secret,
and a workflow rooted entirely beneath the shared workspace.

# Acceptance criteria

- `xylem run` remains local by default and existing local workflows retain
  their behavior.
- An explicit Kubernetes run submits exactly one stable-API Job for the whole
  workflow and never invokes `kubectl`.
- Dry-run performs no write or cluster call and includes deterministic
  versioned target/path evidence.
- A real run validates Kubernetes 1.31+, namespace, PVC, RBAC, profile, paths,
  image digest, and module compatibility before Job creation.
- The controller and worker exchange only strict, versioned, durable protocol
  files on the configured shared filesystem.
- The worker owns requirement checks, acquisition, preparation, scheduling,
  monitoring, journal transitions, and terminal result inside the Pod.
- Duplicate Pods cannot execute workflow modules concurrently for the same run.
- Attached, detached, status, logs, and cancel flows are reconnectable and use
  the exact Xylem run ID.
- Job success is accepted only with a matching valid result and recoverable
  finalized journal.
- Cancellation and Pod termination attempt bounded child cleanup and journal
  finalization without inventing success.
- Module-level Docker, Podman, and Apptainer declarations fail before any
  Kubernetes resource is created.
- No kubeconfig credential, registry token, ambient environment, dotenv value,
  or service-account token is copied into the worker by Xylem.
- Plans and summaries identify the target, runner digest, profile digest,
  namespace, Job, PVC, and Pod without recording credentials.
- Required Kind tests pass on Kubernetes 1.31 and the newest supported release.
- The tagged release publishes verified amd64 and arm64 runner images under one
  immutable manifest-list digest with SBOM and provenance.
- Documentation states that Kubernetes execution is not a generic sandbox and
  accurately lists unsupported staging, secret, module-container, and retry
  behavior.
