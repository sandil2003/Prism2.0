"""Pure-async S3-compatible object storage (Backblaze B2 Private Bucket / Cloudflare R2) using SigV4."""

from __future__ import annotations

import hashlib
import hmac
import uuid
from datetime import datetime, timezone
from typing import Dict, Optional, Tuple
from urllib.parse import quote, urlencode, urlparse

import httpx

from app.core.security import sanitize_filename
from app.services.storage.file_storage_service import IFileStorageService


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _derive_signing_key(secret_key: str, date_stamp: str, region: str, service: str = "s3") -> bytes:
    k_date = _hmac_sha256(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = _hmac_sha256(k_date, region)
    k_service = _hmac_sha256(k_region, service)
    return _hmac_sha256(k_service, "aws4_request")


class S3CompatibleFileStorageService(IFileStorageService):
    """
    Lightweight, dependency-free S3-compatible implementation of IFileStorageService.
    Uses AWS SigV4 + httpx.AsyncClient so Backblaze B2 Private Buckets (or R2/S3) work
    without heavy boto3/botocore dependencies.
    """

    def __init__(
        self,
        endpoint_url: str,
        region: str,
        bucket_name: str,
        access_key_id: str,
        secret_access_key: str,
        timeout_seconds: float = 60.0,
    ) -> None:
        self._endpoint_url = endpoint_url.rstrip("/")
        parsed = urlparse(self._endpoint_url)
        self._host = parsed.netloc
        self._region = region
        self._bucket = bucket_name
        self._access_key = access_key_id
        self._secret_key = secret_access_key
        self._timeout = timeout_seconds

    def to_uri(self, object_key: str) -> str:
        clean_key = object_key.lstrip("/")
        return f"s3://{self._bucket}/{clean_key}"

    def extract_object_key(self, file_path_or_uri: str) -> str:
        prefix = f"s3://{self._bucket}/"
        if file_path_or_uri.startswith(prefix):
            return file_path_or_uri[len(prefix):]
        if file_path_or_uri.startswith("s3://"):
            # Fallback if bucket differs
            _, _, remainder = file_path_or_uri[5:].partition("/")
            return remainder
        return file_path_or_uri.lstrip("/")

    def _object_url(self, object_key: str) -> str:
        clean_key = quote(object_key.lstrip("/"), safe="/~-._")
        return f"{self._endpoint_url}/{self._bucket}/{clean_key}"

    def _canonical_uri(self, object_key: str) -> str:
        clean_key = quote(object_key.lstrip("/"), safe="/~-._")
        return f"/{self._bucket}/{clean_key}"

    def _sign_headers(
        self,
        method: str,
        object_key: str,
        payload: bytes = b"",
        content_type: Optional[str] = None,
    ) -> Dict[str, str]:
        now = datetime.now(timezone.utc)
        amz_date = now.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = now.strftime("%Y%m%d")
        payload_hash = _sha256_hex(payload)

        headers_to_sign: Dict[str, str] = {
            "host": self._host,
            "x-amz-content-sha256": payload_hash,
            "x-amz-date": amz_date,
        }
        if content_type:
            headers_to_sign["content-type"] = content_type

        sorted_keys = sorted(headers_to_sign.keys())
        canonical_headers = "".join(f"{k}:{headers_to_sign[k]}\n" for k in sorted_keys)
        signed_headers = ";".join(sorted_keys)

        canonical_request = "\n".join(
            [
                method.upper(),
                self._canonical_uri(object_key),
                "",
                canonical_headers,
                signed_headers,
                payload_hash,
            ]
        )

        credential_scope = f"{date_stamp}/{self._region}/s3/aws4_request"
        string_to_sign = "\n".join(
            [
                "AWS4-HMAC-SHA256",
                amz_date,
                credential_scope,
                _sha256_hex(canonical_request.encode("utf-8")),
            ]
        )
        signing_key = _derive_signing_key(self._secret_key, date_stamp, self._region)
        signature = hmac.new(signing_key, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

        auth_header = (
            f"AWS4-HMAC-SHA256 Credential={self._access_key}/{credential_scope}, "
            f"SignedHeaders={signed_headers}, Signature={signature}"
        )
        out_headers = {
            "x-amz-content-sha256": payload_hash,
            "x-amz-date": amz_date,
            "Authorization": auth_header,
        }
        if content_type:
            out_headers["Content-Type"] = content_type
        return out_headers

    def _generate_presigned_url(
        self,
        method: str,
        object_key: str,
        ttl_seconds: int = 300,
        content_type: Optional[str] = None,
    ) -> str:
        now = datetime.now(timezone.utc)
        amz_date = now.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = now.strftime("%Y%m%d")
        credential_scope = f"{date_stamp}/{self._region}/s3/aws4_request"

        headers_to_sign: Dict[str, str] = {"host": self._host}
        if content_type and method.upper() == "PUT":
            headers_to_sign["content-type"] = content_type
        sorted_header_keys = sorted(headers_to_sign.keys())
        canonical_headers = "".join(f"{k}:{headers_to_sign[k]}\n" for k in sorted_header_keys)
        signed_headers = ";".join(sorted_header_keys)

        query_params = [
            ("X-Amz-Algorithm", "AWS4-HMAC-SHA256"),
            ("X-Amz-Credential", f"{self._access_key}/{credential_scope}"),
            ("X-Amz-Date", amz_date),
            ("X-Amz-Expires", str(max(1, min(ttl_seconds, 3600)))),
            ("X-Amz-SignedHeaders", signed_headers),
        ]
        canonical_query = urlencode(sorted(query_params, key=lambda kv: kv[0]), quote_via=quote)

        canonical_request = "\n".join(
            [
                method.upper(),
                self._canonical_uri(object_key),
                canonical_query,
                canonical_headers,
                signed_headers,
                "UNSIGNED-PAYLOAD",
            ]
        )
        string_to_sign = "\n".join(
            [
                "AWS4-HMAC-SHA256",
                amz_date,
                credential_scope,
                _sha256_hex(canonical_request.encode("utf-8")),
            ]
        )
        signing_key = _derive_signing_key(self._secret_key, date_stamp, self._region)
        signature = hmac.new(signing_key, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

        return f"{self._object_url(object_key)}?{canonical_query}&X-Amz-Signature={signature}"

    def generate_presigned_upload_url(
        self,
        object_key: str,
        content_type: str = "application/pdf",
        ttl_seconds: int = 300,
    ) -> str:
        """Issue a short-lived SigV4 presigned PUT URL for direct browser-to-B2/R2 upload."""
        return self._generate_presigned_url(
            method="PUT",
            object_key=object_key,
            ttl_seconds=ttl_seconds,
            content_type=content_type,
        )

    def generate_presigned_download_url(self, object_key: str, ttl_seconds: int = 300) -> str:
        """Issue a short-lived SigV4 presigned GET URL for private object retrieval."""
        return self._generate_presigned_url(method="GET", object_key=object_key, ttl_seconds=ttl_seconds)

    async def _put_object(self, object_key: str, content: bytes, content_type: str) -> str:
        headers = self._sign_headers("PUT", object_key, payload=content, content_type=content_type)
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.put(self._object_url(object_key), content=content, headers=headers)
            resp.raise_for_status()
        return self.to_uri(object_key)

    async def save_file(self, filename: str, content: bytes) -> Tuple[str, str]:
        file_id = str(uuid.uuid4())
        safe_name = sanitize_filename(filename)
        object_key = f"papers/{file_id}_{safe_name}"
        uri = await self._put_object(object_key, content, "application/pdf")
        return file_id, uri

    async def read_file(self, file_path: str) -> bytes:
        object_key = self.extract_object_key(file_path)
        headers = self._sign_headers("GET", object_key)
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.get(self._object_url(object_key), headers=headers)
            resp.raise_for_status()
            return resp.content

    async def delete_file(self, file_path: str) -> bool:
        object_key = self.extract_object_key(file_path)
        headers = self._sign_headers("DELETE", object_key)
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.delete(self._object_url(object_key), headers=headers)
            return resp.status_code in (200, 202, 204, 404)

    async def save_figure(self, paper_id: str, filename: str, content: bytes) -> str:
        safe_name = sanitize_filename(filename)
        object_key = f"figures/{paper_id}/{safe_name}"
        ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else "webp"
        mime = {"webp": "image/webp", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg"}.get(
            ext, "application/octet-stream"
        )
        return await self._put_object(object_key, content, mime)

    async def save_graph(self, filename: str, content: bytes) -> str:
        safe_name = sanitize_filename(filename)
        object_key = f"graphs/{safe_name}"
        return await self._put_object(object_key, content, "image/png")
