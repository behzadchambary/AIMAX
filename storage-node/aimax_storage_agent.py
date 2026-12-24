#!/usr/bin/env python3
"""AIMAX Storage Node Agent — heartbeat and disk telemetry only.

This first release does NOT accept, store, or serve user files. It reports the
capacity of one explicitly configured mount to the AIMAX control plane.
"""
import hashlib
import hmac
import json
import os
import shutil
import signal
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

VERSION = "0.1.0"
RUNNING = True


def required(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise SystemExit(f"Missing required environment variable: {name}")
    return value


def heartbeat():
    base_url = required("AIMAX_CONTROLLER_URL").rstrip("/")
    secret = required("AIMAX_STORAGE_NODE_HMAC_SECRET")
    node_id = required("AIMAX_STORAGE_NODE_ID")
    mount = Path(required("AIMAX_STORAGE_MOUNT")).expanduser().resolve()
    if not mount.exists() or not mount.is_dir():
        raise SystemExit("AIMAX_STORAGE_MOUNT must be an existing directory")
    # Report only the configured mount, never the whole host filesystem.
    usage = shutil.disk_usage(str(mount))
    payload = {
        "node_id": node_id,
        "label": os.environ.get("AIMAX_STORAGE_NODE_LABEL", node_id)[:120],
        "region": os.environ.get("AIMAX_STORAGE_NODE_REGION", "unknown")[:80],
        "capacity_bytes": int(usage.total),
        "used_bytes": int(usage.used),
        "agent_version": VERSION,
    }
    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    signature = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    request = urllib.request.Request(
        base_url + "/api/internal/storage/nodes/heartbeat",
        data=body,
        headers={"Content-Type": "application/json", "X-AIMAX-Signature": signature},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        result = json.loads(response.read().decode("utf-8"))
        if response.status != 200 or not result.get("accepted"):
            raise RuntimeError("Controller did not accept the heartbeat")
    print(json.dumps({"ok": True, "node_id": node_id,
                      "capacity_bytes": usage.total, "used_bytes": usage.used}))


def stop(_signum, _frame):
    global RUNNING
    RUNNING = False


def main():
    interval = max(30, min(300, int(os.environ.get("AIMAX_HEARTBEAT_SECONDS", "60"))))
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    while RUNNING:
        try:
            heartbeat()
        except (urllib.error.URLError, TimeoutError, OSError, ValueError, RuntimeError) as exc:
            print(f"AIMAX heartbeat failed: {exc}", file=sys.stderr, flush=True)
        for _ in range(interval):
            if not RUNNING:
                break
            time.sleep(1)


if __name__ == "__main__":
    main()
