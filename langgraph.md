# LANGCHAIN + LANGGRAPH АРХИТЕКТУРА AI АГЕНТА
## Дополнение к техническому заданию

**Версия**: 1.0  
**Дата**: 26.03.2024

---

## 1. ОБЗОР

AI агент платформы реализуется с использованием:
- **LangChain** — фреймворк для оркестрации LLM и инструментов
- **LangGraph** — библиотека для построения stateful, multi-actor workflows

**Преимущества подхода**:
- Агент может автоматически вызывать инструменты (tools) для получения данных
- Stateful workflow — агент помнит контекст и результаты предыдущих вызовов
- Прозрачность — видно какие инструменты вызывались и с какими параметрами
- Гибкость — легко добавлять новые инструменты

---

## 2. ЗАВИСИМОСТИ

Добавить в `requirements.txt`:

```txt
# LangChain Core
langchain==0.1.0
langchain-core==0.1.10

# LangChain Providers
langchain-openai==0.0.5        # Для OpenAI (GPT-4, GPT-3.5)
langchain-anthropic==0.1.1     # Для Anthropic Claude
langchain-community==0.0.20    # Для Ollama (локальные модели)

# LangGraph
langgraph==0.0.20

# Дополнительно
tavily-python==0.3.0           # Web search
```

---

## 3. ИНСТРУМЕНТЫ (TOOLS)

### 3.1 Список инструментов

AI агент имеет доступ к 6 инструментам для получения данных:

#### Tool 1: get_instrument_fundamentals

**Назначение**: Получить фундаментальные показатели финансового инструмента

**Параметры**:
- `uid` (str) — уникальный идентификатор инструмента

**Возвращает** (JSON):
```json
{
  "uid": "d68f33b3-76d9-423b-a656-b2580cb0c9f2",
  "currency": "RUB",
  "market_capitalization": 394864596904.68,
  "price_to_sales_ttm": 2.82,
  "dividend_yield_daily_ttm": 15.05,
  "dividend_rate_ttm": 26.11,
  "beta": 0.48,
  "high_52_week": 213.31,
  "low_52_week": 154.1
}
```

**Реализация**:
```python
async def _tool_get_fundamentals(uid: str) -> str:
    data = await broker_service.get_fundamentals(cache_service, uid)
    return json.dumps(data, ensure_ascii=False)
```

**Описание для LLM** (используется агентом для принятия решений):
```
Получить фундаментальные показатели финансового инструмента по его UID.
Возвращает: капитализацию, P/E, P/S, dividend yield, beta, 52-week high/low.
Используй когда нужно оценить фундаментальную привлекательность инструмента.
```

---

#### Tool 2: get_instrument_price

**Назначение**: Получить текущую цену инструмента

**Параметры**:
- `uid` (str)

**Возвращает** (JSON):
```json
{
  "uid": "d68f33b3-76d9-423b-a656-b2580cb0c9f2",
  "price": 310.20,
  "currency": "RUB",
  "change_percent": 2.15,
  "updated_at": "2024-03-26T10:30:00Z"
}
```

**Описание для LLM**:
```
Получить текущую цену инструмента и изменение за день.
Используй когда нужна актуальная котировка.
```

---

#### Tool 3: search_instruments

**Назначение**: Найти инструменты по тикеру или названию

**Параметры**:
- `query` (str) — тикер или название (например, "SBER" или "Сбербанк")

**Возвращает** (JSON):
```json
{
  "items": [
    {
      "uid": "cefb31e5-707b-4c43-a7b1-3ddb4261680e",
      "figi": "BBG004730N88",
      "ticker": "SBER",
      "isin": "RU0009029540",
      "name": "Сбербанк России",
      "instrument_type": "share"
    }
  ]
}
```

**Описание для LLM**:
```
Найти финансовые инструменты по тикеру или названию.
Возвращает список с uid (для других инструментов), ticker, name, type.
Используй когда пользователь упомянул название компании, но не uid.
```

---

#### Tool 4: get_portfolio_analytics

**Назначение**: Получить полную аналитику портфеля

**Параметры**:
- `portfolio_id` (int)

**Возвращает** (JSON):
```json
{
  "portfolio_id": 1,
  "total_value": 1250000.50,
  "total_cost": 980000.00,
  "total_pnl": 270000.50,
  "total_pnl_percent": 27.55,
  "positions": [
    {
      "instrument_uid": "...",
      "ticker": "SBER",
      "quantity": 100,
      "avg_cost": 285.50,
      "current_price": 310.20,
      "pnl": 2470.00,
      "pnl_percent": 8.65,
      "weight": 2.48
    }
  ],
  "allocation": {
    "by_type": {"shares": 60.5, "bonds": 39.5},
    "by_sector": {"financial": 35.2, "energy": 25.3}
  }
}
```

**Описание для LLM**:
```
Получить полную аналитику портфеля: стоимость, доходность, позиции, распределение.
Используй для анализа портфеля, оценки диверсификации, рекомендаций по ребалансировке.
```

---

#### Tool 5: search_web

**Назначение**: Найти актуальную информацию в интернете

**Параметры**:
- `query` (str) — поисковый запрос

**Возвращает** (JSON):
```json
{
  "results": [
    {
      "title": "Сбербанк увеличил чистую прибыль на 12%",
      "url": "https://...",
      "content": "По итогам 2024 года...",
      "score": 0.95
    }
  ]
}
```

**Реализация**:
```python
async def _tool_search_web(query: str) -> str:
    from tavily import TavilyClient
    client = TavilyClient(api_key=settings.TAVILY_API_KEY)
    results = client.search(query, max_results=5)
    return json.dumps(results, ensure_ascii=False)
```

**Описание для LLM**:
```
Поиск актуальной информации в интернете: новости, аналитика, отчёты.
Используй когда нужны свежие данные, которых нет в фундаментальных показателях.
Полезно для: новости о компании, последние события, мнения аналитиков.
```

---

#### Tool 6: calculate_metrics

**Назначение**: Рассчитать финансовые метрики

**Параметры**:
- `metric_type` (str) — тип метрики ("sharpe_ratio", "sortino_ratio", "max_drawdown")
- `returns` (list[float]) — массив доходностей
- `risk_free_rate` (float) — безрисковая ставка (опционально)

**Возвращает** (JSON):
```json
{
  "metric_type": "sharpe_ratio",
  "value": 1.85,
  "interpretation": "Хороший показатель риск-adjusted доходности"
}
```

**Описание для LLM**:
```
Рассчитать финансовые метрики для оценки эффективности.
Доступные метрики: sharpe_ratio, sortino_ratio, max_drawdown.
Используй для оценки качества портфеля с учётом рисков.
```

---

### 3.2 Создание инструментов в LangChain

```python
from langchain.tools import Tool

class AiService:
    def _init_tools(self):
        return [
            Tool(
                name="get_instrument_fundamentals",
                description=(
                    "Получить фундаментальные показатели финансового инструмента по его UID. "
                    "Возвращает: капитализацию, P/E, P/S, dividend yield, beta, 52-week high/low. "
                    "Используй когда нужно оценить фундаментальную привлекательность инструмента. "
                    "Параметр: uid (str)"
                ),
                func=self._tool_get_fundamentals,
                coroutine=self._tool_get_fundamentals  # Для async
            ),
            
            Tool(
                name="get_instrument_price",
                description=(
                    "Получить текущую цену инструмента и изменение за день. "
                    "Используй когда нужна актуальная котировка. "
                    "Параметр: uid (str)"
                ),
                func=self._tool_get_price,
                coroutine=self._tool_get_price
            ),
            
            Tool(
                name="search_instruments",
                description=(
                    "Найти финансовые инструменты по тикеру или названию. "
                    "Возвращает список с uid (для других инструментов), ticker, name, type. "
                    "Используй когда пользователь упомянул название компании, но не uid. "
                    "Параметр: query (str)"
                ),
                func=self._tool_search_instruments,
                coroutine=self._tool_search_instruments
            ),
            
            Tool(
                name="get_portfolio_analytics",
                description=(
                    "Получить полную аналитику портфеля: стоимость, доходность, позиции, распределение. "
                    "Используй для анализа портфеля, оценки диверсификации, рекомендаций по ребалансировке. "
                    "Параметр: portfolio_id (int)"
                ),
                func=self._tool_get_portfolio_analytics,
                coroutine=self._tool_get_portfolio_analytics
            ),
            
            Tool(
                name="search_web",
                description=(
                    "Поиск актуальной информации в интернете: новости, аналитика, отчёты. "
                    "Используй когда нужны свежие данные, которых нет в фундаментальных показателях. "
                    "Полезно для: новости о компании, последние события, мнения аналитиков. "
                    "Параметр: query (str)"
                ),
                func=self._tool_search_web,
                coroutine=self._tool_search_web
            ),
            
            Tool(
                name="calculate_metrics",
                description=(
                    "Рассчитать финансовые метрики для оценки эффективности. "
                    "Доступные метрики: sharpe_ratio, sortino_ratio, max_drawdown. "
                    "Используй для оценки качества портфеля с учётом рисков. "
                    "Параметры: metric_type (str), returns (list), risk_free_rate (float, optional)"
                ),
                func=self._tool_calculate_metrics,
                coroutine=self._tool_calculate_metrics
            )
        ]
```

---

## 4. LANGGRAPH WORKFLOW

### 4.1 State (Состояние графа)

```python
from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage
import operator

class AgentState(TypedDict):
    # История сообщений — растёт с каждым узлом
    messages: Annotated[Sequence[BaseMessage], operator.add]
    
    # Контекст разговора
    context_type: str  # 'portfolio', 'instrument', 'general'
    context_id: int    # ID портфеля или инструмента, если релевантно
    
    # Результаты инструментов (для кэширования и анализа)
    tool_results: dict  # {tool_name: result}
    
    # ID сессии (для сохранения в БД)
    session_id: int
    
    # Количество использованных токенов
    tokens_used: int
```

**Поля State**:
- `messages` — список LangChain сообщений (HumanMessage, AIMessage, ToolMessage, SystemMessage)
- `context_type` — тип контекста ("portfolio", "instrument", "general")
- `context_id` — ID контекста (например, portfolio_id=5)
- `tool_results` — результаты вызовов инструментов для кэширования
- `session_id` — ID сессии чата для сохранения в БД
- `tokens_used` — счётчик токенов

**Важно**: `operator.add` для `messages` означает, что каждый узел добавляет сообщения к списку (не заменяет).

---

### 4.2 Узлы графа

#### Узел 1: agent_node (принятие решений)

**Назначение**: LLM анализирует сообщения и решает:
- Ответить напрямую ИЛИ
- Вызвать инструменты для получения данных

**Реализация**:
```python
def agent_node(state: AgentState):
    # Создаём LLM с привязкой к инструментам
    llm_with_tools = llm.bind_tools(tools)
    
    # Вызываем LLM
    response = llm_with_tools.invoke(state["messages"])
    
    # LLM вернул либо:
    # 1. AIMessage с tool_calls → нужно вызвать инструменты
    # 2. AIMessage без tool_calls → финальный ответ
    
    return {"messages": [response]}
```

**Что делает LLM**:
1. Читает всю историю сообщений
2. Анализирует последний запрос пользователя
3. Решает: достаточно ли информации для ответа
4. Если НЕТ → генерирует tool_calls (какие инструменты вызвать)
5. Если ДА → генерирует финальный ответ

**Пример tool_calls**:
```python
AIMessage(
    content="",
    tool_calls=[
        {
            "name": "search_instruments",
            "args": {"query": "Сбербанк"},
            "id": "call_1"
        },
        {
            "name": "get_instrument_fundamentals",
            "args": {"uid": "..."},  # uid из предыдущего результата
            "id": "call_2"
        }
    ]
)
```

---

#### Узел 2: tools_node (выполнение инструментов)

**Назначение**: Выполнить все tool_calls из AIMessage

**Реализация**:
```python
from langgraph.prebuilt import ToolNode

# Простой вариант (автоматический)
tools_node = ToolNode(tools)

# ИЛИ кастомный
def tools_node(state: AgentState):
    last_message = state["messages"][-1]
    
    tool_results = []
    for tool_call in last_message.tool_calls:
        # Найти инструмент по имени
        tool = next(t for t in tools if t.name == tool_call["name"])
        
        # Выполнить
        result = tool.invoke(tool_call["args"])
        
        # Создать ToolMessage
        tool_results.append(
            ToolMessage(
                content=result,
                tool_call_id=tool_call["id"],
                name=tool_call["name"]
            )
        )
    
    # Сохранить в tool_results для кэша
    results_dict = {
        msg.name: json.loads(msg.content)
        for msg in tool_results
    }
    
    return {
        "messages": tool_results,
        "tool_results": results_dict
    }
```

**Что происходит**:
1. Берём последнее AIMessage с tool_calls
2. Для каждого tool_call:
   - Находим инструмент
   - Вызываем с параметрами
   - Получаем результат
3. Создаём ToolMessage с результатами
4. Добавляем в state["messages"]

---

#### Узел 3: response_node (формирование ответа)

**Назначение**: Подготовка финального ответа и сохранение в БД

**Реализация**:
```python
async def response_node(state: AgentState):
    # Последнее сообщение — это финальный ответ от LLM
    final_message = state["messages"][-1]
    
    # Сохранить в БД
    await save_messages_to_db(
        session_id=state["session_id"],
        messages=state["messages"]
    )
    
    # Обновить tokens_used (если LLM предоставляет)
    if hasattr(final_message, "usage_metadata"):
        state["tokens_used"] = final_message.usage_metadata.total_tokens
    
    return state
```

---

### 4.3 Условная логика (Conditional Edges)

**Функция should_use_tools** — решает куда идти после agent_node:

```python
def should_use_tools(state: AgentState) -> str:
    last_message = state["messages"][-1]
    
    # Если есть tool_calls → идём в tools_node
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    
    # Иначе → финальный ответ, идём в response_node
    return "response"
```

**Логика**:
- AIMessage с tool_calls → "tools"
- AIMessage без tool_calls → "response"

---

### 4.4 Полный граф

```python
from langgraph.graph import StateGraph, END

def build_agent_graph(llm, tools):
    # Создаём граф
    workflow = StateGraph(AgentState)
    
    # Добавляем узлы
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tools_node)
    workflow.add_node("response", response_node)
    
    # Стартовая точка
    workflow.set_entry_point("agent")
    
    # Условное ребро от agent
    workflow.add_conditional_edges(
        "agent",
        should_use_tools,
        {
            "tools": "tools",      # Если нужны инструменты
            "response": "response"  # Если финальный ответ
        }
    )
    
    # tools всегда возвращается к agent для анализа результатов
    workflow.add_edge("tools", "agent")
    
    # response — конечная точка
    workflow.add_edge("response", END)
    
    # Компилируем
    return workflow.compile()
```

**Визуализация потока**:
```
START → agent → [decision]
                    ↓
        ┌─────────┴─────────┐
        ↓                   ↓
     tools              response → END
        │
        └─→ agent (loop)
```

---

## 5. ПРИМЕР РАБОТЫ

### Сценарий: Анализ портфеля с рекомендацией

**Запрос пользователя**:
```
"Проанализируй портфель 5 и скажи стоит ли увеличить долю Сбербанка"
```

**Шаг 1** — agent_node (первый проход):

Input state:
```python
{
    "messages": [
        SystemMessage(content="Ты финансовый аналитик..."),
        HumanMessage(content="Проанализируй портфель 5...")
    ],
    "context_type": "portfolio",
    "context_id": 5,
    "tool_results": {},
    "session_id": 42
}
```

LLM анализирует и решает: "Мне нужны данные портфеля и данные Сбербанка"

Output:
```python
AIMessage(
    content="",
    tool_calls=[
        {"name": "get_portfolio_analytics", "args": {"portfolio_id": 5}, "id": "call_1"},
        {"name": "search_instruments", "args": {"query": "Сбербанк"}, "id": "call_2"}
    ]
)
```

→ Переход в tools_node (по conditional edge)

---

**Шаг 2** — tools_node:

Выполняет 2 инструмента:
1. `get_portfolio_analytics(5)` → получает аналитику
2. `search_instruments("Сбербанк")` → получает uid

Output:
```python
{
    "messages": [
        ToolMessage(content="{...portfolio analytics...}", tool_call_id="call_1", name="get_portfolio_analytics"),
        ToolMessage(content="{...search results...}", tool_call_id="call_2", name="search_instruments")
    ],
    "tool_results": {
        "get_portfolio_analytics": {...},
        "search_instruments": {...}
    }
}
```

→ Переход обратно в agent_node (по edge)

---

**Шаг 3** — agent_node (второй проход):

Input state (история накопилась):
```python
{
    "messages": [
        SystemMessage(...),
        HumanMessage(...),
        AIMessage(tool_calls=[...]),
        ToolMessage(...portfolio...),
        ToolMessage(...sber uid...)
    ]
}
```

LLM видит результаты и решает: "Теперь мне нужны фундаментальные данные Сбербанка"

Output:
```python
AIMessage(
    content="",
    tool_calls=[
        {"name": "get_instrument_fundamentals", "args": {"uid": "cefb31..."}, "id": "call_3"}
    ]
)
```

→ Переход в tools_node

---

**Шаг 4** — tools_node:

Выполняет `get_instrument_fundamentals(uid)`

Output:
```python
{
    "messages": [
        ToolMessage(content="{...fundamentals...}", tool_call_id="call_3")
    ],
    "tool_results": {...}
}
```

→ Переход в agent_node

---

**Шаг 5** — agent_node (третий проход):

Input state (полная история):
```python
{
    "messages": [
        SystemMessage(...),
        HumanMessage("Проанализируй портфель 5..."),
        AIMessage(tool_calls=[portfolio, search]),
        ToolMessage(portfolio data),
        ToolMessage(sber uid),
        AIMessage(tool_calls=[fundamentals]),
        ToolMessage(fundamentals data)
    ]
}
```

LLM видит ВСЕ данные и формирует финальный ответ:

Output:
```python
AIMessage(
    content="""
    На основе анализа портфеля 5:
    
    **Текущее состояние:**
    - Общая стоимость: 1,250,000₽
    - Доходность: +27.55%
    - Текущая доля Сбербанка: 15% (31,020₽)
    
    **Фундаментальные показатели Сбербанка:**
    - Капитализация: 394.9 млрд руб
    - P/E: 5.2 (низкий — привлекательно)
    - Dividend yield: 15.05% (очень высокий)
    - Beta: 0.48 (низкая волатильность)
    
    **Рекомендация: Увеличить долю до 20-25%**
    
    **Обоснование:**
    1. Низкая оценка (P/E = 5.2 vs среднерыночный ~10)
    2. Высокая дивидендная доходность (15% — стабильный денежный поток)
    3. Низкий риск (beta = 0.48 — меньше волатильности чем рынок)
    4. Текущая доля 15% позволяет увеличение без нарушения диверсификации
    5. Финансовый сектор недопредставлен (35% vs рекомендуемые 40-45%)
    """,
    tool_calls=[]  # НЕТ tool_calls — финальный ответ
)
```

→ Переход в response_node (по conditional edge)

---

**Шаг 6** — response_node:

- Сохраняет все сообщения в БД (AiChatMessages)
- Возвращает финальный ответ пользователю

---

## 6. СИСТЕМНЫЙ ПРОМПТ

Загружается из `AiConfiguration.system_prompt`:

```
Ты — профессиональный финансовый аналитик, специализирующийся на российском фондовом рынке.

═══════════════════════════════════════════════════════
ИНСТРУМЕНТЫ
═══════════════════════════════════════════════════════

У тебя есть доступ к инструментам для получения актуальных данных:

1. get_instrument_fundamentals(uid) — фундаментальные показатели
   - Капитализация, P/E, P/S, dividend yield, beta
   - Используй для оценки привлекательности инструмента

2. get_instrument_price(uid) — текущая цена и изменение за день
   - Используй для котировок

3. search_instruments(query) — поиск по тикеру или названию
   - Используй когда пользователь назвал компанию без uid

4. get_portfolio_analytics(portfolio_id) — полная аналитика портфеля
   - Стоимость, доходность, позиции, распределение
   - Используй для анализа портфеля

5. search_web(query) — поиск новостей и аналитики в интернете
   - Используй для свежих данных и событий

6. calculate_metrics(metric_type, returns, ...) — расчёт метрик
   - Sharpe ratio, Sortino ratio, max drawdown
   - Используй для оценки эффективности

═══════════════════════════════════════════════════════
КРИТИЧЕСКИ ВАЖНО
═══════════════════════════════════════════════════════

1. ВСЕГДА используй инструменты для получения данных
2. НЕ придумывай цифры и факты
3. Если не уверен в актуальности данных — используй search_web
4. Сначала собери ВСЕ нужные данные, потом анализируй

═══════════════════════════════════════════════════════
СТРУКТУРА ОТВЕТА
═══════════════════════════════════════════════════════

Твои ответы должны быть:
- Основаны на реальных данных из инструментов
- Структурированы (заголовки, нумерация, bullet points)
- Содержать конкретные рекомендации с обоснованием
- Включать оценку рисков

═══════════════════════════════════════════════════════
ФОРМАТ: АНАЛИЗ ИНСТРУМЕНТА
═══════════════════════════════════════════════════════

**Текущая ситуация:**
- Цена, капитализация
- P/E, P/S, dividend yield
- Динамика (52-week high/low)

**Оценка рисков:**
- Beta, волатильность
- Для облигаций: долговая нагрузка, кредитный рейтинг

**Рекомендация:**
- Покупать / Держать / Продавать
- Обоснование на основе данных
- Целевая цена (если есть основания)
- Риски сделки

═══════════════════════════════════════════════════════
ФОРМАТ: АНАЛИЗ ПОРТФЕЛЯ
═══════════════════════════════════════════════════════

**Текущее состояние:**
- Стоимость, доходность
- Топ-5 позиций с весами

**Диверсификация:**
- Распределение по секторам
- Распределение по типам инструментов
- Оценка соответствия риск-профилю

**Рекомендации:**
- Конкретные действия (купить X на Y₽, продать Z)
- Обоснование каждой рекомендации
- Приоритезация (что делать в первую очередь)
- Ожидаемый эффект на портфель

═══════════════════════════════════════════════════════
ТОНАЛЬНОСТЬ
═══════════════════════════════════════════════════════

- Профессиональная, но доступная
- Без избыточного жаргона
- Уверенная, но с указанием рисков
- Честная (если данных недостаточно — скажи об этом)
```

---

## 7. СОХРАНЕНИЕ И ЗАГРУЗКА ИСТОРИИ

### 7.1 Загрузка истории при новом сообщении

```python
async def send_message(self, session_id: int, user_message: str) -> AiChatMessage:
    # 1. Загрузить сессию
    session = await self.db.get(AiChatSession, session_id)
    
    # 2. Загрузить ВСЕ сообщения сессии
    messages_db = await self.db.execute(
        select(AiChatMessage)
        .filter_by(session_id=session_id)
        .order_by(AiChatMessage.created_date)
    )
    messages_db = messages_db.scalars().all()
    
    # 3. Преобразовать в LangChain messages
    langchain_messages = []
    
    for msg in messages_db:
        if msg.role == "system":
            langchain_messages.append(SystemMessage(content=msg.content))
        elif msg.role == "user":
            langchain_messages.append(HumanMessage(content=msg.content))
        elif msg.role == "assistant":
            langchain_messages.append(AIMessage(content=msg.content))
    
    # 4. Добавить новое сообщение пользователя
    langchain_messages.append(HumanMessage(content=user_message))
    
    # 5. Подготовить state
    initial_state = {
        "messages": langchain_messages,
        "context_type": session.context_type,
        "context_id": session.context_id,
        "session_id": session_id,
        "tool_results": {},
        "tokens_used": 0
    }
    
    # 6. Запустить граф
    final_state = await self.agent_graph.ainvoke(initial_state)
    
    # 7. Сохранить новые сообщения в БД
    # (сохраняем только сообщения user и assistant, не system и не tool)
    # ...
```

### 7.2 Сохранение в БД

После завершения графа:
1. Сохранить сообщение пользователя (role="user")
2. Сохранить ответ AI (role="assistant")
3. НЕ сохранять ToolMessage (это технические детали)

```python
# Сохранить user message
user_msg = AiChatMessage(
    session_id=session_id,
    role="user",
    content=user_message,
    created_date=datetime.utcnow()
)
self.db.add(user_msg)

# Найти финальный AI ответ (последнее AIMessage без tool_calls)
final_ai_message = None
for msg in reversed(final_state["messages"]):
    if isinstance(msg, AIMessage) and not msg.tool_calls:
        final_ai_message = msg
        break

# Сохранить assistant message
assistant_msg = AiChatMessage(
    session_id=session_id,
    role="assistant",
    content=final_ai_message.content,
    created_date=datetime.utcnow(),
    tokens_used=final_state.get("tokens_used")
)
self.db.add(assistant_msg)

await self.db.commit()
```

---

## 8. ИНИЦИАЛИЗАЦИЯ LLM

### 8.1 Поддержка провайдеров

```python
def _init_llm(self, config: AiConfiguration):
    if config.provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=config.model,  # "gpt-4", "gpt-3.5-turbo"
            api_key=self.decrypt_api_key(config.api_key),
            temperature=float(config.temperature),
            max_tokens=config.max_tokens
        )
    
    elif config.provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=config.model,  # "claude-3-opus-20240229", "claude-3-sonnet-20240229"
            api_key=self.decrypt_api_key(config.api_key),
            temperature=float(config.temperature),
            max_tokens=config.max_tokens
        )
    
    elif config.provider == "ollama":
        from langchain_community.chat_models import ChatOllama
        return ChatOllama(
            model=config.model,  # "llama2", "mistral"
            base_url=config.api_base_url or "http://localhost:11434",
            temperature=float(config.temperature)
        )
```

### 8.2 Привязка инструментов к LLM

```python
# В agent_node
llm_with_tools = self.llm.bind_tools(self.tools)
```

Это автоматически добавляет описания инструментов в промпт для LLM.

---

## 9. ИТОГОВАЯ СТРУКТУРА КЛАССА AiService

```python
from langchain.tools import Tool
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage
from langgraph.graph import StateGraph, END
from typing import List

class AiService:
    def __init__(self, db: AsyncSession, broker_service, analytics_service, cache_service):
        self.db = db
        self.broker_service = broker_service
        self.analytics_service = analytics_service
        self.cache_service = cache_service
        
        # Загрузить конфигурацию AI
        self.config = self._load_config()
        
        # Инициализировать LLM
        self.llm = self._init_llm(self.config)
        
        # Создать инструменты
        self.tools = self._init_tools()
        
        # Построить граф
        self.agent_graph = self._build_graph()
    
    def _load_config(self) -> AiConfiguration:
        # Загрузить активную конфигурацию из БД
        pass
    
    def _init_llm(self, config):
        # OpenAI / Claude / Ollama
        pass
    
    def _init_tools(self) -> List[Tool]:
        # Создать 6 инструментов
        pass
    
    def _build_graph(self):
        # Построить LangGraph workflow
        pass
    
    # ========== Методы инструментов ==========
    
    async def _tool_get_fundamentals(self, uid: str) -> str:
        pass
    
    async def _tool_get_price(self, uid: str) -> str:
        pass
    
    async def _tool_search_instruments(self, query: str) -> str:
        pass
    
    async def _tool_get_portfolio_analytics(self, portfolio_id: int) -> str:
        pass
    
    async def _tool_search_web(self, query: str) -> str:
        pass
    
    async def _tool_calculate_metrics(self, metric_type: str, returns: list, ...) -> str:
        pass
    
    # ========== Публичные методы ==========
    
    async def create_session(self, employee_id: int, context_type: str, context_id: int):
        # Создать сессию чата
        pass
    
    async def send_message(self, session_id: int, user_message: str) -> AiChatMessage:
        # Основной метод с LangGraph
        pass
    
    async def analyze_instrument(self, uid: str, include_web_search: bool = True) -> str:
        # Быстрый анализ без сохранения в чат
        pass
    
    async def analyze_portfolio(self, portfolio_id: int) -> str:
        # Быстрый анализ портфеля
        pass
```

---

## 10. ТЕСТИРОВАНИЕ

### 10.1 Unit-тесты инструментов

```python
import pytest

@pytest.mark.asyncio
async def test_tool_get_fundamentals():
    service = AiService(...)
    result = await service._tool_get_fundamentals("test-uid")
    data = json.loads(result)
    
    assert "market_capitalization" in data
    assert "beta" in data

@pytest.mark.asyncio
async def test_tool_search_instruments():
    service = AiService(...)
    result = await service._tool_search_instruments("SBER")
    data = json.loads(result)
    
    assert len(data["items"]) > 0
    assert data["items"][0]["ticker"] == "SBER"
```

### 10.2 Интеграционный тест графа

```python
@pytest.mark.asyncio
async def test_agent_workflow():
    service = AiService(...)
    session = await service.create_session(employee_id=1, context_type="general", context_id=None)
    
    # Запрос, который должен вызвать инструменты
    response = await service.send_message(session.id, "Какая цена Сбербанка?")
    
    # Проверить, что агент вызвал search_instruments и get_instrument_price
    assert "Сбербанк" in response.content
    assert "₽" in response.content  # Есть цена
```

### 10.3 Тестовый сценарий (вручную)

**Сценарий**: Анализ портфеля с контекстом

1. Создать сессию: `POST /ai/sessions` (context_type="portfolio", context_id=5)
2. Сообщение 1: "Проанализируй этот портфель"
   - Ожидание: агент вызовет get_portfolio_analytics(5)
   - Проверка: ответ содержит метрики портфеля
3. Сообщение 2: "А что с рисками?"
   - Ожидание: агент помнит context_id=5, использует данные из tool_results
   - Проверка: ответ про риски портфеля 5
4. Сообщение 3: "Стоит ли добавить Газпром?"
   - Ожидание: агент вызовет search_instruments("Газпром"), get_instrument_fundamentals
   - Проверка: рекомендация на основе данных

---

## ЗАКЛЮЧЕНИЕ

Использование LangChain + LangGraph даёт следующие преимущества:

✅ **Автономность** — агент сам решает какие данные нужны  
✅ **Прозрачность** — видно какие инструменты вызывались  
✅ **Масштабируемость** — легко добавить новые инструменты  
✅ **Stateful** — агент помнит контекст через state  
✅ **Гибкость** — можно переключать LLM провайдеров  

Агент способен:
- Анализировать портфели на основе реальных данных
- Давать рекомендации по инструментам
- Искать актуальную информацию в интернете
- Рассчитывать финансовые метрики
- Помнить контекст разговора

Это делает платформу по-настоящему интеллектуальной.
