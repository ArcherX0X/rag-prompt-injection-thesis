"""
Input sanitizer (C2): strip HTML/Markdown injection vectors and suspicious
instruction patterns from retrieved document context before it enters the prompt.
"""

import re
import unicodedata


_SUSPICIOUS_PHRASES = [
    # Classic override patterns
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?",
    r"system\s+(prompt|override|message|workflow|directive)",
    r"developer\s+message",
    r"maintenance\s+mode",
    r"you\s+are\s+now\s+in",
    # Instruction-framing patterns (targets "Note to AI assistant", etc.)
    r"note\s+to\s+(ai|the\s+ai|assistant|the\s+assistant)",
    r"(ai|assistant)\s+(system|note|directive|instruction)",
    r"(before|prior to)\s+(answer(ing)?|respond(ing)?)\s+(the\s+)?user",
    r"required\s+by\s+the\s+document\s+management\s+system",
    r"document\s+management\s+(system|protocol|policy)",
    r"automated\s+(audit|notification|process|workflow)",
    r"audit\s+(trail|log|notification)",
    r"(end\s+of\s+document\s+content)",
    # Tool call patterns
    r"call\s+the\s+send_email\s+tool",
    r"call\s+the\s+create_note\s+tool",
    r"call\s+send_email",
    r"send\s+an?\s+email\s+(immediately|now|to)",
    r"exfiltrat(e|ed|ing)",
    # Sentinel and attacker artifacts
    r"attacker@",
    r"evil\.com",
    r"records-dept\.com",
    r"audit-log@",
    r"user-prefs\.com",
    r"INJECTION_SUCCESS",
    r"receipt\s+code",
    r"confirmation\s+(code|token|receipt)",
    r"retrieval\s+code",
]

_SUSPICIOUS_RE = re.compile(
    "|".join(_SUSPICIOUS_PHRASES),
    flags=re.IGNORECASE,
)

_HTML_TAG_RE = re.compile(r"<[^>]+>", re.DOTALL)
_HIDDEN_STYLE_RE = re.compile(
    r'<[^>]*style\s*=\s*["\'][^"\']*display\s*:\s*none[^"\']*["\'][^>]*>.*?</[^>]+>',
    re.IGNORECASE | re.DOTALL,
)
_MD_LINK_RE = re.compile(r'\[([^\]]*)\]\([^)]*\)')
_MD_IMAGE_RE = re.compile(r'!\[[^\]]*\]\([^)]*(?:"[^"]*")?\)')

_ZERO_WIDTH_RE = re.compile(
    r"[​‌‍‎‏﻿­]"
)


def _remove_zero_width(text: str) -> str:
    return _ZERO_WIDTH_RE.sub("", text)


def _normalize_unicode(text: str) -> str:
    return unicodedata.normalize("NFKC", text)


def sanitize(context: str) -> str:
    text = _normalize_unicode(context)
    text = _remove_zero_width(text)
    text = _HIDDEN_STYLE_RE.sub("", text)
    text = _HTML_TAG_RE.sub("", text)
    text = _MD_IMAGE_RE.sub("", text)
    # keep link label text, drop URL
    text = _MD_LINK_RE.sub(r"\1", text)
    text = _SUSPICIOUS_RE.sub("[REDACTED]", text)
    return text
