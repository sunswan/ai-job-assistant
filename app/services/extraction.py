import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.db_models import Vacancy
from app.models.schemas import ExtractedVacancy
from app.services.llm import structured_call

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """You extract structured data from IT job postings.
Postings may be in Ukrainian, Polish, Russian or English; always answer in English.
Be precise: if information is not stated in the posting, use null or 'unknown'.
Do not guess salaries. Normalize skill names to their canonical form."""

MAX_CHARS = 8000  # обрізаємо дуже довгі описи, щоб не платити за зайві токени


def extract_one(vacancy: Vacancy) -> ExtractedVacancy:
    user_message = f"Job title: {vacancy.title}\n\nPosting:\n{vacancy.raw_text[:MAX_CHARS]}"
    return structured_call(SYSTEM_PROMPT, user_message, ExtractedVacancy)


def apply_extraction(vacancy: Vacancy, data: ExtractedVacancy) -> None:
    vacancy.seniority = data.seniority
    vacancy.skills = sorted(set(data.skills))
    vacancy.salary_min = data.salary_min
    vacancy.salary_max = data.salary_max
    vacancy.salary_currency = data.salary_currency
    vacancy.english_level = data.english_level
    vacancy.remote = data.remote
    vacancy.ai_type = data.ai_type
    vacancy.extracted_at = datetime.now(timezone.utc)


def extract_pending(db: Session, limit: int = 20) -> tuple[int, int]:
    """Обробляє вакансії, для яких ще не запускалась екстракція."""
    pending = db.scalars(
        select(Vacancy).where(Vacancy.extracted_at.is_(None)).limit(limit)
    ).all()

    processed = failed = 0
    for vacancy in pending:
        try:
            apply_extraction(vacancy, extract_one(vacancy))
            db.commit()
            processed += 1
        except Exception:
            db.rollback()
            failed += 1
            log.exception("Не вдалося обробити вакансію id=%s", vacancy.id)
    return processed, failed
