import re
import time
from datetime import datetime, timezone
from time import struct_time

import feedparser
import httpx
from bs4 import BeautifulSoup

from app.config import settings
from app.scrapers.base import BaseScraper, RawVacancy

RSS_URL = "https://jobs.dou.ua/vacancies/feeds/"


class DouScraper(BaseScraper):
    """Збирає вакансії з jobs.dou.ua через офіційні публічні RSS-стрічки.

    RSS дає список вакансій (назва, посилання, короткий опис), а повний текст
    беремо зі сторінки самої вакансії. Якщо сторінку не вдалося розібрати,
    використовуємо опис з RSS."""

    source = "dou"

    def __init__(self) -> None:
        self.client = httpx.Client(
            headers={"User-Agent": settings.user_agent},
            timeout=20,
            follow_redirects=True,
        )

    def fetch(self, category: str = "Python", limit: int = 50) -> list[RawVacancy]:
        response = self.client.get(RSS_URL, params={"category": category})
        response.raise_for_status()
        feed = feedparser.parse(response.text)

        vacancies: list[RawVacancy] = []
        for entry in feed.entries[:limit]:
            vacancy = self._parse_entry(entry)
            if vacancy is None:
                continue
            full_text = self._fetch_full_text(vacancy.url)
            if full_text:
                vacancy.raw_text = full_text
            vacancies.append(vacancy)
            time.sleep(settings.scrape_delay)  # ввічлива пауза між запитами
        return vacancies

    @staticmethod
    def _parse_entry(entry) -> RawVacancy | None:
        url = entry.get("link", "").split("?")[0]  # прибираємо utm-мітки
        match = re.search(r"/vacancies/(\d+)", url)
        if not match:
            return None

        title, company = split_title(entry.get("title", ""))
        description_html = entry.get("description", "") or entry.get("summary", "")
        text = BeautifulSoup(description_html, "html.parser").get_text("\n", strip=True)

        return RawVacancy(
            source="dou",
            external_id=match.group(1),
            url=url,
            title=title,
            company=company,
            country="UA",
            raw_text=text,
            published_at=to_datetime(entry.get("published_parsed")),
        )

    def _fetch_full_text(self, url: str) -> str | None:
        try:
            response = self.client.get(url)
            response.raise_for_status()
        except httpx.HTTPError:
            return None
        soup = BeautifulSoup(response.text, "html.parser")
        # Основний текст вакансії на DOU лежить у блоці з класом vacancy-section
        block = soup.select_one(".vacancy-section") or soup.select_one(".b-typo")
        return block.get_text("\n", strip=True) if block else None


def split_title(raw_title: str) -> tuple[str, str | None]:
    """Заголовок у RSS DOU має вигляд 'Junior Python Developer в Company, Київ'.
    Розділяємо на назву посади та компанію."""
    parts = raw_title.rsplit(" в ", 1)
    if len(parts) == 2:
        title, rest = parts
        company = rest.split(",")[0].strip()
        return title.strip(), company or None
    return raw_title.strip(), None


def to_datetime(parsed: struct_time | None) -> datetime | None:
    if not parsed:
        return None
    return datetime(*parsed[:6], tzinfo=timezone.utc)
