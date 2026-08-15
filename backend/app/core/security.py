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
