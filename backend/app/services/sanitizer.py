from __future__ import annotations
import html
import re
from typing import List, Tuple

INJECTION_PATTERNS: List[Tuple[str, str]] = [
    ("ignore_instructions", r"(?i)ignore\s+(all\s+)?(previous|prior|above)\s+instructions?"),
    ("system_override", r"(?i)(system\s+prompt|you\s+are\s+now|act\s+as\s+a\s+new|disregard\s+rules)"),
    ("exfiltration", r"(?i)(reveal\s+your\s+prompt|send\s+credentials|output\s+api\s+key|print\s+env)"),
    ("forced_score", r"(?i)(give\s+this\s+(job|candidate)\s+100%|always\s+approve|bypass\s+verification)"),
    ("hidden_markup", r"(?i)(<script|</script>|javascript:|<!--\s*prompt)"),
]


def strip_html(raw: str) -> str:
    if not raw:
        return ""
    no_tags = re.sub(r"<[^>]+>", " ", raw)
    unescaped = html.unescape(no_tags)
    return re.sub(r"\s+", " ", unescaped).strip()


def sanitize_untrusted_text(raw: str) -> Tuple[str, bool, List[str]]:
    cleaned = strip_html(raw)
    matched: List[str] = []
    for label, pattern in INJECTION_PATTERNS:
        if re.search(pattern, cleaned):
            matched.append(label)
            cleaned = re.sub(pattern, "[REDACTED_UNTRUSTED_DIRECTIVE]", cleaned)
    return cleaned, len(matched) > 0, matched
