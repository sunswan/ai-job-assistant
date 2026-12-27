import feedparser

from app.scrapers.djinni import DjinniScraper
from app.scrapers.justjoin import extract_offer_slugs, make_external_id, parse_offer_page
from app.scrapers.utils import find_job_posting

DJINNI_RSS = """<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0"><channel><title>Djinni</title>
<item>
  <title>Junior Python Developer</title>
  <link>https://djinni.co/jobs/863530-junior-python-developer/?utm_source=rss</link>
  <description>&lt;p&gt;Django, PostgreSQL&lt;/p&gt;</description>
  <pubDate>Tue, 22 Dec 2026 09:00:00 +0000</pubDate>
</item>
</channel></rss>"""

JOB_POSTING_HTML = """<html><head>
<script type="application/ld+json">{"@context": "https://schema.org", "@type": "BreadcrumbList"}</script>
<script type="application/ld+json">
{"@context": "https://schema.org", "@type": "JobPosting",
 "title": "Python Developer",
 "hiringOrganization": {"@type": "Organization", "name": "ACME Sp. z o.o."},
 "datePosted": "2026-12-20T10:00:00Z",
 "description": "<p>We need <b>FastAPI</b> and Docker.</p>"}
</script></head><body><h1>Python Developer</h1></body></html>"""

LIST_HTML = """
<a href="/job-offer/acme-python-developer-warszawa-python">1</a>
<a href="/job-offer/acme-python-developer-warszawa-python">duplicate</a>
<a href="/job-offer/beta-junior-python-krakow-python">2</a>
<a href="/job-offers/all-locations/python?page=2">next page</a>
"""


def test_djinni_parse_entry():
    entry = feedparser.parse(DJINNI_RSS).entries[0]
    vacancy = DjinniScraper._parse_entry(entry)
    assert vacancy.external_id == "863530"
    assert vacancy.url == "https://djinni.co/jobs/863530-junior-python-developer/"
    assert "Django" in vacancy.raw_text


def test_find_job_posting_skips_other_types():
    posting = find_job_posting(JOB_POSTING_HTML)
    assert posting["title"] == "Python Developer"


def test_justjoin_slugs_unique_and_only_offers():
    assert extract_offer_slugs(LIST_HTML) == [
        "acme-python-developer-warszawa-python",
        "beta-junior-python-krakow-python",
    ]


def test_justjoin_parse_offer_page():
    vacancy = parse_offer_page("acme-python", "https://justjoin.it/job-offer/acme-python", JOB_POSTING_HTML)
    assert vacancy.company == "ACME Sp. z o.o."
    assert vacancy.country == "PL"
    assert "FastAPI" in vacancy.raw_text
    assert vacancy.published_at.year == 2026


def test_justjoin_long_slug_fits_column():
    assert len(make_external_id("x" * 100)) <= 64
    assert make_external_id("short-slug") == "short-slug"
