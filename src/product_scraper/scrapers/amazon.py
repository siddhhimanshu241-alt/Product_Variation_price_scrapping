"""Amazon product page: variations, price, availability."""

from __future__ import annotations

import itertools
import logging
import re
import time
from typing import TYPE_CHECKING, Any, Iterator, NamedTuple

from product_scraper.config import Settings
from product_scraper.extract.price import parse_price_text

if TYPE_CHECKING:
    from playwright.sync_api import Page

log = logging.getLogger("product_scraper.amazon")


class VariationOption(NamedTuple):
    group: str
    label: str
    container_id: str


class AmazonProductScraper:
    """Single-page flow: no full reloads between variation clicks."""

    def __init__(self, page: Page, settings: Settings) -> None:
        self.page = page
        self.settings = settings

    def scrape(self, url: str) -> dict[str, Any]:
        self.page.set_default_navigation_timeout(self.settings.navigation_timeout_ms)
        self.page.goto(url, wait_until="domcontentloaded")
        self.page.wait_for_timeout(self.settings.post_load_wait_ms)
        self._dismiss_popups()

        blocked = self._detect_soft_block()
        product_name = self._extract_product_name()
        variation_groups = self._extract_variation_groups()
        selected_snapshot = self._extract_selected_variations()
        if not selected_snapshot:
            selected_snapshot = self._infer_selected_from_title(product_name)

        base_meta: dict[str, Any] = {
            "blocked_hint": blocked,
        }

        if not variation_groups:
            return {
                "product_name": product_name,
                "variations": [
                    {
                        "combination": selected_snapshot,
                        "price": self._extract_price(),
                        "availability": self._extract_availability(),
                    }
                ],
                "_internal": base_meta,
            }

        combinations = list(self._build_combinations(variation_groups))
        capped = False
        max_n = self.settings.max_variation_combinations
        if len(combinations) > max_n:
            combinations = combinations[:max_n]
            capped = True
            log.warning(
                "variation combinations capped",
                extra={"combinations": len(combinations), "max": max_n},
            )

        results: list[dict[str, Any]] = []
        t0 = time.perf_counter()
        for idx, combo in enumerate(combinations):
            selected = self._apply_combination(combo)
            results.append(
                {
                    "combination": selected,
                    "price": self._extract_price(),
                    "availability": self._extract_availability(),
                }
            )
            if idx and idx % 25 == 0:
                log.debug("progress", extra={"idx": idx, "elapsed_s": time.perf_counter() - t0})

        base_meta["capped"] = capped
        base_meta["combination_count"] = len(combinations)
        return {
            "product_name": product_name,
            "variations": results,
            "_internal": base_meta,
        }

    def _detect_soft_block(self) -> str | None:
        body = (self.page.locator("body").inner_text() or "").lower()
        if "continue shopping" in body and self.page.locator("#productTitle").count() == 0:
            return "interstitial_or_bot_check"
        if self.page.locator("#captchacharacters").count() > 0:
            return "captcha"
        return None

    def _dismiss_popups(self) -> None:
        dismiss_selectors = [
            "#a-popover-1 .a-button-close",
            "button[aria-label='Close']",
            "input[data-action-type='DISMISS']",
            ".a-modal-scroller .a-button-close",
            "#attach-close_sideSheet-link",
            "#prime-interstitial-nothanks-button",
        ]
        for sel in dismiss_selectors:
            try:
                loc = self.page.locator(sel).first
                if loc.count() > 0 and loc.is_visible():
                    loc.click(timeout=1_500)
                    self.page.wait_for_timeout(250)
            except Exception:
                continue

    def _extract_product_name(self) -> str:
        selectors = [
            "#productTitle",
            "h1[data-automation-id='product-title']",
            "h1",
            "[itemprop='name']",
        ]
        for sel in selectors:
            loc = self.page.locator(sel).first
            if loc.count() > 0:
                text = (loc.inner_text() or "").strip()
                if text:
                    return text
        return "Unknown Product"

    def _extract_variation_groups(self) -> dict[str, list[VariationOption]]:
        groups: dict[str, list[VariationOption]] = {}
        containers = self.page.locator(
            "[id^='variation_'], [id*='variation_'][id$='_name']"
        )
        count = min(containers.count(), self.settings.max_variation_groups)
        for idx in range(count):
            container = containers.nth(idx)
            cid = container.get_attribute("id") or ""
            group_name = self._variation_group_name(container, idx)
            options = self._variation_options(container, group_name, cid)
            if len(options) > 1:
                groups[group_name] = options
        return groups

    def _variation_group_name(self, container, idx: int) -> str:
        container_id = container.get_attribute("id")
        if container_id and "variation_" in container_id:
            name = (
                container_id.replace("variation_", "")
                .replace("_name", "")
                .strip("_")
            )
            if name:
                return name
        possible = [
            container.locator("label").first,
            container.locator(".a-form-label").first,
            container.locator("legend").first,
            container.locator("h4").first,
        ]
        for loc in possible:
            if loc.count() > 0:
                text = (loc.inner_text() or "").strip().rstrip(":")
                if text and len(text) <= 30:
                    return text.lower().replace(" ", "_")
        return f"variation_{idx+1}"

    def _variation_options(
        self, container, group_name: str, container_id: str
    ) -> list[VariationOption]:
        options: list[VariationOption] = []
        option_selectors = [
            "li:not(.swatchUnavailable):not(.disabled):not(.a-disabled)",
            "button:not([disabled])",
            "[role='radio']",
            "option",
        ]
        seen: set[str] = set()
        blocked_labels = {"video", "videos", "image", "images", "5+"}
        cid = container_id or f"variation_{group_name}_name"

        for sel in option_selectors:
            loc = container.locator(sel)
            for i in range(min(loc.count(), self.settings.max_options_per_group)):
                option_loc = loc.nth(i)
                if not option_loc.is_visible():
                    continue
                label = self._option_label(option_loc)
                key = label.lower().strip()
                if (
                    not label
                    or key in seen
                    or key in blocked_labels
                    or re.fullmatch(r"\d+\+", key) is not None
                ):
                    continue
                seen.add(key)
                options.append(
                    VariationOption(
                        group=group_name, label=label, container_id=cid
                    )
                )
            if options:
                break
        return options

    def _option_label(self, locator) -> str:
        for attr in ("aria-label", "title", "value"):
            v = locator.get_attribute(attr)
            if v and v.strip():
                return v.strip()
        txt = (locator.inner_text() or "").strip()
        if txt:
            return " ".join(txt.split())
        return ""

    def _build_combinations(
        self, groups: dict[str, list[VariationOption]]
    ) -> Iterator[tuple[VariationOption, ...]]:
        ordered_keys = sorted(groups.keys())
        option_lists = [groups[k] for k in ordered_keys]
        return itertools.product(*option_lists)

    def _apply_combination(self, combo: tuple[VariationOption, ...]) -> dict[str, str]:
        selected: dict[str, str] = {}
        for option in combo:
            self._click_variation_option(option.container_id, option.label)
            self.page.wait_for_timeout(self.settings.after_click_ms)
            selected[option.group] = option.label
        return selected

    def _click_variation_option(self, container_id: str, label: str) -> None:
        """Re-query DOM each time to avoid stale ElementHandle after repaint."""
        root = self.page.locator(f"#{container_id}")
        if root.count() == 0:
            log.warning("variation container missing", extra={"container_id": container_id})
            return

        lis = root.locator("li")
        n = min(lis.count(), self.settings.max_options_per_group)
        for i in range(n):
            li = lis.nth(i)
            if not li.is_visible():
                continue
            title = (li.get_attribute("title") or "").strip()
            inner = (li.inner_text() or "").strip()
            inner_norm = " ".join(inner.split())
            if title == label or inner_norm == label:
                li.click(timeout=3_000)
                return

        buttons = root.locator("button")
        n = min(buttons.count(), self.settings.max_options_per_group)
        for i in range(n):
            btn = buttons.nth(i)
            if not btn.is_visible():
                continue
            if self._option_label(btn) == label:
                btn.click(timeout=3_000)
                return

        # Fallback: scan aria-label matches (avoids quoting bugs in selectors).
        try:
            nodes = self.page.locator("[aria-label]")
            for i in range(min(nodes.count(), 40)):
                node = nodes.nth(i)
                if (node.get_attribute("aria-label") or "").strip() == label:
                    node.click(timeout=2_000)
                    return
        except Exception:
            pass
        log.warning(
            "failed to click variation",
            extra={"label": label, "container_id": container_id},
        )

    def _extract_selected_variations(self) -> dict[str, str]:
        selected: dict[str, str] = {}
        containers = self.page.locator("[id^='variation_'][id$='_name']")
        for idx in range(min(containers.count(), self.settings.max_variation_groups)):
            container = containers.nth(idx)
            group_name = self._variation_group_name(container, idx)
            value_locators = [
                container.locator(".selection").first,
                container.locator(".a-dropdown-prompt").first,
                container.locator("span").nth(1),
            ]
            for loc in value_locators:
                if loc.count() == 0:
                    continue
                value = (loc.inner_text() or "").strip()
                if value and value.lower() not in {"select", "choose"}:
                    selected[group_name] = value
                    break
        return selected

    def _infer_selected_from_title(self, title: str) -> dict[str, str]:
        match = re.search(r"\(([^()]{2,40})\)\s*$", title)
        if match:
            return {"selected_variant": match.group(1).strip()}
        return {}

    def _extract_price(self) -> float | None:
        selectors = [
            "#corePriceDisplay_desktop_feature_div span.a-offscreen",
            ".a-price .a-offscreen",
            "[data-testid='price']",
            "[itemprop='price']",
            "#priceblock_ourprice",
            "#priceblock_dealprice",
            "#price_inside_buybox",
        ]
        for sel in selectors:
            loc = self.page.locator(sel).first
            if loc.count() == 0:
                continue
            text = (loc.inner_text() or "").strip()
            parsed = parse_price_text(text)
            if parsed is not None:
                return parsed
        return None

    def _extract_availability(self) -> str:
        selectors = [
            "#availability span",
            "[data-testid='availability']",
            ".stock",
            ".availability",
        ]
        for sel in selectors:
            loc = self.page.locator(sel).first
            if loc.count() == 0:
                continue
            text = (loc.inner_text() or "").strip().lower()
            if not text:
                continue
            if "out of stock" in text or "unavailable" in text:
                return "Out of Stock"
            if "in stock" in text or "available" in text:
                return "In Stock"
            return text.title()
        return "Unknown"
