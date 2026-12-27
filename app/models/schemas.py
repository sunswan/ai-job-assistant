from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ExtractedVacancy(BaseModel):
    """Схема, яку LLM має заповнити для кожної вакансії.
    Описи полів (description) потрапляють у промпт — це інструкція для моделі."""

    seniority: Literal["trainee", "junior", "middle", "senior", "lead", "unknown"] = Field(
        description="Required level. 'Strong Junior' -> junior, 'Middle+' -> middle."
    )
    skills: list[str] = Field(
        description=(
            "Technical skills, normalized to canonical English names: "
            "'Postgres'/'PG' -> 'PostgreSQL', 'питон' -> 'Python', 'k8s' -> 'Kubernetes'. "
            "Only technologies, tools and frameworks; no soft skills."
        )
    )
    salary_min: int | None = Field(None, description="Lower salary bound per month, number only")
    salary_max: int | None = Field(None, description="Upper salary bound per month, number only")
    salary_currency: Literal["USD", "EUR", "PLN", "UAH"] | None = None
    english_level: str | None = Field(None, description="E.g. 'B1', 'B2', 'C1', or null")
    remote: Literal["remote", "hybrid", "office", "unknown"]
    ai_type: Literal["builds_ai", "uses_ai", "none"] = Field(
        description=(
            "builds_ai: the job is building AI/ML/LLM systems; "
            "uses_ai: the job only expects using AI tools (Copilot, Claude, ChatGPT); "
            "none: AI not mentioned."
        )
    )


class VacancyOut(BaseModel):
    """Те, що API повертає назовні."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    source: str
    url: str
    title: str
    company: str | None
    country: str
    published_at: datetime | None
    seniority: str | None
    skills: list[str] | None
    salary_min: int | None
    salary_max: int | None
    salary_currency: str | None
    english_level: str | None
    remote: str | None
    ai_type: str | None


class IngestResult(BaseModel):
    source: str
    fetched: int
    new: int


class ExtractResult(BaseModel):
    processed: int
    failed: int
