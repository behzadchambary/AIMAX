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
    chunks=[]
    while True:
        part=fileobj.read(1024*1024)
        if not part: break
        digest.update(part); size+=len(part); chunks.append(part)
    from io import BytesIO
    body=BytesIO(b"".join(chunks))
    s3.upload_fileobj(body,bucket(),key,ExtraArgs={"ContentType":content_type or "application/octet-stream","ServerSideEncryption":"AES256"})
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

def copy_object(source_key,destination_key):
    client().copy_object(Bucket=bucket(),Key=destination_key,CopySource={"Bucket":bucket(),"Key":source_key},ServerSideEncryption="AES256")

def get_object(key):
    return client().get_object(Bucket=bucket(),Key=key)["Body"].read()

def upload_bytes(data,key,content_type):
    from io import BytesIO
    client().upload_fileobj(BytesIO(data),bucket(),key,ExtraArgs={"ContentType":content_type,"ServerSideEncryption":"AES256"})
