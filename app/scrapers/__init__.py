from app.scrapers.base import BaseScraper
from app.scrapers.djinni import DjinniScraper
from app.scrapers.dou import DouScraper
from app.scrapers.justjoin import JustJoinScraper

# Реєстр скраперів: щоб додати нове джерело, напишіть клас і додайте його сюди
SCRAPERS: dict[str, type[BaseScraper]] = {
    DouScraper.source: DouScraper,
    DjinniScraper.source: DjinniScraper,
    JustJoinScraper.source: JustJoinScraper,
}
