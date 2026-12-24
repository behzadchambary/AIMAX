# AIMAX Storage Network

AIMAX is moving toward an independently operated, hybrid distributed storage
network. The control plane is hosted with AIMAX; storage nodes may run on
dedicated cloud servers or on user-owned computers that the owner explicitly
enrolls. Phones are optional helper nodes only and must never be the sole copy
of important data.

## Current implementation boundary

- A database registry records storage-node identity, region, role, capacity,
  used space, agent version and heartbeat time.
- Nodes authenticate heartbeat requests with HMAC-SHA256 over the exact raw
  request body using `AIMAX_STORAGE_NODE_HMAC_SECRET`.
- `GET /api/admin/storage/nodes` is admin-only and marks nodes offline after
  three minutes without a heartbeat.
- Deterministic rendezvous-hash placement primitives are provided in
  `aimax/storage_cluster.py`.
- The existing user-file API still uses the configured S3-compatible backend.
  It is NOT yet writing file chunks to the node network.

## Planned data-plane stages

1. Build a minimal Linux storage-node agent with a dedicated data directory,
   disk health checks, TLS-only outbound connections and signed heartbeats.
2. Enroll cloud nodes first; do not expose inbound disk ports publicly.
3. Add encrypted chunk upload/download, per-object manifests and checksums.
4. Add two-node replication, repair queues and periodic integrity scrubbing.
5. Add controlled enrollment for desktop devices. Mobile devices remain
   optional and may pause when battery, network or thermal limits require it.
6. Test node loss, network partitions, restore and backup before enabling
   production writes.

## Safety and capacity rules

- A node is never trusted merely because it sends a heartbeat.
- Never store credentials in source control; configure secrets in the host
  environment.
- Do not count node capacity as available AIMAX capacity until disk
  reservations, write/read verification and recovery tests pass.
- A 50 GB logical quota is not physical capacity.
- A single online node is not sufficient for a two-copy durability policy.
- Personal devices must explicitly opt in and can revoke participation.
- Do not expose private object data through public node endpoints.

## Required environment

- `AIMAX_STORAGE_NODE_HMAC_SECRET`: long random secret shared only by the
  controller and enrolled node agents.
- Persistent PostgreSQL for node registry durability.
- One or more Linux hosts with persistent disks for actual storage capacity.
