import os
import aioboto3
import uuid
import contextlib

# Load environment variables
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID", "last_call_dev")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.getenv("AWS_REGION", "eu-central-1")
AWS_S3_ENDPOINT_URL = os.getenv("AWS_S3_ENDPOINT_URL", "http://s3:9000")
AWS_S3_BUCKET = os.getenv("AWS_S3_BUCKET", "last-call-dev-media")


async def upload_file_to_s3(
    file_bytes: bytes,
    original_file_name: str,
    content_type: str = "application/octet-stream",
) -> str:
    """
    Uploads a file to S3 and returns the generated object key.
    Uses UUID to ensure unique file names in the bucket.
    """
    if not AWS_S3_BUCKET:
        raise ValueError("AWS_S3_BUCKET is not configured.")

    session = aioboto3.Session()

    # Extract extension
    ext = ""
    if "." in original_file_name:
        ext = f".{original_file_name.rsplit('.', 1)[-1]}"

    unique_file_name = f"{uuid.uuid4()}{ext}"

    async with session.client(
        "s3",
        region_name=AWS_REGION,
        endpoint_url=AWS_S3_ENDPOINT_URL,
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    ) as s3_client:
        await s3_client.put_object(
            Bucket=AWS_S3_BUCKET,
            Key=unique_file_name,
            Body=file_bytes,
            ContentType=content_type,
        )

    return unique_file_name



@contextlib.asynccontextmanager
async def get_s3_client():
    """
    Returns an async context manager for the S3 client.
    """
    if not AWS_S3_BUCKET:
        raise ValueError("AWS_S3_BUCKET is not configured.")

    session = aioboto3.Session()
    async with session.client(
        "s3",
        region_name=AWS_REGION,
        endpoint_url=AWS_S3_ENDPOINT_URL,
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    ) as client:
        yield client
