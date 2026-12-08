class PoliteScraperError(Exception):
    """Base exception for expected scraper failures."""


class InvalidURLError(PoliteScraperError):
    """Raised when a URL is not a valid HTTP(S) URL."""


class RobotsDeniedError(PoliteScraperError):
    """Raised when robots.txt disallows the requested path."""


class RobotsUnavailableError(PoliteScraperError):
    """Raised when robots.txt cannot safely be checked."""


class AccessRestrictedError(PoliteScraperError):
    """Raised when a server denies access or applies a rate limit."""


class ChallengeDetectedError(PoliteScraperError):
    """Raised when a likely CAPTCHA or anti-bot challenge is detected."""


class ScrapeRequestError(PoliteScraperError):
    """Raised when a page cannot be fetched after permitted retries."""
