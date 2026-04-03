"""URL validation and normalization."""

from __future__ import annotations

import re
from urllib.parse import urlparse


def is_valid_http_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def normalize_amazon_product_url(url: str) -> str:
    """Strip tracking query strings; keep canonical /dp/ASIN when present."""
    parsed = urlparse(url)
    match = re.search(r"/dp/([A-Z0-9]{10})", parsed.path, flags=re.IGNORECASE)
    if not match:
        return url
    asin = match.group(1).upper()
    return f"{parsed.scheme}://{parsed.netloc}/dp/{asin}"
