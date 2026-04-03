"""Centralized settings from environment (12-factor style)."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env_int(key: str, default: int) -> int:
    raw = os.environ.get(key)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


def _env_bool(key: str, default: bool) -> bool:
    raw = os.environ.get(key)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    headless: bool
    navigation_timeout_ms: int
    post_load_wait_ms: int
    after_click_ms: int
    max_variation_combinations: int
    max_variation_groups: int
    max_options_per_group: int
    log_level: str
    debug_dir: str | None

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            headless=_env_bool("PRODUCT_SCRAPER_HEADLESS", True),
            navigation_timeout_ms=_env_int("PRODUCT_SCRAPER_NAVIGATION_TIMEOUT_MS", 60_000),
            post_load_wait_ms=_env_int("PRODUCT_SCRAPER_POST_LOAD_WAIT_MS", 1_000),
            after_click_ms=_env_int("PRODUCT_SCRAPER_AFTER_CLICK_MS", 450),
            max_variation_combinations=_env_int(
                "PRODUCT_SCRAPER_MAX_VARIATION_COMBINATIONS", 200
            ),
            max_variation_groups=_env_int("PRODUCT_SCRAPER_MAX_VARIATION_GROUPS", 12),
            max_options_per_group=_env_int("PRODUCT_SCRAPER_MAX_OPTIONS_PER_GROUP", 30),
            log_level=os.environ.get("PRODUCT_SCRAPER_LOG_LEVEL", "INFO").upper(),
            debug_dir=os.environ.get("PRODUCT_SCRAPER_DEBUG_DIR") or None,
        )
