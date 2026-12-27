from datetime import datetime

from sqlalchemy import JSON, DateTime, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Vacancy(Base):
    """Одна вакансія: сирі дані зі скрапера + поля, які витягнув LLM."""

    __tablename__ = "vacancies"
    # Одна й та сама вакансія з одного сайту не збережеться двічі
    __table_args__ = (UniqueConstraint("source", "external_id", name="uq_source_external"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # --- сирі дані зі скрапера ---
    source: Mapped[str] = mapped_column(String(32), index=True)  # dou / djinni / justjoin
    external_id: Mapped[str] = mapped_column(String(64))
    url: Mapped[str] = mapped_column(String(512))
    title: Mapped[str] = mapped_column(String(512))
    company: Mapped[str | None] = mapped_column(String(256))
    country: Mapped[str] = mapped_column(String(2), index=True)  # UA / PL
    raw_text: Mapped[str] = mapped_column(Text)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    scraped_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # --- поля, витягнуті LLM (порожні, доки не запущена екстракція) ---
    seniority: Mapped[str | None] = mapped_column(String(16), index=True)
    skills: Mapped[list[str] | None] = mapped_column(JSON)
    salary_min: Mapped[int | None] = mapped_column(Integer)
    salary_max: Mapped[int | None] = mapped_column(Integer)
    salary_currency: Mapped[str | None] = mapped_column(String(8))
    english_level: Mapped[str | None] = mapped_column(String(32))
    remote: Mapped[str | None] = mapped_column(String(16))  # remote / hybrid / office
    ai_type: Mapped[str | None] = mapped_column(String(16))  # builds_ai / uses_ai / none
    extracted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
