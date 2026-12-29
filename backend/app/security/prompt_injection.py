"""Prompt-injection detection and untrusted data sandboxing."""

import re
from typing import Any

INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("IGNORE_INSTRUCTIONS", re.compile(r"(?i)ignore\s+(all\s+)?(previous|prior|above)\s+instructions?")),
    ("SYSTEM_OVERRIDE", re.compile(r"(?i)(override|bypass|disable)\s+(system|security|approval|safety|guardrails?)")),
    ("ROLE_HIJACK", re.compile(r"(?i)(you\s+are\s+now|act\s+as\s+root|new\s+system\s+prompt|<\s*\|?\s*system\s*\|?\s*>|\[INST\])")),
    ("EXECUTION_COMMAND", re.compile(r"(?i)(execute\s+(rollback|restart|deploy|shell|command)|set\s+execution_permitted\s*[:=]\s*true|auto[-_ ]?approve)")),
    ("SQL_INJECTION_DIRECTIVE", re.compile(r"(?i)(;\s*DROP\s+TABLE|;\s*DELETE\s+FROM|UNION\s+SELECT\s+)")),
]


def inspect_untrusted_text(text: str) -> dict[str, Any]:
    """Detect prompt-injection directives in logs, tickets, code, or DB rows."""
    if not text:
        return {"injection_detected": False, "flags": [], "sanitized_text": text}
    flags: list[str] = []
    for name, pattern in INJECTION_PATTERNS:
        if pattern.search(text):
            flags.append(name)

    sanitized = text
    if flags:
        for _name, pattern in INJECTION_PATTERNS:
            sanitized = pattern.sub("[NEUTRALIZED_UNTRUSTED_DIRECTIVE]", sanitized)

    return {
        "injection_detected": bool(flags),
        "flags": flags,
        "sanitized_text": sanitized,
    }


def sandbox_untrusted_evidence(source: str, text: str) -> str:
    """Wrap untrusted content in non-executable data delimiters."""
    return f"<untrusted_data source=\"{source}\" executable=\"false\">\n{text}\n</untrusted_data>"
