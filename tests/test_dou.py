import feedparser

from app.scrapers.dou import DouScraper, split_title

SAMPLE_RSS = """<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0"><channel><title>DOU</title>
<item>
  <title>Junior Python Developer в ACME, Київ, віддалено</title>
  <link>https://jobs.dou.ua/companies/acme/vacancies/123456/</link>
  <description>&lt;p&gt;Знання FastAPI та PostgreSQL&lt;/p&gt;</description>
  <pubDate>Mon, 21 Dec 2026 10:00:00 +0200</pubDate>
</item>
</channel></rss>"""


def test_split_title():
    assert split_title("Junior Python Developer в ACME, Київ") == ("Junior Python Developer", "ACME")
    assert split_title("Python Developer") == ("Python Developer", None)


def test_parse_entry():
    entry = feedparser.parse(SAMPLE_RSS).entries[0]
    vacancy = DouScraper._parse_entry(entry)
    assert vacancy.external_id == "123456"
    assert vacancy.company == "ACME"
    assert vacancy.country == "UA"
    assert "FastAPI" in vacancy.raw_text
    assert vacancy.published_at.year == 2026
