from __future__ import annotations

import asyncio
from typing import Any

import boto3
from botocore.config import Config

from app.core.config import settings


class R2DownloadStream:
    def __init__(self, body: Any) -> None:
        self.body = body

    async def read(self, size: int) -> bytes:
        return await asyncio.to_thread(self.body.read, size)

    async def close(self) -> None:
        await asyncio.to_thread(self.body.close)


class R2Storage:
    """Cliente mínimo para Cloudflare R2 (API compatible con S3)."""

    def __init__(self) -> None:
        self.enabled = settings.r2_enabled
        self.bucket = settings.r2_bucket
        self.public_url = (settings.r2_public_url or "").rstrip("/")
        self.client: Any | None = None
        if self.enabled:
            self.client = boto3.client(
                "s3",
                endpoint_url=f"https://{settings.r2_account_id}.r2.cloudflarestorage.com",
                aws_access_key_id=settings.r2_access_key_id,
                aws_secret_access_key=settings.r2_secret_access_key,
                region_name="auto",
                config=Config(signature_version="s3v4"),
            )

    async def upload(self, *, key: str, data: bytes, content_type: str) -> None:
        if not self.enabled or self.client is None:
            raise RuntimeError("R2 no está configurado")
        await asyncio.to_thread(
            self.client.put_object,
            Bucket=self.bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
        )

    async def delete(self, key: str) -> None:
        if not self.enabled or self.client is None:
            return
        await asyncio.to_thread(
            self.client.delete_object,
            Bucket=self.bucket,
            Key=key,
        )

    async def open_download(self, key: str) -> R2DownloadStream:
        if not self.enabled or self.client is None:
            raise RuntimeError("R2 no está configurado")
        result = await asyncio.to_thread(self.client.get_object, Bucket=self.bucket, Key=key)
        return R2DownloadStream(result["Body"])

    def presigned_url(self, key: str, *, expires_in: int = 3600) -> str:
        if not self.enabled or self.client is None:
            raise RuntimeError("R2 no está configurado")
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": key},
            ExpiresIn=expires_in,
        )

    def public_or_presigned_url(self, key: str) -> str:
        if self.public_url:
            return f"{self.public_url}/{key.lstrip('/')}"
        return self.presigned_url(key)
