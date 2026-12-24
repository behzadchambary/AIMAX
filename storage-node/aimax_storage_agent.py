#!/usr/bin/env python3
"""AIMAX Storage Node Agent 0.2.0 — signed telemetry only.

This agent does NOT receive, store, replicate, or serve AIMAX user files.
It reports one explicitly mounted data filesystem to the control plane.
"""
import hashlib
import hmac
import json
import os
import signal
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

VERSION = "0.2.0"
RUNNING = True


def required(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise SystemExit(f"Missing required environment variable: {name}")
    return value


def validate_controller_url(value):
    from urllib.parse import urlparse
    parsed = urlparse(value)
    if parsed.scheme != "https":
        if parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
            raise SystemExit("AIMAX_CONTROLLER_URL must use HTTPS (HTTP is allowed only for localhost testing)")
    if not parsed.netloc:
        raise SystemExit("AIMAX_CONTROLLER_URL is invalid")
    return value.rstrip("/")


def heartbeat():
    base_url = validate_controller_url(required("AIMAX_CONTROLLER_URL"))
    secret = required("AIMAX_STORAGE_NODE_HMAC_SECRET")
    if len(secret) < 32:
        raise SystemExit("AIMAX_STORAGE_NODE_HMAC_SECRET must contain at least 32 characters")
    node_id = required("AIMAX_STORAGE_NODE_ID")
    if len(node_id) > 100 or any(ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-" for ch in node_id):
        raise SystemExit("AIMAX_STORAGE_NODE_ID contains unsupported characters")
    mount = Path(required("AIMAX_STORAGE_MOUNT")).expanduser().resolve()
    if not mount.exists() or not mount.is_dir():
        raise SystemExit("AIMAX_STORAGE_MOUNT must be an existing directory")
    # Never report the root filesystem or an ordinary directory as a dedicated
    # storage device. The configured path must be a real mount point.
    if mount == Path("/") or not mount.is_mount():
        raise SystemExit("AIMAX_STORAGE_MOUNT must be a dedicated mounted filesystem (mountpoint)")
    stat = os.statvfs(str(mount))
    capacity = int(stat.f_blocks * stat.f_frsize)
    available = int(stat.f_bavail * stat.f_frsize)
    used = max(0, capacity - int(stat.f_bfree * stat.f_frsize))
    payload = {
        "node_id": node_id,
        "label": os.environ.get("AIMAX_STORAGE_NODE_LABEL", node_id)[:120],
        "region": os.environ.get("AIMAX_STORAGE_NODE_REGION", "unknown")[:80],
        "capacity_bytes": capacity,
        "used_bytes": min(used, capacity),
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
                      "capacity_bytes": capacity, "used_bytes": used,
                      "available_bytes": available}), flush=True)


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
