"""Secret and PII redaction for untrusted telemetry, evidence, logs, and exports."""

import re
from typing import Any


SECRET_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"), "[REDACTED:PRIVATE_KEY]"),
    (re.compile(r"\bBearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE), "Bearer [REDACTED:TOKEN]"),
    (re.compile(r"\bBasic\s+[A-Za-z0-9+/=]{8,}", re.IGNORECASE), "Basic [REDACTED:CREDENTIALS]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"), "[REDACTED:JWT]"),
    (re.compile(r"\b(sk-[A-Za-z0-9_-]{12,}|AIza[0-9A-Za-z\-_]{20,}|ghp_[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16})\b"), "[REDACTED:API_KEY]"),
    (re.compile(r"((?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^:\s]+:)[^@\s]+(@)"), r"\1[REDACTED:PASSWORD]\2"),
    (re.compile(r"(?i)\b(password|passwd|pwd|secret|api_key|apikey|access_token|refresh_token|client_secret|auth_token|private_key)\s*([:=])\s*(['\"]?)[^\s,'\";\}]+\3"), r"\1\2[REDACTED:SECRET]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED:EMAIL]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED:SSN]"),
    (re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b"), "[REDACTED:PHONE]"),
    (re.compile(r"\b(?:\d[ -]*?){13,16}\b"), "[REDACTED:CARD_NUMBER]"),
]


def redact_text(text: str) -> str:
    """Mask secrets and personal data while preserving operational error context."""
    if not text:
        return text
    masked = text
    for pattern, replacement in SECRET_PATTERNS:
        masked = pattern.sub(replacement, masked)
    return masked


def redact_data(value: Any) -> Any:
    """Recursively mask strings inside dicts/lists without mutating caller objects."""
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, list):
        return [redact_data(item) for item in value]
    if isinstance(value, tuple):
        return [redact_data(item) for item in value]
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for key, val in value.items():
            lowered = str(key).lower()
            if any(tok in lowered for tok in ("password", "secret", "private_key", "api_key", "access_token", "auth_token", "jwt")):
                redacted[key] = "[REDACTED:SECRET_FIELD]" if val else val
            else:
                redacted[key] = redact_data(val)
        return redacted
    return value
