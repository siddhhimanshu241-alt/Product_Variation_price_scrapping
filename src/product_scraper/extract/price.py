"""Price text parsing (pure, testable)."""

from __future__ import annotations

import re

PRICE_PATTERNS = [
    r"\$?\s?(\d+(?:[.,]\d{1,2})?)",
    r"₹\s?(\d+(?:[.,]\d{1,2})?)",
]


def parse_price_text(text: str) -> float | None:
    cleaned = text.replace(",", "")
    for pat in PRICE_PATTERNS:
        match = re.search(pat, cleaned)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                continue
    return None
