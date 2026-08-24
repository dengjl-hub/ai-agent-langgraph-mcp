"""LLM 初始化。"""

from __future__ import annotations

from functools import lru_cache

from langchain_openai import ChatOpenAI

from ai_agent_langgraph_mcp.config import get_settings


@lru_cache
def get_llm(model: str | None = None, temperature: float | None = None) -> ChatOpenAI:
    settings = get_settings()
    return ChatOpenAI(
        model=model or settings.llm_model,
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        temperature=temperature if temperature is not None else settings.temperature,
        max_tokens=settings.max_tokens,
    )
