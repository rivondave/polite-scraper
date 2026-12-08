# PoliteScraper

A small, **robots-aware** Python scraper for extracting structured information from a single, publicly accessible web page.

PoliteScraper checks `robots.txt` before requesting a page, identifies itself with a descriptive User-Agent, applies a configurable delay, retries selected transient failures, and stops on access-denied, rate-limit, or CAPTCHA responses.

> Educational software only. Scrape only pages you are authorized to access. Respect site terms, privacy requirements, copyright, and applicable law.

## Features

- Checks the origin's `robots.txt` before fetching a page.
- Uses a descriptive, configurable User-Agent.
- Enforces a delay between requests.
- Retries timeouts and selected 5xx responses with exponential backoff.
- Honors `Retry-After` on retryable server responses.
- Stops immediately on HTTP 401, 403, and 429.
- Detects common CAPTCHA/challenge markers and stops; it never attempts to solve them.
- Extracts page title and CSS-selected elements.
- Exports results to CSV or JSON.
- Does not crawl links, rotate proxies, spoof browser fingerprints, or evade bot protections.

## Requirements

Python 3.10 or newer.

## Install

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/polite-scraper.git
cd polite-scraper
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -e ".[dev]"
```

## Quick start

```bash
polite-scraper scrape "https://example.com/articles" --selector "article h2" --output headings.csv
```

JSON output:

```bash
polite-scraper scrape "https://example.com/articles" --selector "article h2" --format json --output headings.json
```

Set a longer delay and descriptive User-Agent:

```bash
polite-scraper scrape "https://example.com/articles" \\
  --selector "article h2" \\
  --delay 3 \\
  --user-agent "ResearchBot/1.0 (+https://your-site.example/contact)"
```

## CLI options

```text
polite-scraper scrape URL
  --selector CSS       CSS selector (default: h1)
  --output PATH        Output file (default: stdout)
  --format csv|json    Output format (default: csv)
  --delay SECONDS      Minimum delay between requests (default: 2)
  --timeout SECONDS    Request timeout (default: 15)
  --retries INTEGER    Retry attempts for transient failures (default: 2)
  --user-agent VALUE   Descriptive User-Agent string
```

## Python API

```python
from polite_scraper import PoliteScraper

with PoliteScraper(
    user_agent="ResearchBot/1.0 (+https://your-site.example/contact)",
    delay=2.0,
) as scraper:
    result = scraper.scrape("https://example.com", selector="h1")

print(result.title)
print(result.items)
```

## Safeguards and behavior

1. Fetches the origin's `robots.txt` before requesting the page.
2. Refuses paths disallowed for its User-Agent.
3. Fails closed if `robots.txt` cannot be checked due to a network/server failure.
4. Treats a missing `robots.txt` (HTTP 404) as no published robots rules.
5. Stops on HTTP 401, 403, or 429 without retrying.
6. Stops when common challenge markers are found. This heuristic is not a complete CAPTCHA detector.
7. Retries only transient network failures and selected 5xx responses.

Robots rules are a crawler coordination standard, not authorization. Website terms and access restrictions still apply.

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check .
```

## Limitations

- One page per invocation; no link crawling.
- No JavaScript rendering.
- No CAPTCHA solving or bypassing authentication, rate limits, paywalls, or anti-bot systems.
- CSS selectors depend on the page's HTML structure.
- Challenge detection is heuristic and may produce false positives or miss unfamiliar challenges.

## Contributing

Issues and pull requests are welcome. Include tests for bug fixes and new behavior. Preserve the conservative access behavior.

## License

MIT. See [LICENSE](LICENSE).
