"""CLI entrypoint."""

from __future__ import annotations

import argparse
import json
import logging
import sys

from product_scraper import __version__
from product_scraper.config import Settings
from product_scraper.logging_config import configure_logging
from product_scraper.runner import run_scrape
from product_scraper.url_tools import is_valid_http_url

log = logging.getLogger("product_scraper.cli")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Product variation price scraper (Playwright)",
    )
    parser.add_argument("url", help="Product URL (http/https)")
    parser.add_argument(
        "--headed",
        action="store_true",
        help="Show browser window (overrides PRODUCT_SCRAPER_HEADLESS)",
    )
    parser.add_argument(
        "--out",
        default="output.json",
        help="Output JSON path (default: output.json)",
    )
    parser.add_argument(
        "--debug-dir",
        default=None,
        help="If set, write screenshot after scrape to this directory",
    )
    parser.add_argument(
        "--json-logs",
        action="store_true",
        help="Emit logs as JSON lines on stderr",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    args = parser.parse_args(argv)

    settings = Settings.from_env()
    configure_logging(settings.log_level, json_logs=args.json_logs)

    if not is_valid_http_url(args.url):
        log.error("invalid url")
        sys.stderr.write(
            "Invalid URL. Example: https://www.amazon.in/dp/B0XXXXXXXX\n"
        )
        raise SystemExit(2)

    headed = args.headed
    debug_dir = args.debug_dir or settings.debug_dir

    log.info("scrape start", extra={"url": args.url})
    result = run_scrape(args.url, settings, headed=headed, debug_dir=debug_dir)
    payload = result.model_dump(mode="json")

    out_path = args.out
    with open(out_path, "w", encoding="utf-8") as fp:
        json.dump(payload, fp, indent=2, ensure_ascii=False)
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    log.info(
        "scrape done",
        extra={
            "duration_s": result.meta.execution_seconds,
            "combinations": len(result.variations),
        },
    )


if __name__ == "__main__":
    main()
