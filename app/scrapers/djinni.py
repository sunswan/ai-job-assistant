import re
import time

import feedparser
import httpx

from app.config import settings
from app.scrapers.base import BaseScraper, RawVacancy
from app.scrapers.dou import to_datetime
from app.scrapers.utils import find_job_posting, html_to_text, make_client, posting_company

RSS_URL = "https://djinni.co/jobs/rss/"


class DjinniScraper(BaseScraper):
    """Збирає вакансії з djinni.co.

    Список беремо з публічного RSS (/jobs/rss/?primary_keyword=Python),
    а повні дані — з розмітки JobPosting на сторінці вакансії.
    Якщо сторінку не вдалося розібрати, лишається опис з RSS."""

    source = "djinni"

    def __init__(self) -> None:
        self.client = make_client()

    def fetch(self, category: str = "Python", limit: int = 50) -> list[RawVacancy]:
        response = self.client.get(RSS_URL, params={"primary_keyword": category})
        response.raise_for_status()
        feed = feedparser.parse(response.text)

        vacancies: list[RawVacancy] = []
        for entry in feed.entries[:limit]:
            vacancy = self._parse_entry(entry)
            if vacancy is None:
                continue
            self._enrich_from_page(vacancy)
            vacancies.append(vacancy)
            time.sleep(settings.scrape_delay)
        return vacancies

    @staticmethod
    def _parse_entry(entry) -> RawVacancy | None:
        url = entry.get("link", "").split("?")[0]
        match = re.search(r"/jobs/(\d+)", url)
        if not match:
            return None
        description = entry.get("description", "") or entry.get("summary", "")
        return RawVacancy(
            source="djinni",
            external_id=match.group(1),
            url=url,
            title=entry.get("title", "").strip(),
            company=entry.get("author") or None,
            country="UA",
            raw_text=html_to_text(description),
            published_at=to_datetime(entry.get("published_parsed")),
        )

    def _enrich_from_page(self, vacancy: RawVacancy) -> None:
        try:
            response = self.client.get(vacancy.url)
            response.raise_for_status()
        except httpx.HTTPError:
            return
        posting = find_job_posting(response.text)
        if not posting:
            return
        text = html_to_text(posting.get("description", ""))
        if len(text) > len(vacancy.raw_text):
            vacancy.raw_text = text
        vacancy.company = posting_company(posting) or vacancy.company
