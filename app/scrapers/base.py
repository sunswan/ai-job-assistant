from abc import ABC, abstractmethod
from datetime import datetime

from pydantic import BaseModel


class RawVacancy(BaseModel):
    """Спільний формат вакансії для всіх джерел.
    Решта системи (база, LLM, чат) працює лише з ним і не знає, звідки прийшли дані."""

    source: str
    external_id: str
    url: str
    title: str
    company: str | None = None
    country: str  # "UA" | "PL"
    raw_text: str
    published_at: datetime | None = None


class BaseScraper(ABC):
    source: str  # унікальна назва джерела: "dou", "djinni", "justjoin"

    @abstractmethod
    def fetch(self, category: str, limit: int = 50) -> list[RawVacancy]:
        """Повертає до `limit` вакансій з категорії `category`."""
        ...
