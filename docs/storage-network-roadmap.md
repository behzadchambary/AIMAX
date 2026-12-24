# AIMAX Storage Network — Master Build Checklist

This document is the implementation contract for the independent AIMAX storage network. It is intentionally explicit about what is implemented, what is still planned, and what must never be shown as production-ready before tests pass.

## Product target

- [ ] Operate an AIMAX-controlled hybrid network, independent of any single object-storage vendor.
- [ ] Keep cloud storage nodes online as the reliable core.
- [ ] Allow personal computers only after explicit owner opt-in, with a clear revoke action.
- [ ] Treat phones as optional helper nodes only; never use them as the sole copy of critical data.
- [ ] Enforce one shared logical quota of 50 GB across the whole AIMAX platform, not 50 GB per account.
- [ ] Keep strict per-user and per-project authorization even though quota is shared.
- [ ] Never count reported disk capacity as usable AIMAX capacity until write/read verification and recovery tests pass.

## 1. Control plane

- [x] Storage-node registry model.
- [x] HMAC-SHA256 signed heartbeat endpoint.
- [x] Three-minute stale-node detection in admin listing.
- [x] Rendezvous-hash replica placement primitives.
- [ ] Explicit node enrollment and revocable per-node credentials (replace shared-secret-only trust).
- [ ] Node approval state: pending, approved, draining, quarantined, offline.
- [ ] Per-node heartbeat replay protection and request timestamp/nonce.
- [ ] Admin APIs for node details, maintenance, quarantine, drain and revoke.
- [ ] Audited administrative actions and immutable event history.
- [ ] PostgreSQL migrations and verified durable registry.

## 2. Node host and agent

- [x] Python Linux agent for signed heartbeat telemetry.
- [x] systemd service template and example environment file.
- [x] HTTPS-only controller communication (localhost HTTP permitted for development).
- [x] Dedicated mounted filesystem required before reporting capacity.
- [ ] Dedicated storage directory with restrictive ownership and permissions.
- [ ] Disk SMART/health and filesystem read-only detection.
- [ ] Agent self-update with signature verification and rollback.
- [ ] Resource limits, graceful shutdown, retry backoff and jitter.
- [ ] Node enrollment command and secure credential rotation.
- [ ] Windows/macOS desktop agent after Linux storage path is production-safe.
- [ ] Mobile helper agent only after battery, thermal, network and opt-in controls.

## 3. Data plane

- [ ] Object manifest schema with owner, project, size, content type, checksum, encryption metadata and replica state.
- [ ] Chunking with configurable chunk size and bounded memory use.
- [ ] Client-to-controller authorization and short-lived upload/download tickets.
- [ ] Node-to-node transfers over authenticated TLS.
- [ ] AES-256-GCM encryption before data leaves the trusted application boundary.
- [ ] Key management with versioning, rotation and recovery procedure; never store raw keys in Git.
- [ ] Per-chunk SHA-256 checksums and whole-object integrity verification.
- [ ] Resumable uploads and downloads.
- [ ] Idempotent retries and upload reservation accounting.
- [ ] Atomic manifest publication only after all required chunks are verified.
- [ ] Safe deletion, tombstones, retention windows and garbage collection.
- [ ] Per-user access checks on every metadata and data operation.

## 4. Replication and reliability

- [ ] Two independent verified copies as the initial durability policy.
- [ ] Placement across distinct failure domains/hosts, not merely two folders on one disk.
- [ ] Replication queue with bounded concurrency and retry/backoff.
- [ ] Repair queue when a replica is missing or corrupt.
- [ ] Periodic integrity scrubbing.
- [ ] Node drain workflow that copies data before removal.
- [ ] Capacity reservation and concurrency-safe quota enforcement.
- [ ] Recovery after node loss, network partition and controller restart.
- [ ] Restore drills with measured recovery time and verified checksums.
- [ ] Backup separate from the primary storage failure domain.

## 5. Storage Command Center

- [x] Basic node listing endpoint.
- [ ] Shared quota meter: configured quota, committed usage, pending reservations and remaining quota.
- [ ] Node cards: reported capacity, verified capacity, health, region, agent version and last heartbeat.
- [ ] Network health, replica health and degraded-object counts.
- [ ] Pending enrollment approvals and security alerts.
- [ ] Per-node details, activity timeline and capacity history.
- [ ] Admin actions protected by role checks, confirmation and audit logs.
- [ ] Clear labels separating reported, verified and usable capacity.

## 6. Operations and infrastructure

- [ ] Persistent PostgreSQL for metadata and control plane.
- [ ] At least two persistent Linux storage hosts in separate failure domains.
- [ ] Private networking between storage nodes where possible.
- [ ] TLS certificates and automated renewal.
- [ ] Firewall policy: no public raw-disk/object endpoint.
- [ ] Monitoring, metrics, structured logs and alerts.
- [ ] Backup schedule, retention policy and restore tests.
- [ ] Incident response and credential compromise procedure.
- [ ] Cost and capacity dashboard; no paid service provisioned without owner approval.

## 7. Required test gates

- [ ] Unit tests for placement, manifests, authorization, encryption and quota reservations.
- [ ] Integration test for upload, download, resume and delete.
- [ ] Cross-user access denial tests.
- [ ] Corrupt chunk detection and repair tests.
- [ ] Node-loss and network-partition tests.
- [ ] Concurrent upload quota race tests.
- [ ] Backup restore test on a clean environment.
- [ ] Load test for expected file sizes and concurrency.
- [ ] Security review before production data-plane activation.

## Current implementation boundary

The current branch has node metadata, signed heartbeat, placement primitives and a Linux telemetry-only agent. The agent reports disk telemetry only. It does not accept, store, replicate, or serve user files. The existing user-file API still uses the configured S3-compatible backend. The 50 GB quota is a logical software limit and is not proof of 50 GB of physical storage.

## Release rule

Do not mark storage network as production-ready, do not route user uploads to nodes, and do not display unverified node capacity as available AIMAX capacity until the required data-plane, replication, security and recovery test gates have passed.
