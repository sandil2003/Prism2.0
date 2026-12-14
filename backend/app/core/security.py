import hashlib
import hmac
import os
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple

import jwt
import httpx
from argon2 import PasswordHasher as Argon2Hasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError
from fastapi import HTTPException, status

from app.core.config import settings


def sanitize_filename(filename: str) -> str:
    """Sanitize uploaded filename to prevent directory traversal."""
    filename = os.path.basename(filename)
    return re.sub(r"[^a-zA-Z0-9_\-\.]", "_", filename)


def generate_secure_file_path(filename: str) -> Tuple[str, str]:
    """Generate a secure unique file ID and absolute storage path."""
    file_id = str(uuid.uuid4())
    safe_name = sanitize_filename(filename)
    target_path = os.path.join(settings.STORAGE_DIR, f"{file_id}_{safe_name}")
    return file_id, target_path


def validate_pdf_file(content_type: str, file_bytes: bytes) -> bool:
    """Validate MIME type, size limit, and %PDF magic header."""
    if content_type not in settings.ALLOWED_FILE_TYPES:
        return False
    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > settings.MAX_FILE_SIZE_MB:
        return False
    return file_bytes.startswith(b"%PDF")


def compute_sha256(data: bytes) -> str:
    """Return hex SHA-256 digest for content deduplication."""
    return hashlib.sha256(data).hexdigest()


class PasswordHasher:
    """Hashes passwords with Argon2id and verifies legacy PBKDF2 hashes."""

    def __init__(self) -> None:
        self._argon2 = Argon2Hasher()

    def hash(self, password: str) -> str:
        """Hash password using Argon2id."""
        return self._argon2.hash(password)

    def verify(self, plain_password: str, stored_hash: str) -> bool:
        """Verify against Argon2id or legacy salt$pbkdf2_hex format."""
        if not stored_hash:
            return False
        if stored_hash.startswith("$argon2"):
            try:
                return self._argon2.verify(stored_hash, plain_password)
            except (VerifyMismatchError, InvalidHashError):
                return False
        return self._verify_legacy_pbkdf2(plain_password, stored_hash)

    def needs_rehash(self, stored_hash: str) -> bool:
        """True if stored hash is legacy PBKDF2 or outdated Argon2 parameters."""
        if not stored_hash.startswith("$argon2"):
            return True
        return self._argon2.check_needs_rehash(stored_hash)

    @staticmethod
    def _verify_legacy_pbkdf2(plain_password: str, stored_hash: str) -> bool:
        try:
            salt, key_hex = stored_hash.split("$", 1)
            computed = hashlib.pbkdf2_hmac(
                "sha256",
                plain_password.encode("utf-8"),
                salt.encode("utf-8"),
                100000,
            )
            return hmac.compare_digest(computed.hex(), key_hex)
        except Exception:
            return False


class TokenManager:
    """Issues and validates short-lived JWT access tokens and opaque refresh tokens."""

    def __init__(
        self,
        secret_key: str = settings.SECRET_KEY,
        algorithm: str = settings.JWT_ALGORITHM,
        access_ttl_minutes: int = settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    ) -> None:
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._access_ttl_minutes = access_ttl_minutes

    def create_access_token(self, user_id: str, email: str) -> Tuple[str, str]:
        """Return (signed_jwt, jti) for authenticated user."""
        now = datetime.now(timezone.utc)
        jti = str(uuid.uuid4())
        payload: Dict[str, Any] = {
            "sub": user_id,
            "email": email,
            "jti": jti,
            "type": "access",
            "iat": now,
            "exp": now + timedelta(minutes=self._access_ttl_minutes),
        }
        token = jwt.encode(payload, self._secret_key, algorithm=self._algorithm)
        return token, jti

    def decode_access_token(self, token: str) -> Dict[str, Any]:
        """Decode and validate an access JWT; raises jwt.PyJWTError on failure."""
        payload = jwt.decode(token, self._secret_key, algorithms=[self._algorithm])
        if payload.get("type") != "access" or not payload.get("sub"):
            raise jwt.InvalidTokenError("Invalid token type or subject")
        return payload

    @staticmethod
    def generate_refresh_token() -> Tuple[str, str]:
        """Return (raw_opaque_token, sha256_hash) for DB persistence."""
        raw = secrets.token_urlsafe(48)
        return raw, TokenManager.hash_token(raw)

    @staticmethod
    def hash_token(raw_token: str) -> str:
        """Hash opaque refresh/reset/verification tokens before storage."""
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


# Module-level helpers preserved for backward compatibility
_default_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _default_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return _default_hasher.verify(plain_password, hashed_password)


async def verify_turnstile_token(
    token: Optional[str],
    remote_ip: Optional[str] = None,
    expected_action: Optional[str] = None,
) -> bool:
    """Verify Cloudflare Turnstile response (success, action, and optional hostname allowlist)."""
    secret = (settings.TURNSTILE_SECRET_KEY or "").strip()
    if not secret:
        return True
    if not isinstance(token, str) or not token.strip() or len(token) > 2048:
        return False

    payload: Dict[str, Any] = {"secret": secret, "response": token.strip()}
    if remote_ip:
        payload["remoteip"] = remote_ip

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://challenges.cloudflare.com/turnstile/v0/siteverify",
                data=payload,
            )
            if resp.status_code != 200:
                return False
            body = resp.json()
    except Exception:
        return False

    from app.core.logging import logger

    if body.get("success") is not True:
        logger.warning(
            f"Turnstile siteverify rejected: error_codes={body.get('error-codes')} hostname={body.get('hostname')}"
        )
        return False

    if expected_action:
        returned_action = body.get("action")
        if returned_action and returned_action != expected_action:
            logger.warning(
                f"Turnstile action mismatch: returned={returned_action} expected={expected_action}"
            )
            return False

    raw_hosts = (settings.TURNSTILE_ALLOWED_HOSTNAMES or "").strip()
    if raw_hosts:
        allowed = {h.strip().lower() for h in raw_hosts.split(",") if h.strip()}
        returned_host = str(body.get("hostname") or "").strip().lower()
        if allowed and returned_host not in allowed:
            logger.warning(
                f"Turnstile hostname mismatch: returned={returned_host} allowed={sorted(allowed)}"
            )
            return False

    return True


async def enforce_daily_analysis_quota(user_id: str, cache: Any) -> int:
    """
    Host-side Denial-of-Wallet (DoW) guard enforcing a per-user daily LLM analysis cap.
    Uses ICacheService counters keyed by UTC date so each user is bounded independently.
    """
    limit = settings.DAILY_ANALYSIS_LIMIT_PER_USER
    if limit <= 0:
        return 0
    utc_day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    key = f"quota:analysis:{user_id}:{utc_day}"
    count = await cache.incr(key, ttl_seconds=86400)
    if count > limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Daily analysis limit ({limit} papers/day) reached. Please try again tomorrow.",
        )
    return count
