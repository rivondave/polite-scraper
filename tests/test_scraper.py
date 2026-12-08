import httpx
import pytest

from polite_scraper import PoliteScraper
from polite_scraper.exceptions import (
    AccessRestrictedError, ChallengeDetectedError, InvalidURLError,
    RobotsDeniedError, RobotsUnavailableError,
)


def make_client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True)


def test_scrapes_selected_elements_after_robots_check():
    calls = []
    def handler(request):
        calls.append(request.url.path)
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(200, text="<html><title>Demo</title><h2>First</h2><h2>Second</h2></html>")
    client = make_client(handler)
    with PoliteScraper(client=client, delay=0, sleeper=lambda _: None) as scraper:
        result = scraper.scrape("https://example.test/news", "h2")
    client.close()
    assert calls == ["/robots.txt", "/news"]
    assert result.title == "Demo"
    assert result.items == ["First", "Second"]


def test_disallowed_path_is_not_requested():
    calls = []
    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(200, text="User-agent: *\nDisallow: /private\n")
    client = make_client(handler)
    with PoliteScraper(client=client, delay=0) as scraper:
        with pytest.raises(RobotsDeniedError):
            scraper.scrape("https://example.test/private")
    client.close()
    assert calls == ["/robots.txt"]


def test_robots_server_error_fails_closed():
    client = make_client(lambda request: httpx.Response(503))
    with PoliteScraper(client=client, delay=0) as scraper:
        with pytest.raises(RobotsUnavailableError):
            scraper.scrape("https://example.test/page")
    client.close()


@pytest.mark.parametrize("status", [401, 403, 429])
def test_access_restrictions_stop_immediately(status):
    def handler(request):
        return httpx.Response(404) if request.url.path == "/robots.txt" else httpx.Response(status)
    client = make_client(handler)
    with PoliteScraper(client=client, delay=0, retries=3) as scraper:
        with pytest.raises(AccessRestrictedError):
            scraper.scrape("https://example.test/page")
    client.close()


def test_detects_challenge_page():
    def handler(request):
        return httpx.Response(404) if request.url.path == "/robots.txt" else httpx.Response(200, text="Checking your browser CAPTCHA")
    client = make_client(handler)
    with PoliteScraper(client=client, delay=0) as scraper:
        with pytest.raises(ChallengeDetectedError):
            scraper.scrape("https://example.test/page")
    client.close()


def test_rejects_non_http_url():
    client = make_client(lambda request: httpx.Response(404))
    with PoliteScraper(client=client, delay=0) as scraper:
        with pytest.raises(InvalidURLError):
            scraper.scrape("file:///etc/passwd")
    client.close()


def test_missing_robots_file_is_allowed():
    def handler(request):
        return httpx.Response(404) if request.url.path == "/robots.txt" else httpx.Response(200, text="<h1>Welcome</h1>")
    client = make_client(handler)
    with PoliteScraper(client=client, delay=0) as scraper:
        result = scraper.scrape("https://example.test/")
    client.close()
    assert result.items == ["Welcome"]
