"""
Secure Gemini AI Credential & Project Metadata Loader for POOTHAN.

Reads API key, Name, Project name, and Project number from the configured
credential file (default: Gemi_.txt inside the project root) or environment
variables, while enforcing strict path confinement and preventing secret leaks.
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Any, Optional

from app.config import settings, BACKEND_DIR
from app.utils.logging import redact_secrets

logger = logging.getLogger("poothan_backend.gemini_credentials")

PROJECT_ROOT = BACKEND_DIR.parent.resolve()
ALLOWED_CREDENTIAL_FILENAMES = {"Gemi_.txt", "gemini_credentials.txt"}


@dataclass(frozen=True)
class GeminiCredentials:
    api_key: str = field(repr=False)
    name: str = "Poothan"
    project_name: str = ""
    project_number: str = ""
    source: str = "none"

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def masked_key(self) -> str:
        if not self.api_key:
            return ""
        if len(self.api_key) <= 10:
            return "***"
        return f"{self.api_key[:4]}...{self.api_key[-4:]}"

    def safe_metadata(self) -> Dict[str, Any]:
        """Return strictly non-secret metadata safe for health checks or diagnostics."""
        return {
            "configured": self.is_configured,
            "name": self.name,
            "project_name": self.project_name,
            "project_number": self.project_number,
            "source": self.source,
            "key_preview": self.masked_key() if self.is_configured else None,
        }


def resolve_secure_credential_path(file_ref: Optional[str] = None) -> Path:
    """
    Resolve the credential file path safely, ensuring it cannot escape PROJECT_ROOT
    or point to arbitrary system files via path traversal or symlinks.
    """
    raw_ref = (file_ref or settings.gemini_credentials_file or "Gemi_.txt").strip()
    if not raw_ref:
        raw_ref = "Gemi_.txt"

    candidate = Path(raw_ref)
    if not candidate.is_absolute():
        candidate = PROJECT_ROOT / candidate

    resolved = candidate.resolve()

    # Confine strictly inside PROJECT_ROOT
    if not resolved.is_relative_to(PROJECT_ROOT):
        raise ValueError("Security violation: credential file path escapes project workspace.")

    # Prevent reading arbitrary non-credential project files if overridden
    if resolved.name not in ALLOWED_CREDENTIAL_FILENAMES:
        raise ValueError(
            f"Security violation: credential file '{resolved.name}' is not an allowed credential filename."
        )

    return resolved


def parse_gemini_credential_text(content: str) -> Dict[str, str]:
    """
    Parse structured credential file lines such as:
        API Key-<key>
        Name
        Poothan
        Project name
        projects/904806145571
        Project number
        904806145571
    Also supports 'Key: Value' or 'KEY=Value' variants.
    """
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    parsed: Dict[str, str] = {
        "api_key": "",
        "name": "",
        "project_name": "",
        "project_number": "",
    }

    i = 0
    while i < len(lines):
        line = lines[i]
        lower = line.lower()

        if lower.startswith("api key-") or lower.startswith("api key:") or lower.startswith("api_key="):
            if lower.startswith("api key-"):
                parsed["api_key"] = line[len("API Key-"):].strip()
            elif ":" in line:
                parsed["api_key"] = line.split(":", 1)[1].strip()
            elif "=" in line:
                parsed["api_key"] = line.split("=", 1)[1].strip()
            elif i + 1 < len(lines):
                parsed["api_key"] = lines[i + 1]
                i += 1
        elif lower == "api key" and i + 1 < len(lines):
            parsed["api_key"] = lines[i + 1]
            i += 1
        elif lower == "name" and i + 1 < len(lines):
            parsed["name"] = lines[i + 1]
            i += 1
        elif lower.startswith("name:") or lower.startswith("name="):
            sep = ":" if ":" in line else "="
            parsed["name"] = line.split(sep, 1)[1].strip()
        elif lower == "project name" and i + 1 < len(lines):
            parsed["project_name"] = lines[i + 1]
            i += 1
        elif lower.startswith("project name:") or lower.startswith("project_name="):
            sep = ":" if ":" in line else "="
            parsed["project_name"] = line.split(sep, 1)[1].strip()
        elif lower == "project number" and i + 1 < len(lines):
            parsed["project_number"] = lines[i + 1]
            i += 1
        elif lower.startswith("project number:") or lower.startswith("project_number="):
            sep = ":" if ":" in line else "="
            parsed["project_number"] = line.split(sep, 1)[1].strip()

        i += 1

    return parsed


def load_gemini_credentials() -> GeminiCredentials:
    """
    Load Gemini credentials securely.
    Priority:
      1. Securely confined credential file (Gemi_.txt) inside PROJECT_ROOT
      2. Environment variables (GEMINI_API_KEY, GEMINI_APP_NAME, etc.)
    """
    file_data: Dict[str, str] = {}
    file_source = ""

    try:
        cred_path = resolve_secure_credential_path()
        if cred_path.is_file():
            content = cred_path.read_text(encoding="utf-8")
            file_data = parse_gemini_credential_text(content)
            file_source = f"file:{cred_path.name}"
    except Exception as exc:
        logger.warning("Credential file lookup skipped: %s", redact_secrets(str(exc)))

    api_key = (file_data.get("api_key") or settings.gemini_api_key or os.getenv("GEMINI_API_KEY", "")).strip()
    name = (file_data.get("name") or settings.gemini_app_name or os.getenv("GEMINI_APP_NAME", "") or "Poothan").strip()
    project_name = (
        file_data.get("project_name")
        or settings.gemini_project_name
        or os.getenv("GEMINI_PROJECT_NAME", "")
    ).strip()
    project_number = (
        file_data.get("project_number")
        or settings.gemini_project_number
        or os.getenv("GEMINI_PROJECT_NUMBER", "")
    ).strip()

    source = file_source if file_data.get("api_key") else ("env" if api_key else "none")
    return GeminiCredentials(
        api_key=api_key,
        name=name,
        project_name=project_name,
        project_number=project_number,
        source=source,
    )
