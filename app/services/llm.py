from typing import TypeVar

import anthropic
from pydantic import BaseModel

from app.config import settings

T = TypeVar("T", bound=BaseModel)

_client: anthropic.Anthropic | None = None


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        if not settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY не задано — додайте його у файл .env")
        _client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    return _client


def structured_call(system: str, user: str, schema: type[T], max_tokens: int = 1024) -> T:
    """Просить Claude повернути відповідь строго за Pydantic-схемою.

    Трюк: описуємо схему як «інструмент» і змушуємо модель його викликати
    (tool_choice). Аргументи виклику — це і є наш JSON, який Pydantic перевіряє."""
    tool_name = "save_result"
    response = get_client().messages.create(
        model=settings.llm_model,
        max_tokens=max_tokens,
        system=system,
        tools=[
            {
                "name": tool_name,
                "description": "Save the extracted structured data.",
                "input_schema": schema.model_json_schema(),
            }
        ],
        tool_choice={"type": "tool", "name": tool_name},
        messages=[{"role": "user", "content": user}],
    )
    for block in response.content:
        if block.type == "tool_use":
            return schema.model_validate(block.input)
    raise ValueError("Модель не повернула структуровану відповідь")
