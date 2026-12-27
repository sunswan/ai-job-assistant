from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import vacancies
from app.db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # створюємо таблиці при старті
    yield


app = FastAPI(
    title="AI Job Assistant",
    description="Аналіз ринку IT-вакансій (UA + PL) за допомогою LLM (Claude)",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(vacancies.router)


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok"}
