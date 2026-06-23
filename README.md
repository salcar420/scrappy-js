# scrappy-js — Playwright Scraper for JavaScript-Rendered Sites

A production-grade web scraper that handles **JavaScript-rendered content** using Microsoft Playwright + headless Chromium. Built as a portfolio piece to demonstrate the full stack of modern web scraping.

---

## Why Playwright? (The Client-Facing Pitch)

Many modern sites — e-commerce catalogs, job boards, dashboards, review platforms — deliver their content via JavaScript after the initial HTML loads. A simple `requests` + `BeautifulSoup` call grabs the empty HTML shell and returns nothing.

| Tool | Renders JS | Handles pagination | Handles SPAs | Speed |
|------|-----------|-------------------|--------------|-------|
| `requests` + BS4 | ✗ | manual | ✗ | Fast |
| Selenium | ✓ | manual | ✓ | Slow |
| **Playwright** | ✓ | ✓ | ✓ | Fast |

This project targets [`quotes.toscrape.com/js/`](https://quotes.toscrape.com/js/) — an official scraping sandbox where quotes are injected by JavaScript. `requests` returns 0 quotes; Playwright returns all 100.

**Bottom line:** if a site's data doesn't appear in `curl`, your client needs Playwright.

---

## Features

- Headless Chromium via Playwright async API
- Waits for JS selector before extracting (no race conditions)
- Automatic pagination until "Next" button disappears
- Retry logic with exponential back-off on timeouts
- Exports clean **CSV** and **JSON** to `./output/`
- `--headful` flag for visual debugging
- `--max-pages N` to limit depth
- Structured logging per page with running totals
- Type hints + `dataclass` model throughout

---

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Install Chromium browser (one-time, ~150 MB)
python -m playwright install chromium
```

---

## Usage

```bash
# Scrape all pages (default)
python scraper.py

# Limit to first 3 pages
python scraper.py --max-pages 3

# Run with visible browser window (great for demos to clients)
python scraper.py --headful

# Custom output directory
python scraper.py --output-dir /path/to/data
```

---

## Output Example

**`output/quotes.json`** (excerpt):
```json
[
  {
    "text": "The world as we have created it is a process of our thinking.",
    "author": "Albert Einstein",
    "tags": ["change", "deep-thoughts", "thinking", "world"]
  },
  {
    "text": "It is our choices, Harry, that show what we truly are.",
    "author": "J.K. Rowling",
    "tags": ["choices"]
  }
]
```

**`output/quotes.csv`** — same data, tags joined with `|`, ready for Excel/pandas.

---

## What This Demonstrates (For Clients)

1. **JS rendering** — extracts data that `requests` simply cannot see.
2. **Robustness** — retry + back-off handles flaky connections; explicit selector waits prevent empty extractions.
3. **Pagination** — follows multi-page sites automatically without hardcoded page counts.
4. **Clean data pipeline** — structured dataclass model, dual export formats (CSV + JSON), ready for downstream analysis or database ingestion.
5. **Developer ergonomics** — `--headful` lets non-technical clients watch the scraper work in real time, which builds trust.

---

## Stack

- Python 3.10+
- [Playwright for Python](https://playwright.dev/python/) 1.40+
- Chromium (headless, bundled by Playwright)

---

*Portfolio piece by salcar420 — available for freelance web scraping and data extraction projects.*
