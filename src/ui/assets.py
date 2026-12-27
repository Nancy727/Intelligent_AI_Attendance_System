"""Helpers to embed small static images without extra HTTP requests."""

from functools import lru_cache
from pathlib import Path
from typing import Optional
import base64
import mimetypes


@lru_cache(maxsize=32)
def data_uri_for_file(path: str) -> Optional[str]:
    """Return a base64 data URI for a local image file, or None if missing.

    Embedding small images directly in the page removes the extra request to
    Streamlit's media endpoint and the per-rerun file read and hash. The result
    is cached, so each file is read and encoded only once per process.
    """
    file_path = Path(path)
    if not file_path.is_file():
        return None
    mime = mimetypes.guess_type(file_path.name)[0] or "image/png"
    encoded = base64.b64encode(file_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def data_uri_for_bytes(data: bytes, mime: str = "image/png") -> str:
    """Return a base64 data URI for in-memory image bytes (for example a QR code)."""
    encoded = base64.b64encode(data).decode("ascii")
    return f"data:{mime};base64,{encoded}"
