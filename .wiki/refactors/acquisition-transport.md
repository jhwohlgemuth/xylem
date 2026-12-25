---
type: Plan
title: "Repair acquisition transport and cache defects"
description: "Restore Git certificate checks, isolate Git from the caller, and make OCI logins, signed redirects, and the cache lock reliable."
created: "2026-12-24"
updated: "2026-12-24"
difficulty: medium
impact: high
package: [xylem-lib]
tags: [security, acquisition, git, oci, cache]
status: ready
execution: phased
phase_budget_hours: 5
---

# Goal

Fetch modules over verified connections, without the caller's environment or a stale cache lock changing the result.

# Current evidence

Checked in source on 2026-12-24 at `5d19f35` unless a line says otherwise.

- `git_environment` in `acquisition/git.rs` sets `GIT_SSL_NO_VERIFY=false`. Git checks only that the variable exists, so HTTPS fetches skip certificate verification. Reproduced against a self-signed host. An existing test asserts the wrong value. The commit pin still protects content.
- Git children inherit the caller's environment. `git_environment` does not override `GIT_DIR`, `GIT_WORK_TREE`, or `GIT_INDEX_FILE`. A review run showed `git init` and `git remote add` changing another repository when `GIT_DIR` was exported; that result was not repeated.
- The process builder in ACORN 0.8.1 can add variables but not remove them. ACORN 0.9.0 adds `env_clear`.
- `acquisition/oci_registry.rs` treats any failing Docker credential helper as fatal, so a public pull fails when the helper has no login for that registry. It finds the Docker configuration only through `HOME`.
- `acquisition/policy.rs` rejects a redirect target that has a query string, which rules out signed download URLs.
- In `acquisition/cache.rs`, a lock file that disappears between two checks is a fatal error, an empty lock file never becomes stale, and each poll scans every host process.

# Project code boundaries

- **Update:** `crates/xylem-lib/src/acquisition/` and its tests, and `security/acquisition-platform-evidence.md`.
- **Create:** none.
- **Delete:** the `GIT_SSL_NO_VERIFY` override and the test that expects it.

# Dependencies and ordering

ACQ-01 stands alone and comes first. ACQ-02 needs the ACORN version that SEC-09 installs. All phases share `acquisition/tests.rs` with [SEC-11](secure-module-acquisition.md), so they run one at a time.

# Decisions

- Remove the TLS variable instead of setting `http.sslVerify`, which does not override it.
- Start Git from a cleared environment plus an explicit list, rather than extending the list of overrides.
- A helper that reports no stored credentials means an anonymous pull. Any other helper failure stays an error.
- Allow a query string only on a redirect target, and never write it to a journal, log, or error.

# Acceptance criteria

- An untrusted certificate stops a Git fetch, and a trusted one does not.
- Exported Git variables cannot redirect an acquisition.
- A public OCI pull works with a credential helper and no login.
- Concurrent and interrupted acquisitions leave a usable cache.

# Execution phases

## ACQ-01 — Verify certificates for HTTPS Git fetches

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/acquisition/git.rs`, `crates/xylem-lib/src/acquisition/tests.rs`, `security/acquisition-platform-evidence.md`
- Primary integration lock: acquisition
- Outcome: HTTPS Git fetches reject an untrusted certificate and accept one signed by the configured authority.
- Focused validation: `cargo test -p xylem-lib --lib --locked acquisition::tests`, with a new untrusted-certificate case
- Handoff: Correct the evidence that claimed verified HTTPS, prune ACQ-01, and tell the SEC-07 owner.

## ACQ-02 — Isolate Git from the caller's environment

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: SEC-09
- Exact write set: `crates/xylem-lib/src/acquisition/git.rs`, `crates/xylem-lib/src/acquisition/tests.rs`
- Primary integration lock: acquisition
- Outcome: Git children receive only the variables Xylem chooses, plus those the platform needs to start a process.
- Focused validation: acquisition tests with `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, and `GIT_SSL_NO_VERIFY` exported, on Linux and Windows
- Handoff: Record the allowed variables and prune ACQ-02.

## ACQ-03 — Pull public OCI artifacts without a stored login

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/acquisition/oci_registry.rs`, `crates/xylem-lib/src/acquisition/tests.rs`
- Primary integration lock: acquisition
- Outcome: A missing login leads to an anonymous pull, and the Docker configuration is found through `DOCKER_CONFIG` or the platform home directory.
- Focused validation: acquisition tests with fake helpers that succeed, report no credentials, and fail for another reason
- Handoff: Record the recognized helper responses and prune ACQ-03.

## ACQ-04 — Follow redirects to signed URLs

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/acquisition/policy.rs`, `crates/xylem-lib/src/acquisition/http.rs`, `crates/xylem-lib/src/acquisition/tests.rs`
- Primary integration lock: acquisition
- Outcome: An allowed host can redirect to a URL with a query string, and the query never appears in retained output.
- Focused validation: acquisition tests for an allowed host, a denied host, and redaction in errors and journals
- Handoff: Prune ACQ-04.

## ACQ-05 — Make the cache lock recoverable

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `crates/xylem-lib/src/acquisition/cache.rs`, `crates/xylem-lib/src/acquisition/tests.rs`
- Primary integration lock: acquisition
- Outcome: A vanished lock is retried, an empty or abandoned lock is replaced safely, and waiting does not scan all processes.
- Focused validation: acquisition tests for a vanished, empty, and abandoned lock, and for concurrent publication
- Handoff: Prune ACQ-05. If abandoned staging directories are confirmed, add a separate phase for them.

Every phase also owns this plan, `.wiki/refactors/index.md`, `.wiki/index.md`, `.wiki/plan-network.md`, and `.wiki/parallel-execution.md` for serialized lifecycle reconciliation.
