"""Playwright browser context factory (anti-flake, consistent fingerprint)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.sync_api import Browser, BrowserContext, Playwright

from product_scraper.config import Settings


def launch_browser(playwright: Playwright, settings: Settings, headed: bool) -> Browser:
    headless = False if headed else settings.headless
    return playwright.chromium.launch(
        headless=headless,
        args=[
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
        ],
    )


def new_context(browser: Browser, settings: Settings) -> BrowserContext:
    return browser.new_context(
        viewport={"width": 1366, "height": 768},
        user_agent=(
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        locale="en-IN",
        extra_http_headers={
            "Accept-Language": "en-IN,en;q=0.9",
            "Upgrade-Insecure-Requests": "1",
        },
    )
