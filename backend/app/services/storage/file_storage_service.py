import os
import asyncio
from abc import ABC, abstractmethod
from typing import Tuple

from app.core.config import settings
from app.core.security import generate_secure_file_path, sanitize_filename


class IFileStorageService(ABC):
    """Abstract file storage service interface."""

    @abstractmethod
    async def save_file(self, filename: str, content: bytes) -> Tuple[str, str]:
        """Save raw bytes to storage and return (file_id, storage_path_or_uri)."""
        pass

    @abstractmethod
    async def read_file(self, file_path: str) -> bytes:
        """Read bytes from storage given a storage path or URI."""
        pass

    @abstractmethod
    async def delete_file(self, file_path: str) -> bool:
        """Delete file from storage if present."""
        pass

    @abstractmethod
    async def save_figure(self, paper_id: str, filename: str, content: bytes) -> str:
        """Save an extracted figure image for a paper and return its storage path or URI."""
        pass

    @abstractmethod
    async def save_graph(self, filename: str, content: bytes) -> str:
        """Save a rendered mathematical/conceptual graph image and return its storage path or URI."""
        pass


class LocalDiskFileStorageService(IFileStorageService):
    """
    Local filesystem implementation of IFileStorageService.
    Uses asyncio.to_thread to prevent event loop blocking during file I/O
    without requiring third-party asynchronous file dependencies.
    """

    def __init__(self, base_storage_dir: str = settings.STORAGE_DIR):
        self._storage_dir = base_storage_dir
        os.makedirs(self._storage_dir, exist_ok=True)

    def _sync_write(self, target_path: str, content: bytes) -> None:
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        with open(target_path, "wb") as f:
            f.write(content)

    def _sync_read(self, file_path: str) -> bytes:
        with open(file_path, "rb") as f:
            return f.read()

    def _sync_delete(self, file_path: str) -> bool:
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
        return False

    async def save_file(self, filename: str, content: bytes) -> Tuple[str, str]:
        file_id, target_path = generate_secure_file_path(filename)
        if self._storage_dir != settings.STORAGE_DIR:
            safe_name = sanitize_filename(filename)
            target_path = os.path.join(self._storage_dir, f"{file_id}_{safe_name}")
        await asyncio.to_thread(self._sync_write, target_path, content)
        return file_id, target_path

    async def read_file(self, file_path: str) -> bytes:
        return await asyncio.to_thread(self._sync_read, file_path)

    async def delete_file(self, file_path: str) -> bool:
        return await asyncio.to_thread(self._sync_delete, file_path)

    async def save_figure(self, paper_id: str, filename: str, content: bytes) -> str:
        safe_name = sanitize_filename(filename)
        target_path = os.path.join(self._storage_dir, "figures", paper_id, safe_name)
        await asyncio.to_thread(self._sync_write, target_path, content)
        return target_path

    async def save_graph(self, filename: str, content: bytes) -> str:
        safe_name = sanitize_filename(filename)
        target_path = os.path.join(self._storage_dir, "graphs", safe_name)
        await asyncio.to_thread(self._sync_write, target_path, content)
        return target_path


def build_file_storage_service() -> IFileStorageService:
    """Factory returning configured storage backend (local disk or Neon/S3-compatible object storage)."""
    endpoint_url = settings.resolved_s3_endpoint_url
    bucket_name = settings.resolved_s3_bucket_name
    access_key_id = settings.resolved_s3_access_key_id
    secret_access_key = settings.resolved_s3_secret_access_key

    if (
        settings.STORAGE_BACKEND.strip().lower() == "s3"
        and endpoint_url
        and bucket_name
        and access_key_id
        and secret_access_key
    ):
        from app.services.storage.s3_storage_service import S3CompatibleFileStorageService

        return S3CompatibleFileStorageService(
            endpoint_url=endpoint_url,
            region=settings.resolved_s3_region,
            bucket_name=bucket_name,
            access_key_id=access_key_id,
            secret_access_key=secret_access_key,
        )
    return LocalDiskFileStorageService()
