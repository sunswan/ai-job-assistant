from app.models.schemas import ExtractedVacancy
from app.scrapers import SCRAPERS
from app.scrapers.base import BaseScraper, RawVacancy
from app.services import extraction


class FakeScraper(BaseScraper):
    """Замість справжнього сайту повертає дві вигадані вакансії."""

    source = "fake"

    def fetch(self, category: str = "Python", limit: int = 50) -> list[RawVacancy]:
        return [
            RawVacancy(source="fake", external_id="1", url="https://example.com/1",
                       title="Junior Python Developer", company="ACME", country="UA",
                       raw_text="FastAPI, Postgres, Docker. English B1. Remote. $800-1200"),
            RawVacancy(source="fake", external_id="2", url="https://example.com/2",
                       title="Senior ML Engineer", company="AI Corp", country="PL",
                       raw_text="PyTorch, LLM, RAG"),
        ][:limit]


def fake_extract(vacancy):
    """Замість Claude повертає фіксовану відповідь."""
    return ExtractedVacancy(
        seniority="junior", skills=["FastAPI", "PostgreSQL", "Docker"],
        salary_min=800, salary_max=1200, salary_currency="USD",
        english_level="B1", remote="remote", ai_type="none",
    )


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_unknown_source(client):
    response = client.post("/vacancies/ingest", params={"source": "nope"})
    assert response.status_code == 400


def test_ingest_extract_and_filter(client, monkeypatch):
    monkeypatch.setitem(SCRAPERS, "fake", FakeScraper)
    monkeypatch.setattr(extraction, "extract_one", fake_extract)

    # 1. Збір: дві нові вакансії
    r = client.post("/vacancies/ingest", params={"source": "fake"})
    assert r.json() == {"source": "fake", "fetched": 2, "new": 2}

    # 2. Повторний збір не створює дублікатів
    r = client.post("/vacancies/ingest", params={"source": "fake"})
    assert r.json()["new"] == 0

    # 3. Екстракція
    r = client.post("/vacancies/extract")
    assert r.json() == {"processed": 2, "failed": 0}

    # 4. Фільтри
    assert len(client.get("/vacancies", params={"country": "pl"}).json()) == 1
    by_skill = client.get("/vacancies", params={"skill": "fastapi"}).json()
    assert len(by_skill) == 2
    assert by_skill[0]["seniority"] == "junior"


class BrokenScraper(BaseScraper):
    """Імітує недоступний сайт."""

    source = "broken"

    def fetch(self, category: str = "Python", limit: int = 50) -> list[RawVacancy]:
        raise ConnectionError("site is down")


def test_ingest_all_survives_broken_source(client, monkeypatch):
    monkeypatch.setattr("app.api.vacancies.SCRAPERS", {"fake": FakeScraper, "broken": BrokenScraper})
    r = client.post("/vacancies/ingest-all")
    assert r.json() == [
        {"source": "fake", "fetched": 2, "new": 2},
        {"source": "broken", "fetched": 0, "new": 0},
    ]
