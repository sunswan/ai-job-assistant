from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.db_models import Vacancy
from app.models.schemas import ExtractResult, IngestResult, VacancyOut
from app.scrapers import SCRAPERS
from app.services.extraction import extract_pending

router = APIRouter(prefix="/vacancies", tags=["vacancies"])


@router.post("/ingest", response_model=IngestResult)
def ingest(
    source: str = Query("dou", description="Джерело: " + ", ".join(SCRAPERS)),
    category: str = Query("Python", description="Категорія на сайті-джерелі"),
    limit: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Збирає вакансії з джерела і зберігає нові в базу."""
    scraper_cls = SCRAPERS.get(source)
    if scraper_cls is None:
        raise HTTPException(400, f"Невідоме джерело '{source}'. Доступні: {list(SCRAPERS)}")

    return _ingest_from(source, category, limit, db)


@router.post("/ingest-all", response_model=list[IngestResult])
def ingest_all(
    category: str = Query("Python", description="Категорія (однакова для всіх сайтів)"),
    limit: int = Query(10, ge=1, le=200, description="Ліміт для КОЖНОГО джерела"),
    db: Session = Depends(get_db),
):
    """Збирає вакансії з усіх джерел по черзі.
    Якщо один сайт недоступний, решта все одно обробляються."""
    results = []
    for source in SCRAPERS:
        try:
            results.append(_ingest_from(source, category, limit, db))
        except Exception:
            db.rollback()
            results.append(IngestResult(source=source, fetched=0, new=0))
    return results


def _ingest_from(source: str, category: str, limit: int, db: Session) -> IngestResult:
    """Спільна логіка: зібрати вакансії з одного джерела і зберегти нові."""
    raw_vacancies = SCRAPERS[source]().fetch(category=category, limit=limit)

    new = 0
    for raw in raw_vacancies:
        exists = db.scalar(
            select(Vacancy.id).where(
                Vacancy.source == raw.source, Vacancy.external_id == raw.external_id
            )
        )
        if exists:
            continue
        db.add(Vacancy(**raw.model_dump()))
        new += 1
    db.commit()
    return IngestResult(source=source, fetched=len(raw_vacancies), new=new)


@router.post("/extract", response_model=ExtractResult)
def extract(limit: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)):
    """Запускає LLM-екстракцію (Claude) для ще не оброблених вакансій."""
    processed, failed = extract_pending(db, limit=limit)
    return ExtractResult(processed=processed, failed=failed)


@router.get("", response_model=list[VacancyOut])
def list_vacancies(
    source: str | None = None,
    country: str | None = Query(None, description="UA або PL"),
    seniority: str | None = Query(None, description="junior, middle, senior..."),
    skill: str | None = Query(None, description="Наприклад FastAPI"),
    ai_type: str | None = Query(None, description="builds_ai, uses_ai, none"),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Список вакансій з фільтрами."""
    query = select(Vacancy).order_by(Vacancy.published_at.desc().nulls_last())
    if source:
        query = query.where(Vacancy.source == source)
    if country:
        query = query.where(Vacancy.country == country.upper())
    if seniority:
        query = query.where(Vacancy.seniority == seniority)
    if ai_type:
        query = query.where(Vacancy.ai_type == ai_type)

    vacancies = db.scalars(query).all()
    if skill:
        # Фільтр по JSON-списку робимо в Python — просто і працює з будь-якою БД.
        # Коли вакансій стане тисячі, можна перенести в SQL.
        wanted = skill.lower()
        vacancies = [v for v in vacancies if v.skills and wanted in (s.lower() for s in v.skills)]
    return vacancies[:limit]


@router.get("/{vacancy_id}", response_model=VacancyOut)
def get_vacancy(vacancy_id: int, db: Session = Depends(get_db)):
    vacancy = db.get(Vacancy, vacancy_id)
    if vacancy is None:
        raise HTTPException(404, "Вакансію не знайдено")
    return vacancy
