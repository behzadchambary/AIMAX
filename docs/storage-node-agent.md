# AIMAX Storage Node Agent (first release)

## Current capability boundary

Version 0.1.0 is a **control-plane agent**. It reports a signed heartbeat and
the capacity/usage of one explicitly configured directory's filesystem.
It does not upload, download, encrypt, replicate, delete, or serve user files.
A node is not considered a durable AIMAX storage location merely because its
heartbeat is healthy. Do not count this capacity as usable user-file capacity.

The controller endpoint is:
`POST /api/internal/storage/nodes/heartbeat`

The request body is signed with HMAC-SHA256 using the exact UTF-8 request bytes
and the shared `AIMAX_STORAGE_NODE_HMAC_SECRET`. The secret must be identical
on the AIMAX Render service and each node. Generate a long random secret and
enter it directly in Render Environment and the node's protected environment
file. Never commit it or send it in chat.

## Linux installation

1. Provision a Linux host with a real mounted data disk. A Render free web
   service is not a suitable persistent storage node.
2. Create a dedicated service account and a dedicated data mount. Do not point
   the agent at `/`, `/home`, or a directory containing unrelated personal
   files.
3. Copy `aimax_storage_agent.py` to `/opt/aimax-storage/`.
4. Copy `storage-node.env.example` to `/etc/aimax/storage-node.env`, set
   unique node ID, label, region, actual mount path, controller URL, and HMAC
   secret. Restrict permissions: `chmod 600 /etc/aimax/storage-node.env`.
5. Add the same secret to Render as `AIMAX_STORAGE_NODE_HMAC_SECRET`.
6. Install the systemd example as
   `/etc/systemd/system/aimax-storage-node.service`, review the user/group and
   `ReadWritePaths` for the actual mount, then run:
   `systemctl daemon-reload && systemctl enable --now aimax-storage-node`.
7. Check logs with `journalctl -u aimax-storage-node -f` and inspect the
   authenticated admin endpoint `GET /api/admin/storage/nodes`.

## Safety and scaling

- Add capacity by attaching/mounting another real disk or enrolling another
  host; do not edit reported capacity manually.
- Use one unique node ID per host. Keep the node secret private.
- Keep the data mount dedicated and backed up independently.
- A healthy heartbeat proves reachability only, not disk integrity, file
  durability, or recoverability.
- The admin panel can display verified node telemetry, but physical capacity
  must not be increased by a UI setting.
- Data-plane work remains a separate release: authenticated file transfer,
  per-file encryption, checksums/manifests, replica placement, repair,
  revocation, and restore drills must be implemented and tested before user
  files are placed on this network.

## Verification

A successful heartbeat creates/updates a row in `StorageNode`. The admin API
reports the node's advertised filesystem capacity and last-seen timestamp.
If the endpoint rejects the signature, check that Render and the node use the
same secret and that no proxy altered the request body.
