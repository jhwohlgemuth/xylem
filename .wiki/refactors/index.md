# Refactor Plans

## Ready

- [Dependency gate and Windows acquisition](secure-module-acquisition.md) - Make `make audit` pass again, fix local OCI paths on Windows, and qualify acquisition there.
- [Acquisition transport](acquisition-transport.md) - Restore Git certificate checks, isolate Git, and repair OCI logins, signed redirects, and the cache lock.
- [CI and release gates](ci-release-gates.md) - Test every relevant change, fail instead of repairing, and publish only new versions.
- [Resume correctness](resume-correctness.md) - Skip only modules whose recorded work is complete and current.
- [Nested workflow contracts](nested-workflow-contracts.md) - Keep nested output, reject an ignored sandbox request, and allow reuse.
- [Run record durability](run-record-durability.md) - Keep journals, logs, outcomes, and samples correct and cheap to write.
- [Execution isolation](execution-isolation.md) - Stop setup on request, separate users, and release input folders early.
- [Container lifecycle](container-lifecycle.md) - Clean up every created container and end container work on timeout.
- [Instructions and documents](contract-documentation.md) - Repair `AGENTS.md` and documents that contradict the code.
- [Dashboard responsiveness](dashboard-responsiveness.md) - Show the newest samples, read only what changed, and survive a panic.
- [Configuration limits](configuration-limits.md) - Close the CEL cost gap, plan in linear time, and reject ambiguous configuration.

## Blocked

- [Rootless BuildKit runner](rootless-buildkit-runner.md) - Qualify a dedicated runner, then restore the four skipped image jobs.
