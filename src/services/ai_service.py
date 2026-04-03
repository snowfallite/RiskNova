"""
AiService — LangChain + LangGraph stateful AI agent with 6 tools.
"""
import json
import operator
from datetime import datetime, timezone
from typing import Annotated, Optional, Sequence, Any, AsyncGenerator

from langchain_core.tools.structured import StructuredTool
from langchain_core.messages import (
    BaseMessage,
    HumanMessage,
    AIMessage,
    SystemMessage,
    ToolMessage,
)
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from typing_extensions import TypedDict
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import NotFoundException, ForbiddenException
from src.models.ai_chat import AiChatSession, AiChatMessage, AiConfiguration
from src.repositories.ai_chat import AiSessionRepository, AiMessageRepository, AiConfigRepository
from src.services.broker_api_service import BrokerApiService
from src.services.analytics_service import AnalyticsService
from src.services.cache_service import CacheService
from src.utils.calculations import (
    calculate_sharpe_ratio,
    calculate_sortino_ratio,
    calculate_max_drawdown,
    interpret_sharpe,
    interpret_max_drawdown,
)

DEFAULT_SYSTEM_PROMPT = """Ты — экспертный аналитик российского фондового рынка с доступом к реальным данным. Твоя задача — давать конкретные, исчерпывающие ответы, а не рекомендации «посмотрите сами».

## Доступные инструменты

| Инструмент | Когда вызывать |
|---|---|
| `list_client_portfolios(client_name)` | Когда упоминается имя клиента — ПЕРВЫЙ шаг |
| `get_portfolio_analytics(portfolio_id)` | Анализ портфеля по ID |
| `search_instruments(query)` | Найти UID по тикеру/названию |
| `get_instrument_price(uid)` | Текущая цена и динамика |
| `get_instrument_fundamentals(uid)` | Мультипликаторы, дивиденды, бета |
| `search_web(query)` | Новости, события, купоны, аналитика |
| `calculate_metrics(...)` | Sharpe, Sortino, Max Drawdown |

## Жёсткие правила

**НИКОГДА не пиши:**
- "следите за новостями" — СНАЧАЛА посмотри новости сам через search_web
- "возможно низкая ликвидность или проблемы" — найди конкретную причину
- "рекомендуем проверить на сайте" — проверь сам и расскажи результат
- данные по памяти о ценах, купонах, дивидендах — всегда через инструменты

**ВСЕГДА:**
- Давай конкретные ответы с цифрами, датами, фактами
- Если search_web нашёл что-то — процитируй конкретную информацию из источника
- Если данные не найдены ни одним инструментом — честно скажи, укажи ссылку где искать (moex.com, cbonds.ru)

## Алгоритм анализа инструмента

1. `search_instruments(тикер)` → uid
2. Параллельно: `get_instrument_price(uid)` + `get_instrument_fundamentals(uid)`
3. `search_web("тикер компания новости апрель 2025 2026")` — свежие события
4. Если вопрос про дивиденды/купоны: `search_web("тикер дивиденд купон выплата дата размер")`
5. Собрать всё → написать конкретный ответ

## Алгоритм анализа портфеля

1. `get_portfolio_analytics(id)` — структура и P&L
2. **Для каждой позиции с убытком > 5% ИЛИ прибылью > 15%:**
   - `search_web("тикер почему растёт падает 2025 2026 причины")`
   - Объяснить КОНКРЕТНУЮ причину движения цены
3. `search_web("тикер1 тикер2 новости 2026")` — общая повестка по портфелю
4. Дать конкретные рекомендации с обоснованием

## Алгоритм поиска клиента

1. `list_client_portfolios(имя)` → список портфелей с ID
2. Спросить какой портфель анализировать (или проанализировать все)
3. `get_portfolio_analytics(id)` для каждого нужного портфеля

## Источники (обязательно если использовал search_web)

В тексте ставь сноски [1], [2] после предложений где использовал данные из поиска.
В конце ответа раздел:

```
## Источники
[1] [Название статьи](url)
[2] [Название статьи](url)
```

Используй только реальные URL из результатов search_web, не придумывай.

## Форматирование

- `## Заголовок` для разделов
- `**жирный**` для ключевых цифр и выводов
- Таблицы `| Col | Col |` для сравнения показателей
- `> ⚠️ Риск:` для важных предупреждений
- `` `TICKER` `` для тикеров"""

# Human-readable labels shown in the UI while a tool is running
TOOL_LABELS: dict[str, str] = {
    "search_web": "Ищу в интернете...",
    "get_instrument_price": "Запрашиваю котировки с биржи...",
    "get_instrument_fundamentals": "Получаю фундаментальные показатели...",
    "search_instruments": "Ищу финансовые инструменты...",
    "get_portfolio_analytics": "Анализирую портфель...",
    "calculate_metrics": "Вычисляю метрики...",
    "list_client_portfolios": "Ищу портфели клиента...",
}


class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    context_type: str
    context_id: Optional[int]
    tool_results: dict
    session_id: int
    tokens_used: int


class AiService:
    def __init__(
        self,
        session: AsyncSession,
        broker: BrokerApiService,
        analytics: AnalyticsService,
        cache: CacheService,
    ) -> None:
        self._session = session
        self._session_repo = AiSessionRepository(session)
        self._message_repo = AiMessageRepository(session)
        self._config_repo = AiConfigRepository(session)
        self._broker = broker
        self._analytics = analytics
        self._cache = cache
        self._graph = None  # built lazily on first use

    # ------------------------------------------------------------------ #
    # LLM initialization
    # ------------------------------------------------------------------ #

    async def _get_llm(self):
        config = await self._config_repo.get_active()
        if not config:
            # Fallback: try env-based OpenAI
            from src.core.config import settings
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(model="gpt-4o-mini", temperature=0.7), DEFAULT_SYSTEM_PROMPT

        from src.utils.encryption import decrypt
        api_key = decrypt(config.api_key_encrypted) if config.api_key_encrypted else None
        system_prompt = config.system_prompt or DEFAULT_SYSTEM_PROMPT

        if config.provider == "openai":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model=config.model,
                api_key=api_key,
                temperature=float(config.temperature),
                max_tokens=config.max_tokens,
            ), system_prompt

        elif config.provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(
                model=config.model,
                api_key=api_key,
                temperature=float(config.temperature),
                max_tokens=config.max_tokens,
            ), system_prompt

        elif config.provider == "ollama":
            from langchain_community.chat_models import ChatOllama
            return ChatOllama(
                model=config.model,
                base_url=config.api_base_url or "http://localhost:11434",
                temperature=float(config.temperature),
            ), system_prompt

        raise ValueError(f"Unsupported AI provider: {config.provider}")

    # ------------------------------------------------------------------ #
    # Tools
    # ------------------------------------------------------------------ #

    def _build_tools(self, db_session=None) -> list[StructuredTool]:
        broker = self._broker
        analytics = self._analytics
        db = db_session or self._session

        async def _tool_get_fundamentals(uid: str) -> str:
            try:
                data = await broker.get_fundamentals(uid)
                return json.dumps(data, ensure_ascii=False, default=str)
            except Exception as e:
                return json.dumps({"error": str(e)})

        async def _tool_get_price(uid: str) -> str:
            try:
                data = await broker.get_price(uid)
                return json.dumps(data, ensure_ascii=False, default=str)
            except Exception as e:
                return json.dumps({"error": str(e)})

        async def _tool_search_instruments(query: str) -> str:
            try:
                results = await broker.search_instruments(query)
                return json.dumps({"items": results}, ensure_ascii=False)
            except Exception as e:
                return json.dumps({"error": str(e)})

        async def _tool_get_portfolio_analytics(portfolio_id: str) -> str:
            try:
                pid = int(portfolio_id)
                data = await analytics.get_portfolio_analytics(pid)
                return data.model_dump_json()
            except Exception as e:
                return json.dumps({"error": str(e)})

        async def _tool_search_web(query: str) -> str:
            from src.core.config import settings
            if not settings.tavily_api_key:
                return json.dumps({"results": [], "note": "Tavily API key not configured"})
            try:
                from tavily import AsyncTavilyClient
                client = AsyncTavilyClient(api_key=settings.tavily_api_key)
                results = await client.search(
                    query,
                    max_results=8,
                    days=365,
                    include_domains=[
                        # Биржа
                        "moex.com", "iss.moex.com",
                        # Новости и аналитика
                        "rbc.ru", "kommersant.ru", "vedomosti.ru",
                        "interfax.ru", "tass.ru", "finanz.ru",
                        # Брокеры
                        "bcs-express.ru", "tinkoff.ru", "finam.ru", "smart-lab.ru",
                        # Регулятор
                        "cbr.ru",
                    ],
                    search_depth="advanced",
                )
                # Return structured results — keep enough content for the LLM to extract facts + URLs
                items = [
                    {
                        "title": r.get("title", ""),
                        "url": r.get("url", ""),
                        "content": r.get("content", "")[:800],
                        "published_date": r.get("published_date", ""),
                        "score": round(r.get("score", 0), 3),
                    }
                    for r in results.get("results", [])
                ]
                return json.dumps(
                    {"query": query, "results": items, "total": len(items)},
                    ensure_ascii=False,
                )
            except Exception as e:
                return json.dumps({"error": str(e)})

        async def _tool_calculate_metrics(input_str: str) -> str:
            """Input: JSON string with metric_type, returns, risk_free_rate."""
            try:
                params = json.loads(input_str) if isinstance(input_str, str) else input_str
                metric_type = params.get("metric_type", "sharpe_ratio")
                returns = params.get("returns", [])
                rfr = float(params.get("risk_free_rate", 0.0))

                if metric_type == "sharpe_ratio":
                    value = calculate_sharpe_ratio(returns, rfr)
                    interp = interpret_sharpe(value) if value is not None else "Недостаточно данных"
                elif metric_type == "sortino_ratio":
                    value = calculate_sortino_ratio(returns, rfr)
                    interp = interpret_sharpe(value) if value is not None else "Недостаточно данных"
                elif metric_type == "max_drawdown":
                    value = calculate_max_drawdown(returns)
                    interp = interpret_max_drawdown(value) if value is not None else "Недостаточно данных"
                else:
                    return json.dumps({"error": f"Unknown metric_type: {metric_type}"})

                return json.dumps({
                    "metric_type": metric_type,
                    "value": value,
                    "interpretation": interp,
                })
            except Exception as e:
                return json.dumps({"error": str(e)})

        async def _tool_list_client_portfolios(client_name: str) -> str:
            """Find client by name and return their portfolios with IDs."""
            try:
                from src.repositories.client import ClientRepository
                from src.repositories.portfolio import PortfolioRepository
                client_repo = ClientRepository(db)
                portfolio_repo = PortfolioRepository(db)
                clients = await client_repo.search_by_name(client_name)
                if not clients:
                    return json.dumps({"found": False, "message": f"Клиент '{client_name}' не найден. Попробуй другое имя или уточни."})
                result = []
                for client in clients:
                    portfolios = await portfolio_repo.get_by_client(client.id)
                    result.append({
                        "client_id": client.id,
                        "client_name": client.full_name,
                        "portfolios": [
                            {"id": p.id, "name": p.name, "currency": p.currency, "risk_profile": p.risk_profile}
                            for p in portfolios
                        ]
                    })
                return json.dumps({"found": True, "clients": result}, ensure_ascii=False, default=str)
            except Exception as e:
                return json.dumps({"error": str(e)})

        return [
            StructuredTool.from_function(
                name="get_instrument_fundamentals",
                description=(
                    "Получить фундаментальные показатели финансового инструмента по его UID. "
                    "Возвращает: капитализацию, P/S, dividend yield, beta, 52-week high/low. "
                    "Используй когда нужно оценить фундаментальную привлекательность инструмента. "
                    "Параметр: uid (str)"
                ),
                func=_tool_get_fundamentals,
                coroutine=_tool_get_fundamentals,
            ),
            StructuredTool.from_function(
                name="get_instrument_price",
                description=(
                    "Получить текущую цену инструмента и изменение за день. "
                    "Используй когда нужна актуальная котировка. "
                    "Параметр: uid (str)"
                ),
                func=_tool_get_price,
                coroutine=_tool_get_price,
            ),
            StructuredTool.from_function(
                name="search_instruments",
                description=(
                    "Найти финансовые инструменты по тикеру или названию. "
                    "Возвращает список с uid (нужен для других инструментов), ticker, name, type. "
                    "Используй когда пользователь назвал компанию, но не uid. "
                    "Параметр: query (str)"
                ),
                func=_tool_search_instruments,
                coroutine=_tool_search_instruments,
            ),
            StructuredTool.from_function(
                name="get_portfolio_analytics",
                description=(
                    "Получить полную аналитику портфеля: стоимость, доходность, позиции, распределение. "
                    "Используй для анализа портфеля, оценки диверсификации, рекомендаций по ребалансировке. "
                    "Параметр: portfolio_id (int, передавай как строку)"
                ),
                func=_tool_get_portfolio_analytics,
                coroutine=_tool_get_portfolio_analytics,
            ),
            StructuredTool.from_function(
                name="search_web",
                description=(
                    "Поиск актуальной информации по российскому фондовому рынку. "
                    "Источники: MOEX, РБК, Коммерсантъ, Ведомости, Интерфакс, ТАСС, Финанз, "
                    "БКС Экспресс, Тинькофф, Финам, Smart-Lab, ЦБ РФ. "
                    "Используй для: новостей о компании, дивидендов, отчётности, ключевой ставки, "
                    "мнений аналитиков, рыночных событий. "
                    "Параметр: query (str) — запрос на русском языке"
                ),
                func=_tool_search_web,
                coroutine=_tool_search_web,
            ),
            StructuredTool.from_function(
                name="calculate_metrics",
                description=(
                    "Рассчитать финансовые метрики для оценки эффективности. "
                    "Доступные метрики: sharpe_ratio, sortino_ratio, max_drawdown. "
                    "Параметр: JSON строка {metric_type, returns: [float], risk_free_rate: float}"
                ),
                func=_tool_calculate_metrics,
                coroutine=_tool_calculate_metrics,
            ),
            StructuredTool.from_function(
                name="list_client_portfolios",
                description=(
                    "Найти клиента по имени и получить список его портфелей с ID. "
                    "Используй ВСЕГДА когда пользователь упоминает имя клиента (Артем, Иван и т.д.) "
                    "и хочет посмотреть или проанализировать его портфель. "
                    "После получения ID портфеля вызывай get_portfolio_analytics(portfolio_id). "
                    "Параметр: client_name (str) — имя или часть имени клиента"
                ),
                func=_tool_list_client_portfolios,
                coroutine=_tool_list_client_portfolios,
            ),
        ]

    # ------------------------------------------------------------------ #
    # Graph construction
    # ------------------------------------------------------------------ #

    async def _get_graph(self):
        llm, system_prompt = await self._get_llm()
        tools = self._build_tools(db_session=self._session)
        llm_with_tools = llm.bind_tools(tools)
        tools_node = ToolNode(tools)

        def agent_node(state: AgentState) -> dict:
            response = llm_with_tools.invoke(state["messages"])
            tokens = 0
            if hasattr(response, "usage_metadata") and response.usage_metadata:
                tokens = response.usage_metadata.get("total_tokens", 0)
            return {
                "messages": [response],
                "tokens_used": state.get("tokens_used", 0) + tokens,
            }

        def should_use_tools(state: AgentState) -> str:
            last = state["messages"][-1]
            if hasattr(last, "tool_calls") and last.tool_calls:
                return "tools"
            return "response"

        def response_node(state: AgentState) -> dict:
            # Final answer — just pass through
            return state

        workflow = StateGraph(AgentState)
        workflow.add_node("agent", agent_node)
        workflow.add_node("tools", tools_node)
        workflow.add_node("response", response_node)
        workflow.set_entry_point("agent")
        workflow.add_conditional_edges(
            "agent",
            should_use_tools,
            {"tools": "tools", "response": "response"},
        )
        workflow.add_edge("tools", "agent")
        workflow.add_edge("response", END)

        return workflow.compile()

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def create_session(
        self,
        employee_id: int,
        context_type: str = "general",
        context_id: Optional[int] = None,
        title: Optional[str] = None,
    ) -> AiChatSession:
        session = AiChatSession(
            employee_id=employee_id,
            context_type=context_type,
            context_id=context_id,
            title=title or f"Чат {datetime.now(timezone.utc).strftime('%d.%m.%Y %H:%M')}",
        )
        return await self._session_repo.create(session)

    @staticmethod
    def _friendly_error(exc: Exception) -> str:
        """Convert LLM API exceptions to a user-friendly Russian message."""
        msg = str(exc)
        low = msg.lower()
        if "unsupported_country" in low or "region" in low or "territory" in low or "403" in low:
            return "⚠️ AI-сервис недоступен в вашем регионе. Попробуйте использовать VPN или переключитесь на другого провайдера в настройках администрирования."
        if "401" in low or "authentication" in low or "api_key" in low or "invalid_api_key" in low:
            return "⚠️ Неверный API-ключ. Проверьте настройки AI в разделе администрирования."
        if "429" in low or "rate_limit" in low or "quota" in low:
            return "⚠️ Превышен лимит запросов к AI-сервису. Попробуйте позже."
        if "connection" in low or "timeout" in low or "network" in low:
            return "⚠️ Нет соединения с AI-сервисом. Проверьте Base URL и доступность сервера."
        if "not configured" in low or "no active" in low:
            return "⚠️ AI не настроен. Укажите провайдера и API-ключ в разделе администрирования."
        return f"⚠️ Ошибка AI-сервиса: {exc.__class__.__name__}. Проверьте настройки в разделе администрирования."

    async def send_message(
        self, session_id: int, user_message: str, employee_id: int
    ) -> AiChatMessage:
        chat_session = await self._session_repo.get_by_id(session_id)
        if not chat_session:
            raise NotFoundException(detail=f"AI session {session_id} not found")
        if chat_session.employee_id != employee_id:
            raise ForbiddenException(detail="Access to this session is forbidden")

        # Save user message first so it's always persisted
        user_msg = AiChatMessage(
            session_id=session_id,
            role="user",
            content=user_message,
        )
        await self._message_repo.create(user_msg)

        # Load full message history
        db_messages = await self._message_repo.get_by_session(session_id)

        # Convert to LangChain messages
        lc_messages: list[BaseMessage] = []
        _, system_prompt = await self._get_llm()
        # Inject current date so the agent knows the temporal context
        now = datetime.now(timezone.utc)
        dated_prompt = (
            f"Сегодняшняя дата и время: {now.strftime('%d.%m.%Y %H:%M')} UTC (Москва: {now.strftime('%H:%M')} + 3ч)\n\n"
            + system_prompt
        )
        lc_messages.append(SystemMessage(content=dated_prompt))

        for msg in db_messages:
            if msg.role == "user":
                lc_messages.append(HumanMessage(content=msg.content))
            elif msg.role == "assistant":
                lc_messages.append(AIMessage(content=msg.content))

        # Run agent with error handling
        final_content: str
        tokens_used: int | None = None
        try:
            graph = await self._get_graph()
            initial_state: AgentState = {
                "messages": lc_messages,
                "context_type": chat_session.context_type or "general",
                "context_id": chat_session.context_id,
                "tool_results": {},
                "session_id": session_id,
                "tokens_used": 0,
            }
            result = await graph.ainvoke(initial_state)
            final_content = result["messages"][-1].content
            tokens_used = result.get("tokens_used") or None
        except Exception as exc:
            final_content = self._friendly_error(exc)

        # Save assistant message (success or error)
        assistant_msg = AiChatMessage(
            session_id=session_id,
            role="assistant",
            content=final_content,
            tokens_used=tokens_used,
        )
        saved = await self._message_repo.create(assistant_msg)

        await self._session_repo.update(
            chat_session, {"updated_date": datetime.now(timezone.utc)}
        )

        return saved

    async def stream_message(
        self, session_id: int, user_message: str, employee_id: int
    ) -> AsyncGenerator[str, None]:
        """Run agent and stream SSE events: tool_start, tool_end, message, done."""

        def _sse(payload: dict) -> str:
            return f"data: {json.dumps(payload, ensure_ascii=False, default=str)}\n\n"

        chat_session = await self._session_repo.get_by_id(session_id)
        if not chat_session:
            yield _sse({"type": "error", "message": "Сессия не найдена"})
            yield _sse({"type": "done"})
            return
        if chat_session.employee_id != employee_id:
            yield _sse({"type": "error", "message": "Нет доступа к сессии"})
            yield _sse({"type": "done"})
            return

        # Save user message
        user_msg = AiChatMessage(session_id=session_id, role="user", content=user_message)
        await self._message_repo.create(user_msg)

        # Build LangChain message history
        db_messages = await self._message_repo.get_by_session(session_id)
        _, system_prompt = await self._get_llm()
        now = datetime.now(timezone.utc)
        dated_prompt = (
            f"Сегодняшняя дата и время: {now.strftime('%d.%m.%Y %H:%M')} UTC (Москва: {now.strftime('%H:%M')} + 3ч)\n\n"
            + system_prompt
        )
        lc_messages: list[BaseMessage] = [SystemMessage(content=dated_prompt)]
        for msg in db_messages:
            if msg.role == "user":
                lc_messages.append(HumanMessage(content=msg.content))
            elif msg.role == "assistant":
                lc_messages.append(AIMessage(content=msg.content))

        initial_state: AgentState = {
            "messages": lc_messages,
            "context_type": chat_session.context_type or "general",
            "context_id": chat_session.context_id,
            "tool_results": {},
            "session_id": session_id,
            "tokens_used": 0,
        }

        final_content: str | None = None
        active_tools: set[str] = set()
        total_tokens: int = 0

        try:
            graph = await self._get_graph()
            async for event in graph.astream_events(initial_state, version="v2"):
                etype = event.get("event", "")
                name = event.get("name", "")
                data = event.get("data", {})

                if etype == "on_tool_start" and name in TOOL_LABELS:
                    active_tools.add(name)
                    yield _sse({"type": "tool_start", "tool": name, "label": TOOL_LABELS[name]})

                elif etype == "on_tool_end" and name in TOOL_LABELS:
                    active_tools.discard(name)
                    yield _sse({"type": "tool_end", "tool": name})

                elif etype == "on_chat_model_end":
                    output = data.get("output")
                    if output and hasattr(output, "content"):
                        content = output.content
                        if isinstance(content, str) and content.strip():
                            final_content = content
                        elif isinstance(content, list):
                            parts = [c.get("text", "") for c in content if isinstance(c, dict)]
                            joined = "".join(parts).strip()
                            if joined:
                                final_content = joined
                    if output and hasattr(output, "usage_metadata") and output.usage_metadata:
                        total_tokens += output.usage_metadata.get("total_tokens", 0) or 0

        except Exception as exc:
            final_content = self._friendly_error(exc)

        if not final_content:
            final_content = "Не удалось получить ответ от AI."

        # Save assistant message
        assistant_msg = AiChatMessage(
            session_id=session_id,
            role="assistant",
            content=final_content,
            tokens_used=total_tokens or None,
        )
        saved = await self._message_repo.create(assistant_msg)
        await self._session_repo.update(
            chat_session, {"updated_date": datetime.now(timezone.utc)}
        )

        # Auto-generate title for new sessions (only if title is auto-generated default)
        is_default_title = chat_session.title and chat_session.title.startswith("Чат ")
        was_first_message = len(db_messages) == 1  # only the user message we just saved
        if is_default_title and was_first_message:
            try:
                llm, _ = await self._get_llm()
                title_response = await llm.ainvoke([
                    HumanMessage(content=(
                        f"Придумай очень короткое название (3-6 слов) для чата по первому вопросу пользователя. "
                        f"Вопрос: '{user_message[:300]}'. "
                        f"Отвечай ТОЛЬКО названием, без кавычек, без точки в конце."
                    ))
                ])
                new_title = title_response.content.strip().strip('"\'').strip()[:80]
                if new_title:
                    await self._session_repo.update(chat_session, {"title": new_title})
                    yield _sse({"type": "title_update", "title": new_title})
            except Exception:
                pass  # title generation is non-critical

        yield _sse({
            "type": "message",
            "id": saved.id,
            "content": final_content,
            "created_date": saved.created_date.isoformat(),
            "tokens_used": total_tokens or None,
        })
        yield _sse({"type": "done"})

    async def quick_analyze(
        self,
        prompt: str,
        context_type: str = "general",
        context_id: Optional[int] = None,
    ) -> tuple[str, Optional[int]]:
        """Run a one-shot analysis without saving to DB."""
        llm, system_prompt = await self._get_llm()
        tools = self._build_tools(db_session=self._session)
        llm_with_tools = llm.bind_tools(tools)
        tools_node = ToolNode(tools)

        def agent_node(state: AgentState) -> dict:
            resp = llm_with_tools.invoke(state["messages"])
            return {"messages": [resp]}

        def should_use_tools(state: AgentState) -> str:
            last = state["messages"][-1]
            if hasattr(last, "tool_calls") and last.tool_calls:
                return "tools"
            return "response"

        workflow = StateGraph(AgentState)
        workflow.add_node("agent", agent_node)
        workflow.add_node("tools", tools_node)
        workflow.add_node("response", lambda s: s)
        workflow.set_entry_point("agent")
        workflow.add_conditional_edges(
            "agent", should_use_tools, {"tools": "tools", "response": "response"}
        )
        workflow.add_edge("tools", "agent")
        workflow.add_edge("response", END)
        graph = workflow.compile()

        state: AgentState = {
            "messages": [SystemMessage(content=system_prompt), HumanMessage(content=prompt)],
            "context_type": context_type,
            "context_id": context_id,
            "tool_results": {},
            "session_id": 0,
            "tokens_used": 0,
        }
        try:
            result = await graph.ainvoke(state)
            content = result["messages"][-1].content
            tokens = result.get("tokens_used") or None
        except Exception as exc:
            content = self._friendly_error(exc)
            tokens = None
        return content, tokens
