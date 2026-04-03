# Product Variation Price Scraper (Python + Playwright)

This project solves the assignment by scraping a product URL, iterating product variation combinations (for example color/size), and returning structured JSON with price and stock status per combination.

## What I did first

1. Parsed the assignment requirements from the PDF.
2. Designed a single-page Playwright flow (avoid page reloads where possible).
3. Implemented variation discovery + combination generation.
4. Implemented capture logic for:
   - Product name
   - Price per variation selection
   - Availability (In Stock / Out of Stock)
5. Added CLI and JSON output.

## Files

- `scraper.py`: Main implementation and CLI.
- `requirements.txt`: Dependencies.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
```

## Usage

```bash
python scraper.py "https://www.amazon.in/dp/EXAMPLE" --out output.json
```

Optional headed mode for debugging:

```bash
python scraper.py "https://www.amazon.in/dp/EXAMPLE" --headed
```

## Output Format

```json
{
  "product_name": "Sample Product",
  "variations": [
    {
      "combination": {
        "color": "Red",
        "size": "M"
      },
      "price": 499.0,
      "availability": "In Stock"
    }
  ],
  "meta": {
    "source_url": "https://www.amazon.in/dp/EXAMPLE",
    "execution_seconds": 2.54
  }
}
```

## Approach Explanation (Key Question)

- **How it works**
  - Opens product page using Playwright.
  - Detects variation containers and options from common e-commerce selectors.
  - Generates all variation combinations using Cartesian product.
  - Clicks each combination in sequence and reads updated price and stock.
  - Produces clean JSON response.

- **Why this is efficient**
  - Reuses the same browser page/session for all combinations.
  - Uses short waits after interactions instead of hard page reload loops.
  - Uses fallback selectors for robust extraction with fewer retries.
  - Limits excessive DOM scans (bounded locator iteration).

- **Trade-offs / assumptions**
  - Product pages differ by website and region, so selectors are heuristic-based.
  - Some sites block bots or require login/captcha.
  - If variation widgets are highly custom, additional site-specific selectors may be needed.
  - Price parsing currently focuses on common numeric formats and currency symbols.

## Notes

- If no variation groups are found, the scraper still returns one snapshot with product-level price/availability.
- For stricter production reliability, website-specific selector modules should be added.
