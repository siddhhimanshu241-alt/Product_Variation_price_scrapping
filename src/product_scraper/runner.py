"""Orchestrates browser lifecycle and maps raw scrape to validated models."""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

from product_scraper.browser import launch_browser, new_context
from product_scraper.config import Settings
from product_scraper.models import ScrapeMeta, ScrapeResult, VariationRow
from product_scraper.scrapers.amazon import AmazonProductScraper
from product_scraper.url_tools import normalize_amazon_product_url

log = logging.getLogger("product_scraper.runner")


def run_scrape(
    url: str,
    settings: Settings,
    *,
    headed: bool = False,
    debug_dir: str | None = None,
) -> ScrapeResult:
    normalized = normalize_amazon_product_url(url)
    debug_path = Path(debug_dir) if debug_dir else None
    if debug_path:
        debug_path.mkdir(parents=True, exist_ok=True)

    started = time.perf_counter()
    with sync_playwright() as p:
        browser = launch_browser(p, settings, headed=headed)
        try:
            context = new_context(browser, settings)
            page = context.new_page()
            scraper = AmazonProductScraper(page, settings)
            raw = scraper.scrape(normalized)
            if debug_path:
                shot = debug_path / "screenshot.png"
                try:
                    page.screenshot(path=str(shot), full_page=True)
                    log.info("wrote debug screenshot", extra={"path": str(shot)})
                except Exception as exc:
                    log.warning("screenshot failed", extra={"error": str(exc)})
            context.close()
        finally:
            browser.close()

    elapsed = round(time.perf_counter() - started, 2)
    internal = raw.pop("_internal", {}) or {}
    variations_raw: list[dict[str, Any]] = raw["variations"]

    meta = ScrapeMeta(
        source_url=normalized,
        execution_seconds=elapsed,
        combination_count=internal.get("combination_count", len(variations_raw)),
        capped=bool(internal.get("capped", False)),
        blocked_hint=internal.get("blocked_hint"),
    )
    rows = [VariationRow.model_validate(v) for v in variations_raw]
    return ScrapeResult(
        product_name=raw["product_name"],
        variations=rows,
        meta=meta,
    )
