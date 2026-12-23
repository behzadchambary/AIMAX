"""Application-level full data backup and restore for AIMAX."""
import base64, gzip, hashlib, json, os, uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from sqlalchemy import Date, DateTime, LargeBinary, Numeric, text
from .extensions import db
from .models import BackupRun, StoredFile
from .storage import bucket, backup_bucket, backup_configured as configured, copy_object, get_object, upload_bytes

def _encode(value):
    if isinstance(value,datetime): return {"__aimax_type":"datetime","value":value.isoformat()}
    if isinstance(value,date): return {"__aimax_type":"date","value":value.isoformat()}
    if isinstance(value,bytes): return {"__aimax_type":"bytes","value":base64.b64encode(value).decode("ascii")}
    if isinstance(value,Decimal): return {"__aimax_type":"decimal","value":str(value)}
    if isinstance(value,dict): return {str(k):_encode(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)): return [_encode(v) for v in value]
    return value

def _decode(value,column):
    if isinstance(value,dict) and "__aimax_type" in value:
        kind=value["__aimax_type"]; raw=value["value"]
        if kind=="datetime": return datetime.fromisoformat(raw)
        if kind=="date": return date.fromisoformat(raw)
        if kind=="bytes": return base64.b64decode(raw)
        if kind=="decimal": return Decimal(raw)
    if isinstance(column.type,DateTime) and isinstance(value,str): return datetime.fromisoformat(value)
    if isinstance(column.type,Date) and isinstance(value,str): return date.fromisoformat(value)
    if isinstance(column.type,Numeric) and value is not None: return Decimal(str(value))
    if isinstance(column.type,LargeBinary) and isinstance(value,str): return base64.b64decode(value)
    return value

def create_backup(trigger="scheduled", actor_id=None):
    if not configured(): raise RuntimeError("Object Storage is not configured.")
    backup_id=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+uuid.uuid4().hex[:12]
    tables={}
    for table in db.metadata.sorted_tables:
        rows=db.session.execute(table.select()).mappings().all()
        tables[table.name]=[ {key:_encode(value) for key,value in dict(row).items()} for row in rows ]
    file_objects=[]
    for row in StoredFile.query.filter(StoredFile.deleted_at.is_(None)).all():
        if row.status=="stored":
            backup_key=f"backups/files/{backup_id}/{row.object_key}"
            copy_object(row.object_key,backup_key,source_bucket_name=bucket(),destination_bucket_name=backup_bucket())
            file_objects.append({"original_key":row.object_key,"backup_key":backup_key})
    payload={"format":"aimax-full-backup-v1","created_at":datetime.now(timezone.utc).isoformat(),
        "trigger":trigger,"tables":tables,"file_objects":file_objects}
    raw=json.dumps(payload,separators=(",",":"),ensure_ascii=False).encode("utf-8")
    compressed=gzip.compress(raw,compresslevel=6)
    key=f"backups/database/{backup_id}.json.gz"
    upload_bytes(compressed,key,"application/gzip",bucket_name=backup_bucket())
    run=BackupRun(backup_id=backup_id,object_key=key,status="completed",size_bytes=len(compressed),
        checksum_sha256=hashlib.sha256(compressed).hexdigest(),trigger=trigger,created_by=actor_id,
        details={"table_count":len(tables),"row_count":sum(len(v) for v in tables.values()),"file_count":len(file_objects)})
    db.session.add(run); db.session.commit()
    return run

def restore_backup(backup_id):
    run=BackupRun.query.filter_by(backup_id=backup_id,status="completed").first()
    if not run: raise ValueError("نسخه پشتیبان معتبر پیدا نشد.")
    object_key=run.object_key
    expected_checksum=run.checksum_sha256
    compressed=get_object(object_key,bucket_name=backup_bucket())
    if hashlib.sha256(compressed).hexdigest()!=expected_checksum:
        raise ValueError("بررسی صحت نسخه پشتیبان ناموفق بود؛ بازیابی متوقف شد.")
    payload=json.loads(gzip.decompress(compressed).decode("utf-8"))
    if payload.get("format")!="aimax-full-backup-v1": raise ValueError("قالب نسخه پشتیبان پشتیبانی نمی‌شود.")
    expected={table.name for table in db.metadata.sorted_tables}
    if set(payload.get("tables",{}))!=expected:
        raise ValueError("ساختار دیتابیس با نسخه پشتیبان یکسان نیست؛ ابتدا نسخه کد/مهاجرت سازگار را مستقر کنید.")
    for item in payload.get("file_objects",[]):
        copy_object(item["backup_key"],item["original_key"],source_bucket_name=backup_bucket(),destination_bucket_name=bucket())
    db.session.rollback()
    with db.engine.begin() as connection:
        for table in reversed(db.metadata.sorted_tables):
            connection.execute(table.delete())
        for table in db.metadata.sorted_tables:
            rows=payload["tables"].get(table.name,[])
            for row in rows:
                clean={column.name:_decode(row.get(column.name),column) for column in table.columns if column.name in row}
                connection.execute(table.insert().values(**clean))
        if connection.dialect.name=="postgresql":
            preparer=connection.dialect.identifier_preparer
            for table in db.metadata.sorted_tables:
                primary=list(table.primary_key.columns)
                if len(primary)==1 and getattr(primary[0].type,"python_type",None) is int:
                    table_name=preparer.quote(table.name)
                    column_name=preparer.quote(primary[0].name)
                    connection.execute(text(
                        f"SELECT setval(pg_get_serial_sequence(:table_name, :column_name), "
                        f"COALESCE(MAX({column_name}), 1), MAX({column_name}) IS NOT NULL) FROM {table_name}"
                    ),{"table_name":table.name,"column_name":primary[0].name})
    db.session.expire_all()
    return {"backup_id":backup_id,"tables":len(payload["tables"]),
        "rows":sum(len(v) for v in payload["tables"].values()),"files":len(payload.get("file_objects",[]))}
