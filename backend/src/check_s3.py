import os
import boto3
from botocore.client import Config


def check_s3():
    # Fetch configuration from environment variables
    endpoint = os.getenv("AWS_S3_ENDPOINT_URL", "http://s3:9000")
    access_key = os.getenv("AWS_ACCESS_KEY_ID", "last_call_dev")
    secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")
    bucket_name = os.getenv("AWS_S3_BUCKET", "last-call-dev-media")
    region = os.getenv("AWS_REGION", "eu-central-1")

    print("--- S3 Connection Diagnostic ---")
    print(f"Endpoint:   {endpoint}")
    print(f"Bucket:     {bucket_name}")
    print(f"Region:     {region}")
    print(f"Access Key: {access_key}")

    if not all([access_key, secret_key, bucket_name]):
        print("\nERROR: Missing environment variables. Please check your .env file.")
        return

    # Initialize the S3 client
    s3 = boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(signature_version="s3v4"),
        region_name=region,
    )

    try:
        # 1. List Buckets
        print("\n1. Listing Buckets...")
        response = s3.list_buckets()
        buckets = [b["Name"] for b in response.get("Buckets", [])]
        for b in buckets:
            print(f"   - {b}")

        if bucket_name not in buckets:
            print(f"\n   [!] Warning: '{bucket_name}' not found in bucket list.")

        # 2. Upload a test file
        print(f"\n2. Uploading 'connection_test.txt' to {bucket_name}...")
        s3.put_object(
            Bucket=bucket_name,
            Key="connection_test.txt",
            Body="RustFS connection check successful!",
            ContentType="text/plain",
        )
        print("   Success!")

        # 3. List Objects in the bucket
        print(f"\n3. Listing Objects in {bucket_name}...")
        objects = s3.list_objects_v2(Bucket=bucket_name)
        contents = objects.get("Contents", [])
        for obj in contents:
            print(f"   - {obj['Key']} ({obj['Size']} bytes)")

        print("\nResult: CONNECTION VERIFIED")

    except Exception as e:
        print(f"\nResult: CONNECTION FAILED")
        print(f"Details: {str(e)}")


if __name__ == "__main__":
    check_s3()
