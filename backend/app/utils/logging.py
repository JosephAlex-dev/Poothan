import logging
import re
import sys

_SECRET_PATTERNS = [
    (re.compile(r"AQ\.[A-Za-z0-9_\-]{12,}"), "[REDACTED_GEMINI_KEY]"),
    (re.compile(r"AIza[A-Za-z0-9_\-]{20,}"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"([?&]key=)[^&\s\"']+"), r"\1[REDACTED]"),
    (re.compile(r"(x-goog-api-key['\"]?\s*[:=]\s*['\"]?)[^\s,'\"\}]+", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]+", re.IGNORECASE), r"\1[REDACTED]"),
]


def redact_secrets(text: str) -> str:
    """Redact API keys, tokens, and credential strings from log or error messages."""
    if not text:
        return text
    masked = str(text)
    for pattern, replacement in _SECRET_PATTERNS:
        masked = pattern.sub(replacement, masked)
    return masked


class SecretRedactingFilter(logging.Filter):
    """Logging filter that strips any accidental API keys or tokens before emission."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_secrets(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    redact_secrets(a) if isinstance(a, str) else a for a in record.args
                )
            elif isinstance(record.args, dict):
                record.args = {
                    k: redact_secrets(v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
        return True


def setup_logger():
    logger = logging.getLogger("poothan_backend")
    logger.setLevel(logging.INFO)
    redactor = SecretRedactingFilter()

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        handler.setFormatter(formatter)
        handler.addFilter(redactor)
        logger.addHandler(handler)

    # Also protect httpx/uvicorn logs from ever printing sensitive headers/URLs
    for ext_logger_name in ("httpx", "httpcore", "uvicorn.error"):
        ext_logger = logging.getLogger(ext_logger_name)
        if not any(isinstance(f, SecretRedactingFilter) for f in ext_logger.filters):
            ext_logger.addFilter(redactor)

    return logger


logger = setup_logger()


def log_request(
    endpoint: str,
    file_type: str = None,
    file_size: int = None,
    stage: str = "started",
    error: str = None,
):
    """Logs API requests safely without exposing secrets or raw file contents."""
    msg = f"Endpoint: {endpoint} | Stage: {stage}"
    if file_type:
        msg += f" | Type: {file_type}"
    if file_size:
        msg += f" | Size: {file_size} bytes"
    if error:
        msg += f" | Error: {redact_secrets(error)}"
        logger.error(msg)
    else:
        logger.info(msg)
