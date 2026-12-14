"""Vercel Serverless ASGI entrypoint for Prism 2.0 FastAPI backend."""

import os
import sys
from pathlib import Path

# Vercel Functions have a read-only filesystem outside /tmp
os.environ.setdefault("STORAGE_DIR", "/tmp/storage")
os.environ.setdefault("MPLBACKEND", "Agg")
os.environ.setdefault("HOME", "/tmp")

_BACKEND_DIR = str(Path(__file__).resolve().parents[1])
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app.main import app  # noqa: E402, F401
