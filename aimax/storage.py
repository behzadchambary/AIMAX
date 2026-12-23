"""S3-compatible private object storage for AIMAX uploads and backups."""
import hashlib
import os
from urllib.parse import quote
import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

class StorageNotConfigured(RuntimeError):
    pass

def configured():
    return all(os.getenv(k) for k in ("AIMAX_S3_BUCKET","AIMAX_S3_ACCESS_KEY_ID","AIMAX_S3_SECRET_ACCESS_KEY"))

def backup_configured():
    return configured() and bool(os.getenv("AIMAX_BACKUP_S3_BUCKET")) and os.getenv("AIMAX_BACKUP_S3_BUCKET") != os.getenv("AIMAX_S3_BUCKET")

def backup_bucket():
    if not backup_configured():
        raise StorageNotConfigured("برای پشتیبان مستقل، یک bucket جداگانه با AIMAX_BACKUP_S3_BUCKET تنظیم کنید.")
    return os.environ["AIMAX_BACKUP_S3_BUCKET"]

def client():
    if not configured():
        raise StorageNotConfigured("فضای ذخیره‌سازی امن هنوز پیکربندی نشده است.")
    return boto3.client(
        "s3",
        endpoint_url=os.getenv("AIMAX_S3_ENDPOINT_URL") or None,
        region_name=os.getenv("AIMAX_S3_REGION","auto"),
        aws_access_key_id=os.environ["AIMAX_S3_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["AIMAX_S3_SECRET_ACCESS_KEY"],
        config=Config(signature_version="s3v4",s3={"addressing_style":"path"}),
    )

def bucket():
    return os.environ["AIMAX_S3_BUCKET"]

def upload_fileobj(fileobj, key, content_type):
    s3=client()
    digest=hashlib.sha256()
    size=0
    from tempfile import SpooledTemporaryFile
    body=SpooledTemporaryFile(max_size=8*1024*1024, mode="w+b")
    try:
        while True:
            part=fileobj.read(1024*1024)
            if not part: break
            digest.update(part); size+=len(part); body.write(part)
        body.seek(0)
    except Exception:
        body.close()
        raise
    extra={"ContentType":content_type or "application/octet-stream"}
    if os.getenv("AIMAX_S3_SERVER_SIDE_ENCRYPTION"): extra["ServerSideEncryption"]=os.getenv("AIMAX_S3_SERVER_SIDE_ENCRYPTION")
    try:
        s3.upload_fileobj(body,bucket(),key,ExtraArgs=extra)
    finally:
        body.close()
    return size,digest.hexdigest()

def presigned_download(key, filename, expires=300):
    return client().generate_presigned_url("get_object",Params={"Bucket":bucket(),"Key":key,"ResponseContentDisposition":f"attachment; filename*=UTF-8''{quote(filename)}"},ExpiresIn=expires)

def delete_object(key):
    client().delete_object(Bucket=bucket(),Key=key)

def list_objects(prefix):
    s3=client()
    paginator=s3.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket(),Prefix=prefix):
        for item in page.get("Contents",[]):
            yield item["Key"],item.get("Size",0)

def copy_object(source_key,destination_key,source_bucket_name=None,destination_bucket_name=None):
    source_bucket_name=source_bucket_name or bucket()
    destination_bucket_name=destination_bucket_name or bucket()
    client().copy_object(Bucket=destination_bucket_name,Key=destination_key,
        CopySource={"Bucket":source_bucket_name,"Key":source_key})

def get_object(key,bucket_name=None):
    return client().get_object(Bucket=bucket_name or bucket(),Key=key)["Body"].read()

def upload_bytes(data,key,content_type,bucket_name=None):
    from io import BytesIO
    extra={"ContentType":content_type}
    if os.getenv("AIMAX_S3_SERVER_SIDE_ENCRYPTION"): extra["ServerSideEncryption"]=os.getenv("AIMAX_S3_SERVER_SIDE_ENCRYPTION")
    client().upload_fileobj(BytesIO(data),bucket_name or bucket(),key,ExtraArgs=extra)
