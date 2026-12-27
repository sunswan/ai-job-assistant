"""Спільні помічники для скраперів."""
import json
from datetime import datetime

import httpx
from bs4 import BeautifulSoup

from app.config import settings


def make_client() -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": settings.user_agent},
        timeout=20,
        follow_redirects=True,
    )


def html_to_text(html: str) -> str:
    return BeautifulSoup(html or "", "html.parser").get_text("\n", strip=True)


def find_job_posting(html: str) -> dict | None:
    """Шукає на сторінці розмітку JobPosting (JSON-LD).

    Сайти вакансій вбудовують її для Google Jobs: це стандартизований JSON
    з назвою, компанією, датою і описом. Парсити його надійніше, ніж HTML-верстку,
    яка часто змінюється."""
    soup = BeautifulSoup(html, "html.parser")
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
        except json.JSONDecodeError:
            continue
        for item in _iter_items(data):
            item_type = item.get("@type")
            if item_type == "JobPosting" or (isinstance(item_type, list) and "JobPosting" in item_type):
                return item
    return None


def _iter_items(data):
    """JSON-LD буває об'єктом, списком або містить @graph — обходимо всі варіанти."""
    if isinstance(data, list):
        for element in data:
            yield from _iter_items(element)
    elif isinstance(data, dict):
        yield data
        if "@graph" in data:
            yield from _iter_items(data["@graph"])


def posting_company(posting: dict) -> str | None:
    org = posting.get("hiringOrganization")
    if isinstance(org, dict):
        return org.get("name")
    if isinstance(org, str):
        return org
    return None


def parse_iso_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
