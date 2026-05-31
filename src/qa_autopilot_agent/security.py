"""Security helpers for redacting test reports."""

from __future__ import annotations

import re

SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|token|secret|password)(['\"\s:=]+)([A-Za-z0-9_\-\.]{8,})"),
    re.compile(r"(?i)(authorization:\s*bearer\s+)([A-Za-z0-9_\-\.]+)"),
]


def redact(text: str) -> str:
    """Redact common secret shapes from logs and reports."""
    redacted = text
    for pattern in SECRET_PATTERNS:
        if pattern.groups >= 3:
            redacted = pattern.sub(r"\1\2[REDACTED]", redacted)
        else:
            redacted = pattern.sub(r"\1[REDACTED]", redacted)
    return redacted

