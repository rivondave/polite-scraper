from __future__ import annotations

import csv
import io
import json
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup

from .exceptions import (
    AccessRestrictedError,
    ChallengeDetectedError,
    InvalidURLError,
    RobotsDeniedError,
    RobotsUnavailableError,
    ScrapeRequestError,
)

DEFAULT_USER_AGENT = "PoliteScraper/1.0 (+https://github.com/YOUR_GITHUB_USERNAME/polite-scraper)"
CHALLENGE_MARKERS = (
    "captcha", "verify you are human", "checking your browser",
    "unusual traffic", "attention required", "cf-chl-", "challenge-platform",
)


@dataclass
class ScrapeResult:
    url: str
    fetched_at: str
    status_code: int
    title: str
    selector: str
    items: list[str]


class PoliteScraper:
    """A conservative, single-page scraper that checks robots.txt first."""

    def __init__(self, user_agent=DEFAULT_USER_AGENT, delay=2.0, timeout=15.0,
                 retries=2, client=None, sleeper=time.sleep):
        if delay < 0 or timeout <= 0 or retries < 0:
            raise ValueError("delay/retries must be non-negative and timeout must be positive")
        if not user_agent.strip():
            raise ValueError("user_agent must not be empty")
        self.user_agent = user_agent
        self.delay = delay
        self.timeout = timeout
        self.retries = retries
        self._sleeper = sleeper
        self._last_request_at = None
        self._owns_client = client is None
        self.client = client or httpx.Client(
            timeout=timeout,
            headers={"User-Agent": user_agent, "Accept": "text/html,application/xhtml+xml"},
            follow_redirects=True,
        )

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def close(self):
        if self._owns_client:
            self.client.close()

    @staticmethod
    def _validate_url(url):
        parts = urlsplit(url)
        if parts.scheme not in {"http", "https"} or not parts.netloc or not parts.hostname:
            raise InvalidURLError("URL must be an absolute http:// or https:// URL")
        return url

    def _wait_for_delay(self):
        if self._last_request_at is not None:
            remaining = self.delay - (time.monotonic() - self._last_request_at)
            if remaining > 0:
                self._sleeper(remaining)

    def _get(self, url):
        self._wait_for_delay()
        self._last_request_at = time.monotonic()
        try:
            return self.client.get(url, timeout=self.timeout)
        except httpx.TimeoutException as exc:
            raise ScrapeRequestError(f"Request timed out: {url}") from exc
        except httpx.RequestError as exc:
            raise ScrapeRequestError(f"Network request failed: {exc}") from exc

    def _robots_allowed(self, url):
        parts = urlsplit(url)
        robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
        try:
            response = self._get(robots_url)
        except ScrapeRequestError as exc:
            raise RobotsUnavailableError("Could not check robots.txt; refusing to fetch the page.") from exc
        if response.status_code == 404:
            return True
        if response.status_code in {401, 403}:
            raise RobotsDeniedError(f"robots.txt returned HTTP {response.status_code}; refusing to scrape.")
        if response.status_code >= 500:
            raise RobotsUnavailableError(f"robots.txt returned HTTP {response.status_code}; refusing to scrape.")
        if response.status_code >= 400:
            return True
        parser = RobotFileParser()
        parser.set_url(robots_url)
        parser.parse(response.text.splitlines())
        return parser.can_fetch(self.user_agent, url)

    @staticmethod
    def _retry_after_seconds(value):
        if not value:
            return None
        try:
            return max(0.0, float(value))
        except ValueError:
            try:
                retry_at = parsedate_to_datetime(value)
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=timezone.utc)
                return max(0.0, (retry_at - datetime.now(timezone.utc)).total_seconds())
            except (TypeError, ValueError, OverflowError):
                return None

    @staticmethod
    def _check_response(response, url):
        if response.status_code in {401, 403, 429}:
            raise AccessRestrictedError(
                f"Server returned HTTP {response.status_code} for {url}; stopping without retry."
            )
        if response.status_code >= 400:
            raise ScrapeRequestError(f"Server returned HTTP {response.status_code} for {url}")
        sample = response.text[:200_000].lower()
        if any(marker in sample for marker in CHALLENGE_MARKERS):
            raise ChallengeDetectedError(
                "A likely CAPTCHA or browser challenge was detected; stopping without bypassing it."
            )

    def scrape(self, url, selector="h1"):
        url = self._validate_url(url)
        if not selector.strip():
            raise ValueError("selector must not be empty")
        if not self._robots_allowed(url):
            raise RobotsDeniedError(f"robots.txt disallows this URL: {url}")

        response = None
        for attempt in range(self.retries + 1):
            try:
                response = self._get(url)
            except ScrapeRequestError:
                if attempt >= self.retries:
                    raise
                self._sleeper(min(2 ** attempt, 8))
                continue

            if response.status_code in {401, 403, 429}:
                self._check_response(response, url)
            if response.status_code >= 500 and attempt < self.retries:
                wait = self._retry_after_seconds(response.headers.get("Retry-After"))
                self._sleeper(wait if wait is not None else min(2 ** attempt, 8))
                continue
            self._check_response(response, url)
            break

        if response is None:
            raise ScrapeRequestError(f"Could not fetch {url}")
        soup = BeautifulSoup(response.text, "html.parser")
        title = soup.title.get_text(" ", strip=True) if soup.title else ""
        items = [node.get_text(" ", strip=True) for node in soup.select(selector)]
        return ScrapeResult(
            url=str(response.url), fetched_at=datetime.now(timezone.utc).isoformat(),
            status_code=response.status_code, title=title, selector=selector, items=items,
        )


def results_to_json(results):
    return json.dumps([asdict(result) for result in results], indent=2, ensure_ascii=False)


def results_to_csv(results):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=[
        "url", "fetched_at", "status_code", "title", "selector", "item"
    ])
    writer.writeheader()
    for result in results:
        for item in result.items:
            writer.writerow({
                "url": result.url, "fetched_at": result.fetched_at,
                "status_code": result.status_code, "title": result.title,
                "selector": result.selector, "item": item,
            })
    return buffer.getvalue()
