"""
Centralized path confinement, identifier sanitization, and constant-time auth helpers.
"""
from __future__ import annotations

import hmac
import re
from pathlib import Path
from typing import Optional

from app.config import settings

_IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_CATEGORY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _-]{0,63}$")

MIME_TO_SAFE_EXT = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


def resolve_confined_path(
    base_dir: Path,
    untrusted_subpath: str,
    allow_leading_slash: bool = False,
) -> Path:
    """
    Resolve a relative path strictly within base_dir.
    Rejects null bytes, absolute paths, drive letters, and '..' traversal.
    """
    if not untrusted_subpath or "\x00" in untrusted_subpath:
        raise ValueError("Invalid path input.")

    cleaned = untrusted_subpath.replace("\\", "/")
    if cleaned.startswith("/") or cleaned.startswith("//"):
        if not allow_leading_slash:
            raise ValueError("Absolute paths are not permitted.")
        cleaned = cleaned.lstrip("/")

    if not cleaned:
        raise ValueError("Empty path input.")

    candidate = Path(cleaned)
    if candidate.is_absolute() or (len(cleaned) >= 2 and cleaned[1] == ":"):
        raise ValueError("Absolute paths are not permitted.")

    base_resolved = base_dir.resolve()
    target_resolved = (base_resolved / candidate).resolve()

    if not target_resolved.is_relative_to(base_resolved):
        raise ValueError("Path traversal attempt detected.")

    return target_resolved


def resolve_project_override_path(override_path: str, project_root: Path) -> Path:
    """
    Validate an optional configured path override so it stays confined to project_root.
    """
    raw = (override_path or "").strip()
    if not raw or "\x00" in raw:
        raise ValueError("Invalid override path.")

    p = Path(raw)
    if not p.is_absolute():
        p = project_root / p

    resolved = p.resolve()
    root_resolved = project_root.resolve()
    if not resolved.is_relative_to(root_resolved):
        raise ValueError("Configured model path escapes project workspace.")
    return resolved


def sanitize_identifier(value: str, label: str = "identifier") -> str:
    """Validate an ID string contains only safe alphanumeric, underscore, or hyphen characters."""
    cleaned = (value or "").strip()
    if not _IDENTIFIER_RE.match(cleaned):
        raise ValueError(f"Invalid {label}.")
    return cleaned


def sanitize_category_name(value: str) -> str:
    """Validate and normalize a produce category name for safe directory/registry usage."""
    cleaned = re.sub(r"\s+", " ", (value or "").strip())
    if not _CATEGORY_RE.match(cleaned) or ".." in cleaned:
        raise ValueError("Produce category name must be 1-64 alphanumeric/space/hyphen characters.")
    return cleaned


def safe_filename(filename: Optional[str], fallback: str = "upload") -> str:
    """Return a basename-only filename stripped of directory components."""
    if not filename:
        return fallback
    name = Path(filename.replace("\\", "/")).name.strip()
    if not name or name in {".", ".."}:
        return fallback
    return name[:128]


def verify_admin_passcode(provided_code: Optional[str]) -> bool:
    """Constant-time verification of the configured ADMIN_PASSCODE."""
    expected = (settings.admin_passcode or "").strip()
    provided = (provided_code or "").strip()
    if not expected or not provided:
        return False
    return hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8"))
