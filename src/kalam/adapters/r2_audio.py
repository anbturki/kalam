from pathlib import Path

import boto3

from kalam.config import R2_ACCESS_KEY_VAR, R2_BUCKET_VAR, R2_ENDPOINT_VAR, R2_SECRET_KEY_VAR, required_env

REGION = "auto"


class R2AudioStore:
    def __init__(self) -> None:
        self.bucket = required_env(R2_BUCKET_VAR)
        self.client = boto3.client(
            "s3",
            endpoint_url=required_env(R2_ENDPOINT_VAR),
            aws_access_key_id=required_env(R2_ACCESS_KEY_VAR),
            aws_secret_access_key=required_env(R2_SECRET_KEY_VAR),
            region_name=REGION,
        )

    def put(self, key: str, path: Path) -> None:
        self.client.upload_file(str(path), self.bucket, key)
