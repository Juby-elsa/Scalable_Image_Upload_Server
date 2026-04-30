"""Storage adapters for Image Vault."""

import io
import uuid
import logging
from abc import ABC, abstractmethod
from pathlib import Path

import boto3
from PIL import Image

from src.core.config import ServiceSettings

logger = logging.getLogger(__name__)


class StorageBackend(ABC):
    @abstractmethod
    def save(self, blob: bytes, key: str, content_type: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def temp_url(self, key: str, ttl: int = 3600) -> str:
        raise NotImplementedError


class LocalStorageBackend(StorageBackend):
    def __init__(self, root: Path = Path("src/api/static/uploads")):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, blob: bytes, key: str, content_type: str) -> str:
        destination = self.root / Path(key).name
        destination.write_bytes(blob)
        logger.info("Saved image locally: %s", destination)
        return f"uploads/{destination.name}"

    def temp_url(self, key: str, ttl: int = 3600) -> str:
        return f"/{key}"


class S3StorageBackend(StorageBackend):
    def __init__(self, settings: ServiceSettings):
        self.bucket = settings.bucket_name
        self.client = boto3.client(
            "s3",
            region_name=settings.aws_region,
            aws_access_key_id=settings.aws_access_key,
            aws_secret_access_key=settings.aws_secret_key,
        )

    def save(self, blob: bytes, key: str, content_type: str) -> str:
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=blob,
            ContentType=content_type,
        )
        logger.info("Saved image to S3: %s/%s", self.bucket, key)
        return key

    def temp_url(self, key: str, ttl: int = 3600) -> str:
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": key},
            ExpiresIn=ttl,
        )


class ImageRepository:
    def __init__(self, settings: ServiceSettings):
        if all([settings.aws_access_key, settings.aws_secret_key, settings.bucket_name]):
            self.backend = S3StorageBackend(settings)
        else:
            logger.warning("S3 configuration missing; using local storage backend")
            self.backend = LocalStorageBackend()

    def save_image(self, raw_data: bytes, ext: str, content_type: str) -> str:
        optimized = self._prepare_image(raw_data)
        asset_key = f"uploads/{uuid.uuid4()}.{ext.strip('.')}"
        return self.backend.save(optimized, asset_key, content_type)

    def get_temporary_url(self, key: str, ttl: int = 3600) -> str:
        return self.backend.temp_url(key, ttl)

    def _prepare_image(self, payload: bytes, max_width: int = 1024) -> bytes:
        with Image.open(io.BytesIO(payload)) as image:
            if image.width > max_width:
                ratio = max_width / float(image.width)
                target_height = int(image.height * ratio)
                image = image.resize((max_width, target_height), Image.Resampling.LANCZOS)

            buffer = io.BytesIO()
            image.save(buffer, format=image.format)
            return buffer.getvalue()
