import hashlib
import re
import time

import httpx
from bs4 import BeautifulSoup

from app.config import settings
from app.scrapers.base import BaseScraper, RawVacancy
from app.scrapers.utils import (
    find_job_posting,
    html_to_text,
    make_client,
    parse_iso_date,
    posting_company,
)

BASE_URL = "https://justjoin.it"
OFFER_LINK = re.compile(r"/job-offer/([a-z0-9-]+)")


class JustJoinScraper(BaseScraper):
    """Збирає вакансії з justjoin.it (Польща).

    1. Зі сторінки категорії (/job-offers/all-locations/python) беремо посилання на вакансії.
    2. З кожної сторінки вакансії читаємо розмітку JobPosting (JSON-LD).
    Якщо розмітки немає, беремо видимий текст сторінки."""

    source = "justjoin"

    def __init__(self) -> None:
        self.client = make_client()

    def fetch(self, category: str = "python", limit: int = 50) -> list[RawVacancy]:
        list_url = f"{BASE_URL}/job-offers/all-locations/{category.lower()}"
        response = self.client.get(list_url)
        response.raise_for_status()

        vacancies: list[RawVacancy] = []
        for slug in extract_offer_slugs(response.text)[:limit]:
            vacancy = self._fetch_offer(slug)
            if vacancy:
                vacancies.append(vacancy)
            time.sleep(settings.scrape_delay)
        return vacancies

    def _fetch_offer(self, slug: str) -> RawVacancy | None:
        url = f"{BASE_URL}/job-offer/{slug}"
        try:
            response = self.client.get(url)
            response.raise_for_status()
        except httpx.HTTPError:
            return None
        return parse_offer_page(slug, url, response.text)


def extract_offer_slugs(html: str) -> list[str]:
    """Унікальні slug-и вакансій зі сторінки списку, у порядку появи."""
    seen: dict[str, None] = {}
    for slug in OFFER_LINK.findall(html):
        seen.setdefault(slug, None)
    return list(seen)


def make_external_id(slug: str) -> str:
    """Slug може бути довшим за 64 символи (ліміт колонки), тоді беремо його хеш."""
    return slug if len(slug) <= 64 else hashlib.md5(slug.encode()).hexdigest()


def parse_offer_page(slug: str, url: str, html: str) -> RawVacancy | None:
    posting = find_job_posting(html)
    if posting:
        title = posting.get("title", "")
        company = posting_company(posting)
        text = html_to_text(posting.get("description", ""))
        published = parse_iso_date(posting.get("datePosted"))
    else:
        soup = BeautifulSoup(html, "html.parser")
        heading = soup.find("h1")
        title = heading.get_text(strip=True) if heading else slug
        company = None
        main = soup.find("main") or soup.body
        text = main.get_text("\n", strip=True) if main else ""
        published = None

    if not title or not text:
        return None
    return RawVacancy(
        source="justjoin",
        external_id=make_external_id(slug),
        url=url,
        title=title.strip(),
        company=company,
        country="PL",
        raw_text=text,
        published_at=published,
    )
