from polite_scraper import PoliteScraper

URL = "https://example.com/"

with PoliteScraper(
    user_agent="ResearchBot/1.0 (+https://your-site.example/contact)",
    delay=2.0,
) as scraper:
    result = scraper.scrape(URL, selector="h1")

print(f"Page title: {result.title}")
for heading in result.items:
    print(f"- {heading}")
