"""Configuration utilities for the Image Vault service."""

import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class ServiceSettings:
    """Immutable settings loaded from environment values."""

    aws_access_key: str
    aws_secret_key: str
    aws_region: str
    bucket_name: str


@lru_cache()
def load_settings() -> ServiceSettings:
    return ServiceSettings(
        aws_access_key=os.getenv("AWS_ACCESS_KEY_ID", ""),
        aws_secret_key=os.getenv("AWS_SECRET_ACCESS_KEY", ""),
        aws_region=os.getenv("AWS_REGION", ""),
        bucket_name=os.getenv("S3_BUCKET_NAME", ""),
    )
