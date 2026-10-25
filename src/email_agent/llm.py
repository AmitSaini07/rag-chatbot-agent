"""
LLM helper
----------
One function does all LLM work: `ask_structured(schema, system, user)`.
It returns a validated Pydantic object. If the main provider fails
(bad key, quota, outage) and the other provider has a key, it retries there.
"""
import logging
from typing import Optional, Type, TypeVar

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from email_agent.config import get_settings

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


def _build_model(provider: str):
    s = get_settings()
    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=s.openai_model, api_key=s.openai_api_key, temperature=s.temperature)
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=s.gemini_model, google_api_key=s.gemini_api_key, temperature=s.temperature
        )
    raise ValueError(f"Unknown provider: {provider}")


def _has_key(provider: str) -> bool:
    s = get_settings()
    return bool(s.openai_api_key if provider == "openai" else s.gemini_api_key)


def _call(provider: str, schema: Type[T], system: str, user: str) -> T:
    model = _build_model(provider)
    if provider == "openai":
        # function_calling works with every Pydantic schema (no strict-mode limits)
        structured = model.with_structured_output(schema, method="function_calling")
    else:
        structured = model.with_structured_output(schema)
    return structured.invoke([SystemMessage(content=system), HumanMessage(content=user)])


def ask_structured(schema: Type[T], system: str, user: str, provider: Optional[str] = None) -> T:
    """Ask the LLM and get back a validated `schema` object."""
    primary = provider or get_settings().llm_provider
    backup = "gemini" if primary == "openai" else "openai"

    if not _has_key(primary) and _has_key(backup):
        log.warning("No API key for %s, using %s instead", primary, backup)
        primary, backup = backup, primary

    try:
        return _call(primary, schema, system, user)
    except Exception as err:
        if _has_key(backup):
            log.warning("%s failed (%s). Falling back to %s", primary, err, backup)
            return _call(backup, schema, system, user)
        raise
