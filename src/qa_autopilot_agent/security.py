"""Security helpers for redacting test reports."""

from __future__ import annotations

import re
from typing import Any

SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|token|secret|password)(['\"\s:=]+)([A-Za-z0-9_\-\.]{8,})"),
    re.compile(r"(?i)(authorization:\s*bearer\s+)([A-Za-z0-9_\-\.]+)"),
]
SECRET_KEY_RE = re.compile(r"(?i)(api[_-]?key|token|secret|password|authorization)")


def redact(text: str) -> str:
    """Redact common secret shapes from logs and reports."""
    redacted = text
    for pattern in SECRET_PATTERNS:
        if pattern.groups >= 3:
            redacted = pattern.sub(r"\1\2[REDACTED]", redacted)
        else:
            redacted = pattern.sub(r"\1[REDACTED]", redacted)
    return redacted


def contains_secret_material(value: Any) -> bool:
    """Detect secret-shaped keys or values before they are written into generated code."""
    if isinstance(value, dict):
        return any(
            SECRET_KEY_RE.search(str(key)) is not None or contains_secret_material(item)
            for key, item in value.items()
        )
    if isinstance(value, list | tuple | set):
        return any(contains_secret_material(item) for item in value)
    if isinstance(value, str):
        return redact(value) != value
    return False
