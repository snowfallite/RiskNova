import json
from typing import AsyncGenerator
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.logging import get_logger
from backend.app.db.repositories.ai_repo import AIMessageRepository
from backend.app.db.repositories.settings_repo import SettingsRepository

logger = get_logger(__name__)

DEFAULT_SYSTEM_PROMPT = (
    "Ты — профессиональный инвестиционный аналитик платформы RiskNova. "
    "Ты помогаешь анализировать эмитентов, финансовые инструменты и портфели. "
    "Отвечай структурированно, используй markdown для форматирования. "
    "При анализе акций учитывай мультипликаторы, дивидендную историю и рыночные тренды. "
    "Ты работаешь исключительно в сфере финансов и инвестиций. "
    "Запросы, не связанные с финансовой тематикой, вежливо отклоняй."
)


class AIAgentService:
    def __init__(self, session: AsyncSession):
        self._session = session
        self._settings_repo = SettingsRepository(session)
        self._msg_repo = AIMessageRepository(session)

    async def _get_llm(self):
        provider = await self._settings_repo.get("ai_provider") or "openai"
        model = await self._settings_repo.get("ai_model") or "gpt-4o"
        api_key = await self._settings_repo.get("ai_api_key") or ""
        base_url = await self._settings_repo.get("ai_base_url") or None
        temperature = await self._settings_repo.get_float("ai_temperature", 0.7)
        max_tokens = await self._settings_repo.get_int("ai_max_tokens", 2048)

        if provider == "openai":
            from langchain_openai import ChatOpenAI
            kwargs = {"model": model, "api_key": api_key, "temperature": temperature, "max_tokens": max_tokens}
            if base_url:
                kwargs["base_url"] = base_url
            return ChatOpenAI(**kwargs)
        elif provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(model=model, api_key=api_key, temperature=temperature, max_tokens=max_tokens)
        else:
            from langchain_openai import ChatOpenAI
            kwargs = {"model": model, "api_key": api_key, "temperature": temperature, "max_tokens": max_tokens}
            if base_url:
                kwargs["base_url"] = base_url
            return ChatOpenAI(**kwargs)

    async def _get_tools(self):
        from backend.app.services.ai.tools import get_platform_tools
        web_enabled = await self._settings_repo.get_bool("web_search_enabled", True)
        tavily_key = await self._settings_repo.get("tavily_api_key")
        return get_platform_tools(self._session, web_enabled=web_enabled, tavily_key=tavily_key)

    async def _build_messages(self, chat_id: UUID, user_message: str, page_context: dict | None = None):
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

        system_prompt = await self._settings_repo.get("ai_system_prompt") or DEFAULT_SYSTEM_PROMPT
        context_limit = await self._settings_repo.get_int("ai_context_messages", 20)

        messages = [SystemMessage(content=system_prompt)]

        if page_context:
            from backend.app.services.ai.context_resolver import resolve_context
            context_text = await resolve_context(self._session, page_context)
            if context_text:
                messages.append(SystemMessage(content=f"[PLATFORM CONTEXT]\n{context_text}"))

        history = await self._msg_repo.get_by_chat(chat_id, limit=context_limit)
        for msg in history:
            if msg.role == "user":
                messages.append(HumanMessage(content=msg.content))
            elif msg.role == "assistant":
                messages.append(AIMessage(content=msg.content))

        return messages

    async def stream_response(
        self, chat_id: UUID, user_message: str, page_context: dict | None = None
    ) -> AsyncGenerator[str, None]:
        try:
            llm = await self._get_llm()
            tools = await self._get_tools()
            messages = await self._build_messages(chat_id, user_message, page_context)

            if tools:
                llm_with_tools = llm.bind_tools(tools)
            else:
                llm_with_tools = llm

            full_response = ""
            async for chunk in llm_with_tools.astream(messages):
                if hasattr(chunk, "content") and chunk.content:
                    full_response += chunk.content
                    yield json.dumps({"content": chunk.content, "done": False})

            await self._msg_repo.create(
                chat_id=chat_id,
                role="assistant",
                content=full_response,
                model=await self._settings_repo.get("ai_model") or "gpt-4o",
            )
            await self._session.commit()

            yield json.dumps({"content": "", "done": True})

        except Exception as e:
            logger.error("ai_stream_error", error=str(e))
            error_msg = f"Ошибка AI-агента: {str(e)}"
            await self._msg_repo.create(
                chat_id=chat_id,
                role="assistant",
                content=error_msg,
            )
            await self._session.commit()
            yield json.dumps({"content": error_msg, "done": True, "error": True})

    async def test_connection(self, message: str) -> str:
        llm = await self._get_llm()
        from langchain_core.messages import HumanMessage
        response = await llm.ainvoke([HumanMessage(content=message)])
        return response.content
