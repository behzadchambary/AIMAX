"""Render Cron entrypoint: request the web service to create a consistent backup."""
import os, sys, requests

url=os.environ.get("AIMAX_BACKUP_TARGET_URL","").rstrip("/")
token=os.environ.get("AIMAX_BACKUP_TOKEN","")
if not url or not token:
    raise SystemExit("AIMAX_BACKUP_TARGET_URL and AIMAX_BACKUP_TOKEN are required")
response=requests.post(url+"/api/internal/backups/run",headers={"Authorization":"Bearer "+token},json={"trigger":"scheduled"},timeout=3600)
print(response.status_code,response.text[:2000])
response.raise_for_status()
if not response.json().get("ok"):
    raise SystemExit("Backup endpoint returned an unsuccessful response")
