from app.scrapers.base import BaseScraper
from app.scrapers.dou import DouScraper

# Реєстр скраперів: щоб додати нове джерело, напишіть клас і додайте його сюди
SCRAPERS: dict[str, type[BaseScraper]] = {
    DouScraper.source: DouScraper,
    # DjinniScraper.source: DjinniScraper,     # тиждень 2
    # JustJoinScraper.source: JustJoinScraper, # тиждень 2
}
