import argparse
import sys
from pathlib import Path

from .exceptions import PoliteScraperError
from .scraper import DEFAULT_USER_AGENT, PoliteScraper, results_to_csv, results_to_json


def build_parser():
    parser = argparse.ArgumentParser(
        prog="polite-scraper", description="Extract data from one publicly accessible page, respectfully."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    scrape = sub.add_parser("scrape", help="Scrape one page")
    scrape.add_argument("url", help="Absolute HTTP(S) URL")
    scrape.add_argument("--selector", default="h1", help="CSS selector (default: h1)")
    scrape.add_argument("--output", help="Output path (default: stdout)")
    scrape.add_argument("--format", choices=("csv", "json"), default="csv")
    scrape.add_argument("--delay", type=float, default=2.0)
    scrape.add_argument("--timeout", type=float, default=15.0)
    scrape.add_argument("--retries", type=int, default=2)
    scrape.add_argument("--user-agent", default=DEFAULT_USER_AGENT)
    return parser


def main():
    args = build_parser().parse_args()
    try:
        with PoliteScraper(
            user_agent=args.user_agent, delay=args.delay,
            timeout=args.timeout, retries=args.retries,
        ) as scraper:
            result = scraper.scrape(args.url, selector=args.selector)
        output = results_to_json([result]) if args.format == "json" else results_to_csv([result])
        if args.output:
            Path(args.output).write_text(output, encoding="utf-8", newline="")
            print(f"Saved {len(result.items)} extracted item(s) to {args.output}")
        else:
            sys.stdout.write(output)
    except (PoliteScraperError, ValueError) as exc:
        print(f"polite-scraper: error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
