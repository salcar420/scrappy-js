"""
Playwright JS scraper for quotes.toscrape.com/js/
Demonstrates: headless Chromium, JS rendering, pagination, retry logic.
"""

import argparse
import asyncio
import csv
import json
import logging
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional

from playwright.async_api import async_playwright, Page, TimeoutError as PWTimeout

# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class Quote:
    text: str
    author: str
    tags: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Core scraper
# ---------------------------------------------------------------------------

BASE_URL = "https://quotes.toscrape.com/js/"
QUOTE_SELECTOR = "div.quote"
NEXT_SELECTOR = "li.next a"
DEFAULT_TIMEOUT_MS = 15_000
MAX_RETRIES = 3


async def scrape_page(page: Page, url: str) -> list[Quote]:
    """Load *url* and return all Quote objects found on it."""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=DEFAULT_TIMEOUT_MS)
            # Wait for JS to render at least one quote before extracting
            await page.wait_for_selector(QUOTE_SELECTOR, timeout=DEFAULT_TIMEOUT_MS)
            break
        except PWTimeout:
            logging.warning("Timeout on %s (attempt %d/%d)", url, attempt, MAX_RETRIES)
            if attempt == MAX_RETRIES:
                raise
            await asyncio.sleep(2 ** attempt)   # exponential back-off

    quote_elements = await page.query_selector_all(QUOTE_SELECTOR)
    quotes: list[Quote] = []

    for el in quote_elements:
        text_el = await el.query_selector("span.text")
        author_el = await el.query_selector("small.author")
        tag_els = await el.query_selector_all("a.tag")

        text = (await text_el.inner_text()).strip('""“” ') if text_el else ""
        author = (await author_el.inner_text()).strip() if author_el else ""
        tags = [await t.inner_text() for t in tag_els]

        quotes.append(Quote(text=text, author=author, tags=tags))

    return quotes


async def next_page_url(page: Page) -> Optional[str]:
    """Return the absolute URL of the next page, or None if there is no next button."""
    next_el = await page.query_selector(NEXT_SELECTOR)
    if next_el is None:
        return None
    href = await next_el.get_attribute("href")
    return f"https://quotes.toscrape.com{href}" if href else None


async def run(max_pages: Optional[int], headful: bool) -> list[Quote]:
    all_quotes: list[Quote] = []
    url: Optional[str] = BASE_URL
    page_num = 0

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=not headful)
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        )
        page = await context.new_page()

        while url:
            page_num += 1
            if max_pages and page_num > max_pages:
                logging.info("Reached --max-pages limit (%d).", max_pages)
                break

            logging.info("Scraping page %d: %s", page_num, url)
            quotes = await scrape_page(page, url)
            all_quotes.extend(quotes)
            logging.info("  -> %d quotes found (running total: %d)", len(quotes), len(all_quotes))

            url = await next_page_url(page)

        await browser.close()

    return all_quotes


# ---------------------------------------------------------------------------
# Export helpers
# ---------------------------------------------------------------------------

OUTPUT_DIR = Path(__file__).parent / "output"


def export_csv(quotes: list[Quote], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["text", "author", "tags"])
        writer.writeheader()
        for q in quotes:
            writer.writerow({"text": q.text, "author": q.author, "tags": "|".join(q.tags)})
    logging.info("CSV saved: %s", path)


def export_json(quotes: list[Quote], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump([asdict(q) for q in quotes], f, ensure_ascii=False, indent=2)
    logging.info("JSON saved: %s", path)


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scrape quotes.toscrape.com/js/ using Playwright (handles JS rendering)."
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=None,
        metavar="N",
        help="Stop after N pages (default: all pages).",
    )
    parser.add_argument(
        "--headful",
        action="store_true",
        help="Run browser in visible mode (useful for debugging).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=OUTPUT_DIR,
        help="Directory for CSV/JSON output (default: ./output).",
    )
    return parser.parse_args()


async def main() -> None:
    args = parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )

    logging.info("Starting Playwright scraper — target: %s", BASE_URL)
    quotes = await run(max_pages=args.max_pages, headful=args.headful)

    if not quotes:
        logging.warning("No quotes extracted. Check the selectors or network connectivity.")
        sys.exit(1)

    output_dir: Path = args.output_dir
    export_csv(quotes, output_dir / "quotes.csv")
    export_json(quotes, output_dir / "quotes.json")

    print(f"\nDone. Total quotes scraped: {len(quotes)}")
    print(f"Output: {output_dir.resolve()}")


if __name__ == "__main__":
    asyncio.run(main())
