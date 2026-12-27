# 🤖 AI Job Assistant

Сервіс для аналізу ринку IT-вакансій в Україні та Польщі за допомогою LLM (Claude).

Збирає вакансії з кількох сайтів, Claude витягує з кожної структуровані дані
(навички, рівень, зарплата, англійська, формат роботи, чи це AI-роль),
а API дозволяє фільтрувати й аналізувати ринок.

## Архітектура

```
Скрапери (DOU ✅, Djinni 📋, justjoin.it 📋)
        │  спільний формат RawVacancy
        ▼
PostgreSQL ── LLM-екстракція (Claude, structured output) ── поля в БД
        │
        ▼
FastAPI: /vacancies (фільтри) · /analytics 📋 · /chat (RAG) 📋 · /cv/match 📋
```
✅ готово · 🔄 в роботі · 📋 план

## Стек
FastAPI · Pydantic · SQLAlchemy · PostgreSQL + pgvector · Anthropic Claude API ·
httpx · BeautifulSoup · feedparser · pytest · Docker

## Запуск

1. Скопіюйте `.env.example` у `.env` і впишіть свій `ANTHROPIC_API_KEY`.
2. Запустіть:
   ```bash
   docker compose up --build
   ```
3. Відкрийте Swagger: http://localhost:8000/docs

### Перший сценарій у Swagger
1. `POST /vacancies/ingest` з параметрами `source=dou`, `category=Python`, `limit=10`: збирає вакансії
2. `POST /vacancies/extract` з `limit=10`: Claude обробляє вакансії
3. `GET /vacancies?seniority=junior&skill=FastAPI`: фільтрує результат

## Тести
```bash
pip install -r requirements.txt
pytest
```
Тести працюють без API-ключа та інтернету: сайт і LLM замінені заглушками.

## Як додати нове джерело
1. Створіть `app/scrapers/<назва>.py` з класом-нащадком `BaseScraper`, який повертає `list[RawVacancy]`.
2. Додайте клас у словник `SCRAPERS` у `app/scrapers/__init__.py`.

## Roadmap
- [x] Скелет FastAPI + PostgreSQL у Docker
- [x] Скрапер DOU (RSS + повний текст вакансії)
- [x] LLM-екстракція через Claude зі структурованим виходом
- [x] Фільтри вакансій, захист від дублікатів, тести
- [ ] Скрапери Djinni та justjoin.it
- [ ] Оцінка точності екстракції на розмічених вакансіях
- [ ] Аналітика: топ навичок, зарплати, порівняння UA і PL
- [ ] Embeddings + pgvector, RAG-чат `/chat`
- [ ] Матчинг CV з вакансіями і gap-аналіз
- [ ] Streamlit-інтерфейс
