"""Model builders. Services never create a chat model directly: they call get_llm(model) with the agent's model setting.

PrimaryFallbackLLM runs the primary model and falls back to the backup on any error, for plain calls,
structured output and tool binding alike.
"""

from typing import Any, List, Optional, Type

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

from app.config import settings


class StructuredOutputError(Exception):
    """The model returned no valid structured result."""


def _build_llm(model: str) -> BaseChatModel:
    return ChatGoogleGenerativeAI(
        model=model,
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=settings.TEMPERATURE,
        max_output_tokens=settings.MAX_TOKENS,
        timeout=settings.LLM_TIMEOUT_SECONDS,
        max_retries=2,
    )


class PrimaryFallbackLLM:
    """Wraps a primary and a backup chat model behind the calls the services use."""

    def __init__(self, primary: BaseChatModel, backup: BaseChatModel) -> None:
        self.primary = primary
        self.backup = backup

    async def ainvoke(self, messages: List[BaseMessage]) -> BaseMessage:
        return await self.primary.with_fallbacks([self.backup]).ainvoke(messages)

    def bind_tools(self, tools: List[Any]) -> Any:
        return self.primary.bind_tools(tools).with_fallbacks([self.backup.bind_tools(tools)])

    async def ainvoke_structured(self, schema: Type[BaseModel], messages: List[BaseMessage]) -> BaseModel:
        """Returns an instance of `schema` or raises StructuredOutputError."""
        runnable = self.primary.with_structured_output(schema).with_fallbacks(
            [self.backup.with_structured_output(schema)]
        )
        result: Optional[BaseModel] = await runnable.ainvoke(messages)
        if result is None:
            raise StructuredOutputError(f"model returned no valid {schema.__name__}")
        else:
            return result


def get_llm(model: Optional[str] = None) -> PrimaryFallbackLLM:
    return PrimaryFallbackLLM(_build_llm(model or settings.PRIMARY_MODEL), _build_llm(settings.BACKUP_MODEL))
