import base64
import hashlib
from abc import ABC, abstractmethod
from typing import Optional, Sequence

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


class ISecretCipher(ABC):
    """Contract for symmetric encryption and safe display masking of user API keys."""

    @abstractmethod
    def encrypt(self, plaintext: str) -> str:
        """Encrypt a plaintext API key into an opaque ciphertext token."""
        pass

    @abstractmethod
    def decrypt(self, ciphertext: str) -> str:
        """Decrypt a stored ciphertext token back to the plaintext API key."""
        pass

    @abstractmethod
    def mask_key(self, raw_key: str) -> str:
        """Return a non-reconstructible masked preview of the API key."""
        pass


class FernetSecretCipher(ISecretCipher):
    """Fernet (AES-128-CBC + HMAC-SHA256) cipher with domain-separated key derivation."""

    _DERIVATION_PREFIX = b"prism-byok-fernet-v1:"

    def __init__(self, secret_material: Optional[str] = None) -> None:
        raw_secret = (
            secret_material
            if secret_material is not None
            else (settings.API_KEY_ENCRYPTION_KEY or settings.SECRET_KEY)
        )
        if not raw_secret or not raw_secret.strip():
            raise ValueError("Encryption secret material must not be empty.")
        self._fernet = self._build_fernet(raw_secret.strip())

    @classmethod
    def _build_fernet(cls, secret_material: str) -> Fernet:
        raw_bytes = secret_material.encode("utf-8")
        try:
            return Fernet(raw_bytes)
        except Exception:
            digest = hashlib.sha256(cls._DERIVATION_PREFIX + raw_bytes).digest()
            derived_key = base64.urlsafe_b64encode(digest)
            return Fernet(derived_key)

    def encrypt(self, plaintext: str) -> str:
        cleaned = (plaintext or "").strip()
        if not cleaned:
            raise ValueError("API key must not be empty.")
        token = self._fernet.encrypt(cleaned.encode("utf-8"))
        return token.decode("utf-8")

    def decrypt(self, ciphertext: str) -> str:
        cleaned = (ciphertext or "").strip()
        if not cleaned:
            raise ValueError("Encrypted API key payload is empty.")
        try:
            plaintext = self._fernet.decrypt(cleaned.encode("utf-8"))
            return plaintext.decode("utf-8")
        except InvalidToken as exc:
            raise ValueError("Failed to decrypt stored API key.") from exc

    def mask_key(self, raw_key: str) -> str:
        cleaned = (raw_key or "").strip()
        if len(cleaned) >= 10:
            return f"{cleaned[:4]}••••{cleaned[-4:]}"
        if len(cleaned) >= 4:
            return f"••••{cleaned[-2:]}"
        return "••••"


class SecretSanitizer:
    """Scrubs raw secret values and normalizes provider exceptions into user-safe messages."""

    _MAX_DETAIL_CHARS = 220

    @classmethod
    def sanitize_error(cls, exc: Exception, secrets: Sequence[Optional[str]] = ()) -> str:
        raw_message = str(exc) or exc.__class__.__name__
        scrubbed = raw_message
        for secret in secrets:
            if secret and secret.strip():
                scrubbed = scrubbed.replace(secret.strip(), "[REDACTED]")

        lowered = scrubbed.lower()
        if any(
            token in lowered
            for token in (
                "401",
                "403",
                "api_key_invalid",
                "invalid_api_key",
                "invalid api key",
                "incorrect api key",
                "authentication",
                "permission_denied",
                "unauthorized",
            )
        ):
            prefix = "API key authentication failed. Please check that your API key is valid and active."
        elif any(
            token in lowered
            for token in (
                "429",
                "quota",
                "rate_limit",
                "rate limit",
                "resource_exhausted",
                "insufficient_quota",
                "too many requests",
            )
        ):
            prefix = (
                "Your API provider returned a quota or rate-limit error. "
                "Check your provider billing/limits and try again."
            )
        elif any(token in lowered for token in ("404", "not_found", "model_not_found", "does not exist")):
            prefix = "The selected model was not found or is not accessible with your API key."
        elif any(token in lowered for token in ("timeout", "timed out", "connecterror", "connection error")):
            prefix = "Could not reach the LLM provider (network timeout). Please try again."
        else:
            prefix = "Inference failed with your configured API key."

        brief = " ".join(scrubbed.split())
        if len(brief) > cls._MAX_DETAIL_CHARS:
            brief = brief[: cls._MAX_DETAIL_CHARS - 3] + "..."
        if brief:
            return f"{prefix} ({brief})"
        return prefix


def build_secret_cipher() -> ISecretCipher:
    """Factory creating the configured symmetric secret cipher."""
    return FernetSecretCipher()
