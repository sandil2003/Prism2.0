import os
import re
import uuid
from app.core.config import settings

def sanitize_filename(filename: str) -> str:
    """Sanitize uploaded filename to prevent directory traversal."""
    filename = os.path.basename(filename)
    filename = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', filename)
    return filename

def generate_secure_file_path(filename: str) -> tuple[str, str]:
    """Generates a secure unique file ID and absolute path."""
    file_id = str(uuid.uuid4())
    safe_name = sanitize_filename(filename)
    target_filename = f"{file_id}_{safe_name}"
    target_path = os.path.join(settings.STORAGE_DIR, target_filename)
    return file_id, target_path

def validate_pdf_file(content_type: str, file_bytes: bytes) -> bool:
    """Validate file type and size limits."""
    if content_type not in settings.ALLOWED_FILE_TYPES:
        return False
    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > settings.MAX_FILE_SIZE_MB:
        return False
    # Check PDF magic bytes (%PDF-)
    if not file_bytes.startswith(b"%PDF"):
        return False
    return True


import hashlib
import hmac
import secrets


def hash_password(password: str) -> str:
    """Hash a password using PBKDF2 with HMAC-SHA256 and a random salt."""
    salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100000,
    )
    return f"{salt}${key.hex()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against the stored salt$hash."""
    try:
        salt, key_hex = hashed_password.split("$", 1)
        computed_key = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt.encode("utf-8"),
            100000,
        )
        return hmac.compare_digest(computed_key.hex(), key_hex)
    except Exception:
        return False

