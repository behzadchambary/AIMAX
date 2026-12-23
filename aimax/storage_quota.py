"""Global shared storage quota for AIMAX uploaded objects."""
import os
from sqlalchemy import func
from .models import StoredFile

def quota_bytes():
    raw = os.getenv("AIMAX_STORAGE_QUOTA_GB", "50")
    try:
        gb = float(raw)
    except (TypeError, ValueError):
        gb = 50.0
    gb = min(max(gb, 1.0), 1024.0)
    return int(gb * 1024 ** 3)

def usage_snapshot(session, file_model=StoredFile):
    # Soft-deleted files still consume physical storage until permanently purged.
    used = session.query(func.coalesce(func.sum(file_model.size_bytes), 0)).filter(
        file_model.status == "stored"
    ).scalar() or 0
    total = quota_bytes()
    used = int(used)
    configured = __import__("aimax.storage", fromlist=["configured"]).configured()
    return {
        "scope": "global",
        "quota_bytes": total,
        "used_bytes": used,
        "remaining_bytes": max(0, total - used),
        "usage_percent": round(min(100.0, used * 100.0 / total), 2),
        "quota_gb": round(total / (1024 ** 3), 2),
        "used_gb": round(used / (1024 ** 3), 4),
        "remaining_gb": round(max(0, total - used) / (1024 ** 3), 4),
        "backend_configured": configured,
        "capacity_is_physical": configured,
    }
