from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Налаштування читаються зі змінних середовища або файлу .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: str = ""
    llm_model: str = "claude-haiku-5-5"
    database_url: str = "postgresql+psycopg://jobs:jobs@localhost:5432/jobs"

    # Пауза між запитами до сайтів (секунди) — щоб не навантажувати їх
    scrape_delay: float = 1.5
    user_agent: str = "Mozilla/5.0 (compatible; AIJobAssistant/0.1; student project)"


settings = Settings()
