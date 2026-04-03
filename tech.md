# ТЕХНИЧЕСКОЕ ЗАДАНИЕ ДЛЯ РАЗРАБОТКИ
## Аналитическая платформа управления инвестиционными портфелями с AI-ассистентом

**Версия**: 1.0  
**Дата**: 26.03.2024  
**Для**: Нейросетевой разработки кода

---

## 1. ОБЩАЯ ИНФОРМАЦИЯ

### 1.1 Назначение документа
Данное техническое задание содержит полное описание требований к разработке веб-платформы для управления инвестиционными портфелями. Документ предназначен для автоматической генерации кода нейросетью.

### 1.2 Цель проекта
Создать полнофункциональную аналитическую платформу, имитирующую интерфейс брокера, с реальными рыночными данными через API и глубокой интеграцией AI-аналитики.

### 1.3 Ключевые особенности
- Клиенты и их портфели **НЕ реальные** (тестовые данные)
- Финансовые инструменты и их данные **РЕАЛЬНЫЕ** (через API брокера)
- AI-ассистент интегрирован **глубоко** во все процессы
- Всё кэшируется в Redis (TTL 5 минут)
- **БЕЗ истории транзакций** - только текущее состояние портфелей

### 1.4 Технологический стек

**Frontend**:
- React 18+ с TypeScript
- React Router 6+ (SPA)
- Zustand (глобальное состояние)
- TanStack Query / React Query (серверное состояние)
- Recharts или Chart.js (визуализация)
- Axios (HTTP клиент)

**Backend**:
- Python 3.11+
- FastAPI
- SQLAlchemy 2.0 (async)
- Pydantic v2
- Redis (через redis-py)
- PyODBC (для MSSQL)
- **LangChain + LangGraph** (AI агент с инструментами)

**Инфраструктура**:
- Microsoft SQL Server 2022
- Redis 7+
- Docker + Docker Compose

**Внешние API**:
- **Tinkoff Invest API** через официальный Python SDK (`tinkoff-investments`) - рыночные данные
- OpenAI / Anthropic Claude / Ollama - AI
- Tavily API - веб-поиск для AI

**Управление пакетами Python**:
- **UV** (современный менеджер пакетов Python) - **ОБЯЗАТЕЛЬНО**
- НЕ использовать pip напрямую
- Все зависимости управляются через `pyproject.toml` и `uv.lock`

---

## 2. СТРАТЕГИЯ ХРАНЕНИЯ ДАННЫХ

### 2.1 Что хранится в MSSQL (постоянно)

**Статичные данные**:
1. **Клиенты** - тестовые данные (ФИО, контакты, дата создания)
2. **Сотрудники** - пользователи системы (логин, пароль-хеш, роль)
3. **Портфели** - принадлежность клиенту, риск-профиль, название
4. **Позиции портфелей** - инструмент, количество, средняя цена покупки
5. **Финансовые инструменты** - ТОЛЬКО идентификаторы (uid, figi, isin, ticker, name, type)
6. **Эмитенты** - базовая информация о компаниях
7. **История чатов с AI** - полный контекст всех сессий и сообщений
8. **Настройки системы** - конфигурация, включая AI провайдер и промпты
9. **Справочники** - типы инструментов, риск-профили, и т.д.

**ВАЖНО**: Никаких динамических данных (цены, фундаментальные показатели, капитализация) в MSSQL НЕ хранится.

**КРИТИЧНО**: История транзакций (покупки/продажи) **НЕ хранится**. Портфель содержит только текущие позиции.

### 2.2 Что кэшируется в Redis (временно, TTL)

**Ключи и структура кэша**:

```
# Фундаментальные данные инструмента
Key: instrument:{uid}:fundamentals
Value: JSON {market_cap, p/s, dividend_yield, beta, ...}
TTL: 300 секунд (5 минут)

# Текущая цена инструмента
Key: instrument:{uid}:price
Value: JSON {price, currency, change_percent, timestamp}
TTL: 300 секунд (5 минут)

# Результаты поиска инструментов
Key: search:instruments:{query_hash}
Value: JSON [{uid, ticker, name, type}, ...]
TTL: 1800 секунд (30 минут)

# Аналитика портфеля (рассчитанная)
Key: portfolio:{portfolio_id}:analytics
Value: JSON {total_value, pnl, positions_analytics, allocation}
TTL: 600 секунд (10 минут)

# Контекст AI сессии (для быстрого доступа)
Key: ai:session:{session_id}:context
Value: JSON {messages: [...], context_type, context_id}
TTL: 3600 секунд (1 час)
```

**Правила инвалидации кэша**:
- При изменении позиций портфеля → удалить `portfolio:{id}:analytics`
- При ручном обновлении данных → удалить `instrument:{uid}:*`
- При изменении настроек AI → удалить `ai:*`

---

## 3. СХЕМА БАЗЫ ДАННЫХ

### 3.1 Основные таблицы (уже существуют)

Используется существующая схема из файлов 01_create_tables.sql, 02_create_foreign_keys.sql, 03_insert_data.sql со следующими модификациями:

### 3.2 Модификации существующих таблиц

```sql
-- Employees: добавить флаг активности
ALTER TABLE Employees ADD is_active BIT NOT NULL DEFAULT 1;

-- FinancialInstruments: добавить поля из API брокера
ALTER TABLE FinancialInstruments ADD uid NVARCHAR(50) NULL UNIQUE;
ALTER TABLE FinancialInstruments ADD ticker NVARCHAR(30) NULL;
ALTER TABLE FinancialInstruments ADD name NVARCHAR(255) NULL;
ALTER TABLE FinancialInstruments ADD instrument_type NVARCHAR(50) NULL;

-- PortfolioPositions: добавить timestamp последнего обновления
ALTER TABLE PortfolioPositions ADD last_updated DATETIME NOT NULL DEFAULT GETDATE();
```

### 3.3 Новые таблицы

#### 3.3.1 История чатов с AI

```sql
-- Сессии чата (одна сессия = один разговор)
CREATE TABLE AiChatSessions (
    id INT IDENTITY(1,1) PRIMARY KEY,
    employee_id INT NOT NULL,
    context_type NVARCHAR(50) NULL, -- 'portfolio', 'instrument', 'general'
    context_id INT NULL, -- ID портфеля или инструмента, если есть контекст
    created_date DATETIME NOT NULL DEFAULT GETDATE(),
    FOREIGN KEY (employee_id) REFERENCES Employees(id)
);

-- Сообщения в чате (ВЕСЬ контекст сохраняется)
CREATE TABLE AiChatMessages (
    id INT IDENTITY(1,1) PRIMARY KEY,
    session_id INT NOT NULL,
    role NVARCHAR(20) NOT NULL, -- 'user', 'assistant', 'system'
    content NVARCHAR(MAX) NOT NULL,
    created_date DATETIME NOT NULL DEFAULT GETDATE(),
    tokens_used INT NULL,
    FOREIGN KEY (session_id) REFERENCES AiChatSessions(id)
);
```

**Принцип работы**: При каждом запросе к AI передаётся ВСЯ история сообщений текущей сессии. Это позволяет AI помнить контекст разговора.

**Пример**:
- Пользователь: "Как дела у Сбербанка?"
- AI: "Сбербанк показывает хорошие результаты..."
- Пользователь: "А что с дивидендами?" ← AI должен понимать, что речь про Сбербанк
- Реализация: При втором запросе передаются ВСЕ 3 предыдущих сообщения

#### 3.3.2 Конфигурация AI

```sql
CREATE TABLE AiConfiguration (
    id INT IDENTITY(1,1) PRIMARY KEY,
    provider NVARCHAR(50) NOT NULL, -- 'openai', 'anthropic', 'ollama'
    model NVARCHAR(100) NOT NULL, -- 'gpt-4', 'claude-3-opus', 'llama2'
    api_key NVARCHAR(MAX) NULL, -- зашифровано
    api_base_url NVARCHAR(500) NULL, -- для Ollama (локальный URL)
    system_prompt NVARCHAR(MAX) NOT NULL,
    temperature DECIMAL(3,2) DEFAULT 0.7,
    max_tokens INT DEFAULT 2000,
    is_active BIT NOT NULL DEFAULT 1,
    created_date DATETIME NOT NULL DEFAULT GETDATE()
);
```

**Требования к хранению API ключей**: 
- API ключи должны храниться в **зашифрованном** виде
- Использовать Fernet encryption (Python cryptography)
- Ключ шифрования в переменных окружения (ENV)

#### 3.3.3 Системные настройки

```sql
CREATE TABLE SystemSettings (
    id INT IDENTITY(1,1) PRIMARY KEY,
    setting_key NVARCHAR(100) NOT NULL UNIQUE,
    setting_value NVARCHAR(MAX) NOT NULL,
    description NVARCHAR(500) NULL,
    updated_date DATETIME NOT NULL DEFAULT GETDATE(),
    updated_by_employee_id INT NULL,
    FOREIGN KEY (updated_by_employee_id) REFERENCES Employees(id)
);
```

**Базовые настройки** (заполнить при инициализации):
- `cache_ttl_fundamentals` = 300
- `cache_ttl_price` = 300
- `cache_ttl_search` = 1800
- `cache_ttl_analytics` = 600
- `broker_api_url` = https://invest-public-api.tinkoff.ru/rest
- `max_positions_per_portfolio` = 100

#### 3.3.4 Лог запросов к API

```sql
CREATE TABLE ApiRequestLog (
    id INT IDENTITY(1,1) PRIMARY KEY,
    api_name NVARCHAR(50) NOT NULL, -- 'broker', 'ai', 'search'
    endpoint NVARCHAR(500) NULL,
    request_params NVARCHAR(MAX) NULL,
    response_status INT NULL,
    response_time_ms INT NULL,
    cache_hit BIT NOT NULL DEFAULT 0, -- был ли запрос из кэша
    created_date DATETIME NOT NULL DEFAULT GETDATE(),
    employee_id INT NULL,
    FOREIGN KEY (employee_id) REFERENCES Employees(id)
);
```

**Цель**: Мониторинг использования внешних API, отслеживание лимитов, анализ производительности кэша.

---

## 4. ТРЕБОВАНИЯ К ВИЗУАЛИЗАЦИИ

### 4.1 Графики доходности портфеля

**Что показывает**: Динамику изменения стоимости портфеля во времени.

**Тип графика**: Линейный (line chart).

**Обязательные элементы**:
- Ось X: даты (от создания портфеля до сегодня)
- Ось Y: стоимость в рублях
- Линия зелёного цвета при росте, красного при падении
- Tooltip при наведении: дата + точная стоимость + процент изменения
- Переключатель: абсолютные значения (₽) ↔ проценты (%)

**Источник данных**:
- Текущие позиции портфеля × исторические цены инструментов
- Минимальная частота точек: 1 раз в день за последний месяц
- Если нет исторических данных → показывать только текущую точку

**Библиотека**: Recharts (предпочтительно) или Chart.js.

**Расчёт**:
```
Стоимость на дату D = Σ (количество инструмента × цена инструмента на дату D)
```

### 4.2 Диаграммы структуры портфеля (Pie Charts)

**Что показывает**: Распределение активов по категориям.

**Количество**: 2 круговых диаграммы рядом:
1. По типам инструментов (акции / облигации / ETF / фьючерсы)
2. По секторам экономики (финансы / энергетика / технологии / и т.д.)

**Обязательные элементы**:
- Каждый сегмент подписан: "Название (процент)"
- Разные цвета для каждого сегмента (палитра категориальная)
- Легенда справа от графика
- Tooltip: название категории + стоимость + процент + список инструментов
- Клик на сегмент → открывает список инструментов в этой категории

**Правила отображения**:
- Если категория < 5% → группировать в "Прочие"
- Сортировка сегментов: от большего к меньшему (по часовой стрелке)

**Расчёт**:
```
Вес категории = (Сумма стоимостей позиций в категории / Общая стоимость портфеля) × 100%
```

### 4.3 Тепловая карта рисков (Risk Heatmap)

**Что показывает**: Визуализацию уровня риска каждой позиции.

**Тип визуализации**: Treemap (прямоугольники разного размера).

**Логика**:
- **Размер прямоугольника** = вес позиции в портфеле (%)
- **Цвет прямоугольника** = уровень риска:
  - Зелёный: низкий риск (beta < 0.7 или облигации)
  - Жёлтый: средний риск (beta 0.7–1.3)
  - Красный: высокий риск (beta > 1.3)

**Содержимое прямоугольника**:
- Внутри: тикер + процент от портфеля
- Tooltip при наведении: название + beta + волатильность + стоимость

**Источник данных**:
- Beta коэффициент из фундаментальных данных (API брокера)
- Для облигаций: всегда низкий риск (зелёный), независимо от beta

**Библиотека**: Recharts (Treemap) или D3.js.

### 4.4 Таблица позиций с сортировкой

**Что показывает**: Детальный список всех позиций портфеля.

**Колонки** (в таком порядке):
1. Тикер
2. Название инструмента
3. Количество (шт)
4. Средняя цена покупки (₽)
5. Текущая цена (₽)
6. Стоимость позиции (₽)
7. P&L абсолютный (₽)
8. P&L процентный (%)
9. Вес в портфеле (%)

**Функциональность**:
- **Сортировка**: клик на заголовок колонки → сортировка ASC/DESC
- **Поиск**: поле ввода для фильтрации по тикеру или названию
- **Цветовое кодирование P&L**:
  - Зелёный цвет и "+" для прибыли
  - Красный цвет и "-" для убытка
- **Пагинация**: 20 позиций на страницу
- **Итоговая строка** внизу таблицы: суммы по колонкам 6, 7
- **Экспорт**: кнопка "Экспорт в Excel/CSV"

**Интерактивность**:
- Клик на строку → открывает карточку инструмента
- Чекбоксы для выбора нескольких позиций → действие "Сравнить"

**Расчёты для каждой строки**:
```
Стоимость позиции = Количество × Текущая цена
P&L (₽) = Стоимость позиции - (Количество × Средняя цена)
P&L (%) = (P&L / (Количество × Средняя цена)) × 100%
Вес = (Стоимость позиции / Общая стоимость портфеля) × 100%
```

### 4.5 Общие требования к визуализации

**Производительность**:
- Отрисовка графика < 1 секунды
- Плавная анимация при загрузке (fade-in, 300ms)
- Lazy loading для таблиц > 100 строк

**Адаптивность**:
- Responsive дизайн (desktop, tablet, mobile)
- На мобильных: диаграммы в колонку, таблица с горизонтальным скроллом

**Экспорт**:
- Все графики: кнопка "Скачать PNG"
- Таблицы: кнопка "Экспорт в CSV/Excel"

**Стиль**:
- Единая цветовая палитра для всех графиков
- Шрифты: Roboto или Inter (читаемость)
- Отступы, padding: единообразные

---

## 5. BACKEND АРХИТЕКТУРА

### 5.1 Структура проекта

```
backend/
├── app/
│   ├── main.py                 # Точка входа FastAPI
│   ├── config.py               # Pydantic Settings (env vars)
│   ├── dependencies.py         # Dependency Injection
│   │
│   ├── core/
│   │   ├── security.py         # JWT, password hashing
│   │   ├── exceptions.py       # Custom exceptions
│   │   ├── redis_client.py     # Redis pool
│   │   └── database.py         # SQLAlchemy engine, session
│   │
│   ├── models/                 # SQLAlchemy ORM models
│   │   ├── user.py             # Employee model
│   │   ├── client.py
│   │   ├── portfolio.py
│   │   ├── instrument.py
│   │   ├── ai_chat.py
│   │   └── settings.py
│   │
│   ├── schemas/                # Pydantic DTOs
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── portfolio.py
│   │   ├── instrument.py
│   │   ├── analytics.py
│   │   └── ai.py
│   │
│   ├── api/
│   │   ├── v1/
│   │   │   ├── auth.py
│   │   │   ├── admin/          # Только для администраторов
│   │   │   │   ├── users.py
│   │   │   │   ├── clients.py
│   │   │   │   ├── settings.py
│   │   │   │   └── ai_config.py
│   │   │   ├── analyst/        # Для всех пользователей
│   │   │   │   ├── portfolios.py
│   │   │   │   ├── instruments.py
│   │   │   │   ├── analytics.py
│   │   │   │   └── reports.py
│   │   │   ├── ai.py           # AI чат
│   │   │   └── search.py
│   │
│   ├── services/               # Бизнес-логика
│   │   ├── auth_service.py
│   │   ├── portfolio_service.py
│   │   ├── instrument_service.py
│   │   ├── analytics_service.py
│   │   ├── broker_api_service.py
│   │   ├── ai_service.py
│   │   ├── cache_service.py
│   │   └── web_search_service.py
│   │
│   ├── repositories/           # Data access layer
│   │   ├── base_repository.py
│   │   ├── user_repository.py
│   │   ├── portfolio_repository.py
│   │   └── instrument_repository.py
│   │
│   └── utils/
│       ├── calculations.py     # Финансовые формулы
│       └── encryption.py       # Fernet для API ключей
│
├── alembic/                    # Миграции БД
├── tests/
├── requirements.txt
└── Dockerfile
```

### 5.2 Принципы реализации Backend

#### 5.2.1 Архитектура слоёв
**Обязательная структура**:
```
API Route → Service → Repository → Database
```

**Правила**:
- В **роутах** (API endpoints) НЕТ бизнес-логики, только валидация запросов
- В **сервисах** вся бизнес-логика и оркестрация
- В **репозиториях** только запросы к БД
- Никакого прямого доступа к БД из роутов

#### 5.2.2 Dependency Injection

**В каждом эндпоинте** использовать DI для:
- Получения сессии БД: `db: AsyncSession = Depends(get_db)`
- Получения текущего пользователя: `current_user: Employee = Depends(get_current_user)`
- Получения сервисов: `service: PortfolioService = Depends(get_portfolio_service)`

**Создать файл `dependencies.py`** с функциями:
```python
async def get_db() -> AsyncSession:
    # Возвращает async сессию SQLAlchemy

async def get_current_user(token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)) -> Employee:
    # Декодирует JWT, достаёт пользователя из БД, возвращает или 401

async def require_admin(current_user: Employee = Depends(get_current_user)) -> Employee:
    # Проверяет role == "Администратор", иначе 403

async def get_cache_service() -> CacheService:
    # Возвращает инстанс CacheService с Redis подключением

async def get_broker_service() -> BrokerApiService:
    # Возвращает инстанс BrokerApiService
```

#### 5.2.3 Обработка ошибок

**Создать кастомные исключения** в `core/exceptions.py`:
```python
class NotFoundException(HTTPException):
    # status_code = 404

class ValidationException(HTTPException):
    # status_code = 400

class UnauthorizedException(HTTPException):
    # status_code = 401

class ForbiddenException(HTTPException):
    # status_code = 403
```

**В коде использовать** `raise NotFoundException(detail="Portfolio not found")` вместо прямого `HTTPException`.

#### 5.2.4 Маппинг данных

**Всегда маппить DB модели в Pydantic схемы перед возвратом**:
```python
# НЕ ТАК:
return portfolio  # DB модель

# ТАК:
return PortfolioResponse.model_validate(portfolio)
```

### 5.3 Ключевые сервисы (что должно быть реализовано)

#### 5.3.1 BrokerApiService (Tinkoff Invest SDK)

**Важно**: Используется **официальный Python SDK от Tinkoff** (`tinkoff-investments`), а НЕ прямые HTTP запросы.

**Установка SDK**:
```bash
uv add tinkoff-investments
```

**Документация SDK**:
- GitHub: https://github.com/Tinkoff/invest-python
- Официальная документация API: https://developer.tbank.ru/invest/api

**Основные компоненты SDK**:

1. **Client** — синхронный клиент (не используем)
2. **AsyncClient** — асинхронный клиент (используем)
3. **Сервисы**:
   - `InstrumentsService` — поиск инструментов, получение справочников
   - `MarketDataService` — котировки, свечи, стаканы
   - `UsersService` — информация о пользователе и счетах
   - `SandboxService` — для тестирования (опционально)

**Инициализация клиента**:

```python
from tinkoff.invest import AsyncClient
from tinkoff.invest.constants import INVEST_GRPC_API

class BrokerApiService:
    def __init__(self, token: str, use_sandbox: bool = False):
        self.token = token
        self.use_sandbox = use_sandbox
    
    async def get_client(self) -> AsyncClient:
        # Создаём асинхронный клиент
        return AsyncClient(
            token=self.token,
            target=INVEST_GRPC_API  # Production endpoint
            # Для sandbox: INVEST_GRPC_API_SANDBOX
        )
```

**Методы сервиса**:

1. **async def search_instruments(query: str) -> List[InstrumentSearchResult]**
   
   Использует `InstrumentsService.find_instrument()`:
   
   ```python
   async def search_instruments(self, query: str, limit: int = 10) -> List[dict]:
       async with self.get_client() as client:
           # Поиск инструментов
           response = await client.instruments.find_instrument(query=query)
           
           results = []
           for instrument in response.instruments[:limit]:
               results.append({
                   "uid": instrument.uid,
                   "figi": instrument.figi,
                   "ticker": instrument.ticker,
                   "isin": instrument.isin,
                   "name": instrument.name,
                   "instrument_type": self._map_instrument_type(instrument.instrument_type),
                   "api_trade_available": instrument.api_trade_available_flag
               })
           
           return results
   
   def _map_instrument_type(self, type_enum) -> str:
       # Маппинг из enum в строку
       from tinkoff.invest import InstrumentType
       mapping = {
           InstrumentType.INSTRUMENT_TYPE_SHARE: "share",
           InstrumentType.INSTRUMENT_TYPE_BOND: "bond",
           InstrumentType.INSTRUMENT_TYPE_ETF: "etf",
           InstrumentType.INSTRUMENT_TYPE_CURRENCY: "currency",
           InstrumentType.INSTRUMENT_TYPE_FUTURES: "futures"
       }
       return mapping.get(type_enum, "unknown")
   ```

2. **async def get_fundamentals(uid: str) -> dict**
   
   **ВАЖНО**: Tinkoff SDK НЕ предоставляет фундаментальные показатели (P/E, dividend yield, beta) напрямую.
   
   **Решение**: Комбинация нескольких методов SDK:
   
   ```python
   async def get_fundamentals(self, uid: str) -> dict:
       async with self.get_client() as client:
           # 1. Получить информацию об инструменте
           instrument = await client.instruments.share_by(
               id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID,
               id=uid
           )
           
           # 2. Получить дивиденды (если акция)
           dividends_response = await client.instruments.get_dividends(
               figi=instrument.instrument.figi,
               from_=datetime.now() - timedelta(days=365),
               to_=datetime.now()
           )
           
           # Расчёт дивидендной доходности
           total_dividends = sum(
               self._quotation_to_decimal(div.dividend_net)
               for div in dividends_response.dividends
           )
           
           # 3. Получить текущую цену
           last_prices = await client.market_data.get_last_prices(
               figi=[instrument.instrument.figi]
           )
           current_price = self._quotation_to_decimal(last_prices.last_prices[0].price)
           
           dividend_yield = (total_dividends / current_price * 100) if current_price > 0 else 0
           
           return {
               "uid": uid,
               "currency": instrument.instrument.currency,
               "lot_size": instrument.instrument.lot,
               "dividend_yield_annual": float(dividend_yield),
               "current_price": float(current_price),
               # Beta, P/E, P/S - НЕ доступны в Tinkoff SDK
               # Нужно получать из других источников или расчитывать
           }
   
   def _quotation_to_decimal(self, quotation) -> Decimal:
       # Tinkoff использует Quotation (units + nano)
       return Decimal(quotation.units) + Decimal(quotation.nano) / Decimal(1_000_000_000)
   ```
   
   **Альтернатива для фундаментальных данных**:
   - Использовать дополнительное API (например, MOEX ISS API) для P/E, P/S, beta
   - Или рассчитывать на основе исторических данных из Tinkoff SDK

3. **async def get_current_price(uid: str) -> dict**
   
   Использует `MarketDataService.get_last_prices()`:
   
   ```python
   async def get_current_price(self, uid: str) -> dict:
       async with self.get_client() as client:
           # Сначала получить figi по uid
           instrument = await client.instruments.get_instrument_by(
               id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID,
               id=uid
           )
           
           # Получить последнюю цену
           last_prices = await client.market_data.get_last_prices(
               figi=[instrument.instrument.figi]
           )
           
           price = last_prices.last_prices[0]
           
           return {
               "uid": uid,
               "figi": instrument.instrument.figi,
               "price": float(self._quotation_to_decimal(price.price)),
               "time": price.time.isoformat(),
               "currency": instrument.instrument.currency
           }
   ```

4. **async def get_candles(uid: str, from_date: datetime, to_date: datetime, interval: str) -> List[dict]**
   
   Для исторических данных (графики доходности):
   
   ```python
   from tinkoff.invest import CandleInterval
   
   async def get_candles(
       self, 
       uid: str, 
       from_date: datetime, 
       to_date: datetime,
       interval: str = "day"
   ) -> List[dict]:
       async with self.get_client() as client:
           instrument = await client.instruments.get_instrument_by(
               id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID,
               id=uid
           )
           
           # Маппинг интервала
           interval_mapping = {
               "minute": CandleInterval.CANDLE_INTERVAL_1_MIN,
               "hour": CandleInterval.CANDLE_INTERVAL_HOUR,
               "day": CandleInterval.CANDLE_INTERVAL_DAY
           }
           
           candles_response = await client.market_data.get_candles(
               figi=instrument.instrument.figi,
               from_=from_date,
               to=to_date,
               interval=interval_mapping[interval]
           )
           
           return [
               {
                   "time": candle.time.isoformat(),
                   "open": float(self._quotation_to_decimal(candle.open)),
                   "high": float(self._quotation_to_decimal(candle.high)),
                   "low": float(self._quotation_to_decimal(candle.low)),
                   "close": float(self._quotation_to_decimal(candle.close)),
                   "volume": candle.volume
               }
               for candle in candles_response.candles
           ]
   ```

**Важные особенности Tinkoff SDK**:

1. **Quotation формат**: Цены представлены как `Quotation(units=int, nano=int)`
   - Нужна функция конвертации в Decimal
   
2. **gRPC based**: SDK использует gRPC, а не REST
   - Более производительный
   - Требует правильной обработки подключений

3. **Асинхронность**: Используем `AsyncClient` для совместимости с FastAPI

4. **Ограничения API**: 
   - Tinkoff имеет rate limits (уточнить в документации)
   - Рекомендуется кэшировать результаты в Redis

5. **Sandbox vs Production**:
   - `INVEST_GRPC_API` — production (реальные данные, НЕ торгуем)
   - `INVEST_GRPC_API_SANDBOX` — песочница (тестовые данные)

**Логирование запросов**:

После каждого вызова SDK — логировать в `ApiRequestLog`:

```python
async def _log_request(self, api_name: str, endpoint: str, cache_hit: bool, response_time_ms: int):
    log_entry = ApiRequestLog(
        api_name="tinkoff_sdk",
        endpoint=endpoint,
        cache_hit=cache_hit,
        response_time_ms=response_time_ms,
        created_date=datetime.utcnow()
    )
    await self.db.add(log_entry)
    await self.db.commit()
```

#### 5.3.2 AnalyticsService

**Методы**:
1. `async def calculate_portfolio_metrics(portfolio_id: int) -> PortfolioAnalytics`
   - Получить все позиции портфеля из БД
   - Для каждой позиции: получить текущую цену через BrokerApiService
   - Рассчитать:
     * Текущую стоимость портфеля = Σ(количество × текущая цена)
     * Стоимость покупки = Σ(количество × средняя цена)
     * P&L абсолютный = стоимость - покупка
     * P&L процентный = (P&L / покупка) × 100
     * Для каждой позиции: P&L, вес в портфеле
     * Распределение по типам (акции/облигации)
     * Распределение по секторам
   - Закэшировать результат: `portfolio:{id}:analytics` (TTL 10 мин)

2. `async def calculate_risk_metrics(portfolio_id: int) -> RiskMetrics`
   - Получить beta каждого инструмента (из fundamentals)
   - Рассчитать средневзвешенный beta портфеля
   - Рассчитать волатильность (если есть исторические данные)
   - Закэшировать

**Формулы**:
```
P&L позиции = (текущая цена - средняя цена) × количество
P&L % = ((текущая цена / средняя цена) - 1) × 100
Вес позиции = (стоимость позиции / общая стоимость портфеля) × 100
```

#### 5.3.3 AiService (LangChain + LangGraph)

**Важно**: AI агент реализуется с использованием **LangChain** для оркестрации и **LangGraph** для построения stateful workflow.

**Архитектура агента**:
```
User Message → LangGraph Agent → Tools → LLM → Response
                    ↓
              State Graph
           (conversation history,
            context, tool results)
```

**Зависимости** (добавить в requirements.txt):
```
langchain==0.1.0
langchain-openai==0.0.5
langchain-anthropic==0.1.1
langgraph==0.0.20
langchain-community==0.0.20
```

**Инструменты (Tools) для агента**:

1. **get_instrument_fundamentals**
   - Описание: "Получить фундаментальные показатели финансового инструмента по его UID"
   - Параметры: `uid: str`
   - Возвращает: JSON с market_cap, P/S, dividend_yield, beta и т.д.
   - Реализация: вызов BrokerApiService.get_fundamentals()

2. **get_instrument_price**
   - Описание: "Получить текущую цену инструмента"
   - Параметры: `uid: str`
   - Возвращает: JSON с ценой, валютой, изменением за день

3. **search_instruments**
   - Описание: "Найти финансовые инструменты по запросу (тикер, название)"
   - Параметры: `query: str`
   - Возвращает: Список инструментов с uid, ticker, name

4. **get_portfolio_analytics**
   - Описание: "Получить полную аналитику портфеля"
   - Параметры: `portfolio_id: int`
   - Возвращает: JSON с метриками портфеля, позициями, P&L, распределением

5. **search_web**
   - Описание: "Найти актуальную информацию в интернете (новости, аналитика)"
   - Параметры: `query: str`
   - Возвращает: Результаты поиска через Tavily API

6. **calculate_metrics**
   - Описание: "Рассчитать финансовые метрики (например, Sharpe ratio, доходность)"
   - Параметры: `metric_type: str, data: dict`
   - Возвращает: Рассчитанное значение

**LangGraph State Graph**:

Создать граф состояний с узлами:

```python
from langgraph.graph import StateGraph, END
from langchain_core.messages import BaseMessage
from typing import TypedDict, Annotated, Sequence
import operator

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    context_type: str  # 'portfolio', 'instrument', 'general'
    context_id: int
    tool_results: dict
    session_id: int

# Граф
workflow = StateGraph(AgentState)

# Узлы:
workflow.add_node("agent", agent_node)         # LLM принимает решение
workflow.add_node("tools", tools_node)         # Выполнение инструментов
workflow.add_node("response", response_node)   # Формирование финального ответа

# Рёбра:
workflow.set_entry_point("agent")
workflow.add_conditional_edges(
    "agent",
    should_use_tools,  # Функция решает: нужны ли инструменты
    {
        "tools": "tools",
        "response": "response"
    }
)
workflow.add_edge("tools", "agent")  # После инструментов → обратно к агенту
workflow.add_edge("response", END)

app = workflow.compile()
```

**Логика узлов**:

1. **agent_node**:
   - Загружает историю сообщений из БД
   - Вызывает LLM с доступными инструментами
   - LLM решает: ответить напрямую или использовать инструменты
   - Если нужны инструменты → переход к tools_node
   - Если нет → переход к response_node

2. **tools_node**:
   - Выполняет вызовы инструментов (tool calls)
   - Сохраняет результаты в state.tool_results
   - Возвращает управление agent_node для анализа результатов

3. **response_node**:
   - Формирует финальный ответ
   - Сохраняет в БД (AiChatMessages)
   - Возвращает ответ пользователю

**Реализация AiService**:

```python
class AiService:
    def __init__(self, db: Session, config: AiConfiguration):
        self.db = db
        self.config = config
        
        # Инициализация LLM
        self.llm = self._init_llm(config)
        
        # Инициализация инструментов
        self.tools = self._init_tools()
        
        # Построение графа
        self.agent_graph = self._build_graph()
    
    def _init_llm(self, config: AiConfiguration):
        if config.provider == "openai":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model=config.model,
                api_key=decrypt(config.api_key),
                temperature=float(config.temperature)
            )
        elif config.provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(
                model=config.model,
                api_key=decrypt(config.api_key),
                temperature=float(config.temperature)
            )
        # ... ollama
    
    def _init_tools(self):
        from langchain.tools import Tool
        
        return [
            Tool(
                name="get_instrument_fundamentals",
                description="Получить фундаментальные показатели по UID",
                func=self._tool_get_fundamentals
            ),
            Tool(
                name="get_instrument_price",
                description="Получить текущую цену",
                func=self._tool_get_price
            ),
            Tool(
                name="search_instruments",
                description="Найти инструменты по запросу",
                func=self._tool_search_instruments
            ),
            Tool(
                name="get_portfolio_analytics",
                description="Получить аналитику портфеля",
                func=self._tool_get_portfolio_analytics
            ),
            Tool(
                name="search_web",
                description="Поиск в интернете",
                func=self._tool_search_web
            )
        ]
    
    async def _tool_get_fundamentals(self, uid: str) -> str:
        # Вызов BrokerApiService
        data = await broker_service.get_fundamentals(uid)
        return json.dumps(data)
    
    # ... остальные инструменты
    
    def _build_graph(self):
        # Построение графа как описано выше
        workflow = StateGraph(AgentState)
        # ... добавление узлов и рёбер
        return workflow.compile()
    
    async def send_message(self, session_id: int, user_message: str) -> AiChatMessage:
        # 1. Загрузить историю сообщений
        session = await self.db.get(AiChatSession, session_id)
        messages = await self.db.query(AiChatMessage).filter_by(session_id=session_id).all()
        
        # 2. Преобразовать в LangChain messages
        langchain_messages = self._convert_to_langchain_messages(messages)
        
        # 3. Добавить новое сообщение пользователя
        from langchain_core.messages import HumanMessage
        langchain_messages.append(HumanMessage(content=user_message))
        
        # 4. Подготовить state
        state = {
            "messages": langchain_messages,
            "context_type": session.context_type,
            "context_id": session.context_id,
            "tool_results": {},
            "session_id": session_id
        }
        
        # 5. Запустить граф
        result = await self.agent_graph.ainvoke(state)
        
        # 6. Сохранить сообщения в БД
        user_msg = AiChatMessage(
            session_id=session_id,
            role="user",
            content=user_message,
            created_date=datetime.utcnow()
        )
        
        assistant_msg = AiChatMessage(
            session_id=session_id,
            role="assistant",
            content=result["messages"][-1].content,
            created_date=datetime.utcnow(),
            tokens_used=result.get("tokens_used")
        )
        
        self.db.add(user_msg)
        self.db.add(assistant_msg)
        await self.db.commit()
        
        return assistant_msg
```

**Пример работы агента**:

Запрос: "Проанализируй портфель 5 и скажи, стоит ли увеличить долю Сбербанка"

Шаг 1 (agent_node):
- LLM видит вопрос
- Решает: нужны данные → вызывает инструменты
  * get_portfolio_analytics(portfolio_id=5)
  * search_instruments(query="Сбербанк")
  * get_instrument_fundamentals(uid="...")

Шаг 2 (tools_node):
- Выполняет 3 вызова инструментов
- Получает: аналитику портфеля, UID Сбербанка, фундаментальные данные

Шаг 3 (agent_node):
- LLM получает результаты инструментов
- Анализирует данные
- Формирует ответ на основе реальных данных

Шаг 4 (response_node):
- Финальный ответ: "На основе анализа портфеля 5... текущая доля Сбербанка 15%... P/E = 5.2, dividend yield = 15%... Рекомендую увеличить долю до 20% потому что..."

**Контекст разговора**:

LangGraph автоматически сохраняет состояние:
- Все сообщения в state["messages"]
- Результаты инструментов в state["tool_results"]
- Контекст (portfolio_id) в state["context_id"]

При следующем сообщении "А что с рисками?" агент:
- Помнит, что разговор про портфель 5 и Сбербанк
- Может снова использовать данные из предыдущих tool_results
- Или вызвать новые инструменты если нужно

**Системный промпт**:

Загружается из `AiConfiguration.system_prompt`:

```
Ты — профессиональный финансовый аналитик российского фондового рынка.

У тебя есть доступ к инструментам для получения:
- Фундаментальных данных инструментов
- Текущих цен
- Аналитики портфелей
- Поиска в интернете

ВСЕГДА используй инструменты для получения актуальных данных.
НЕ придумывай цифры и факты.

Твои ответы должны быть:
1. Основаны на реальных данных из инструментов
2. Структурированы (используй нумерацию, заголовки)
3. Содержать конкретные рекомендации
4. Включать оценку рисков

Формат ответа на запрос об инструменте:
1. Текущая ситуация (цена, капитализация, P/E, dividend yield)
2. Ключевые риски (beta, волатильность, долговая нагрузка)
3. Рекомендация (покупать/держать/продавать) с обоснованием

Формат ответа на запрос о портфеле:
1. Текущее состояние (стоимость, доходность, топ позиции)
2. Анализ диверсификации
3. Соответствие риск-профилю
4. Конкретные рекомендации по ребалансировке
```

**Методы AiService** (итоговый список):

1. `async def create_session(employee_id, context_type, context_id) -> AiChatSession`
2. `async def send_message(session_id, user_message) -> AiChatMessage` — основной метод с LangGraph
3. `async def analyze_instrument(uid, include_web_search=True) -> str` — быстрый анализ БЕЗ сохранения в чат
4. `async def analyze_portfolio(portfolio_id) -> str` — быстрый анализ портфеля

**Требования к реализации**:

- Использовать LangChain для оркестрации LLM и инструментов
- Использовать LangGraph для построения stateful workflow
- Агент должен уметь вызывать несколько инструментов последовательно
- Агент должен принимать решения о необходимости инструментов
- Вся история сохраняется в БД и загружается при каждом запросе
- Поддержка OpenAI, Anthropic Claude, Ollama через LangChain

#### 5.3.4 CacheService

**Методы**:
1. `async def get(key: str) -> Optional[str]`
   - Получить значение из Redis
   - Если нет → вернуть None

2. `async def set(key: str, value: str, ttl: int)`
   - Сохранить в Redis с TTL

3. `async def delete(key: str)`
   - Удалить ключ

4. `async def delete_pattern(pattern: str)`
   - Удалить все ключи по паттерну (например, `portfolio:123:*`)

5. `async def get_or_fetch(key: str, fetcher: Callable, ttl: int) -> Any`
   - Паттерн: попытка получить из кэша, если нет — вызвать `fetcher()` и закэшировать

**Использование**:
```python
# В сервисе
fundamentals = await cache_service.get_or_fetch(
    key=f"instrument:{uid}:fundamentals",
    fetcher=lambda: broker_service.fetch_fundamentals_from_api(uid),
    ttl=300
)
```

---

## 6. API СПЕЦИФИКАЦИЯ

### 6.1 Структура эндпоинтов

```
BASE: /api/v1

=== AUTHENTICATION ===
POST   /auth/login          # Логин (логин + пароль) → токен
POST   /auth/logout         # Логаут (опционально)
POST   /auth/refresh        # Обновление токена
GET    /auth/me             # Информация о текущем пользователе

=== ADMIN (только для администраторов) ===
GET    /admin/users                # Список пользователей
POST   /admin/users                # Создать пользователя
GET    /admin/users/{id}           # Детали пользователя
PUT    /admin/users/{id}           # Обновить пользователя
DELETE /admin/users/{id}           # Удалить пользователя

GET    /admin/clients              # Список клиентов
POST   /admin/clients              # Создать клиента
GET    /admin/clients/{id}
PUT    /admin/clients/{id}
DELETE /admin/clients/{id}

GET    /admin/ai/config            # Текущая конфигурация AI
PUT    /admin/ai/config            # Обновить конфигурацию
POST   /admin/ai/test              # Тестовый запрос к AI

GET    /admin/settings             # Все системные настройки
PUT    /admin/settings/{key}       # Обновить настройку

=== ANALYST (все авторизованные пользователи) ===

# Портфели
GET    /portfolios                 # Список портфелей (пагинация, фильтр по клиенту)
POST   /portfolios                 # Создать портфель
GET    /portfolios/{id}            # Детали портфеля
PUT    /portfolios/{id}            # Обновить портфель
DELETE /portfolios/{id}            # Удалить портфель

# Позиции портфеля
GET    /portfolios/{id}/positions          # Список позиций
POST   /portfolios/{id}/positions          # Добавить позицию
PUT    /portfolios/{id}/positions/{pos_id} # Обновить позицию
DELETE /portfolios/{id}/positions/{pos_id} # Удалить позицию

# Аналитика портфеля
GET    /portfolios/{id}/analytics          # Рассчитать метрики (кэш 10 мин)
GET    /portfolios/{id}/risk               # Метрики риска

# Инструменты
GET    /instruments/search?q={query}       # Поиск инструментов (кэш 30 мин)
GET    /instruments/{uid}                  # Карточка инструмента
GET    /instruments/{uid}/fundamentals     # Фундаментальные данные (кэш 5 мин)
GET    /instruments/{uid}/price            # Текущая цена (кэш 5 мин)
POST   /instruments/{uid}/refresh          # Обновить данные (инвалидация кэша)

# AI Ассистент
GET    /ai/sessions                        # Список сессий пользователя
POST   /ai/sessions                        # Создать сессию
GET    /ai/sessions/{id}                   # Детали сессии
DELETE /ai/sessions/{id}                   # Удалить сессию
GET    /ai/sessions/{id}/messages          # История сообщений
POST   /ai/sessions/{id}/messages          # Отправить сообщение

POST   /ai/quick/analyze-instrument        # Быстрый анализ инструмента (БЕЗ сохранения в чат)
POST   /ai/quick/analyze-portfolio         # Быстрый анализ портфеля
```

### 6.2 Детальная спецификация ключевых эндпоинтов

#### 6.2.1 POST /auth/login

**Request**:
```json
{
  "login": "v.petrov",
  "password": "password123"
}
```

**Response (200)**:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

**Логика**:
1. Найти пользователя по логину
2. Проверить пароль (bcrypt)
3. Проверить `is_active = true`
4. Создать JWT токен с payload: `{sub: login, role: role}`
5. Вернуть токен

#### 6.2.2 GET /instruments/search?q=SBER

**Response (200)**:
```json
{
  "items": [
    {
      "uid": "cefb31e5-707b-4c43-a7b1-3ddb4261680e",
      "figi": "BBG004730N88",
      "ticker": "SBER",
      "isin": "RU0009029540",
      "name": "Сбербанк России",
      "instrument_type": "share",
      "api_trade_available": true
    }
  ],
  "total": 1,
  "cached": true
}
```

**Логика**:
1. Проверить кэш: `search:instruments:{hash('SBER')}`
2. Если есть → вернуть из кэша (`cached: true`)
3. Если нет → запрос к API брокера
4. Закэшировать (TTL 30 мин)
5. Залогировать в `ApiRequestLog`

#### 6.2.3 GET /instruments/{uid}/fundamentals

**Response (200)**:
```json
{
  "uid": "d68f33b3-76d9-423b-a656-b2580cb0c9f2",
  "currency": "RUB",
  "market_capitalization": 394864596904.68,
  "price_to_sales_ttm": 2.82,
  "dividend_yield_daily_ttm": 15.05,
  "dividend_rate_ttm": 26.11,
  "beta": 0.48,
  "cached": true,
  "updated_at": "2024-03-26T10:30:00Z",
  "ttl_seconds": 285
}
```

**Логика**:
1. Проверить кэш: `instrument:{uid}:fundamentals`
2. Если есть и `force_refresh=false` → вернуть
3. Запрос к API брокера
4. Закэшировать (TTL 5 мин)
5. Залогировать

#### 6.2.4 GET /portfolios/{id}/analytics

**Response (200)**:
```json
{
  "portfolio_id": 1,
  "total_value": 1250000.50,
  "total_cost": 980000.00,
  "total_pnl": 270000.50,
  "total_pnl_percent": 27.55,
  "positions": [
    {
      "instrument_uid": "cefb31e5-707b-4c43-a7b1-3ddb4261680e",
      "ticker": "SBER",
      "name": "Сбербанк",
      "quantity": 100,
      "avg_cost": 285.50,
      "current_price": 310.20,
      "position_value": 31020.00,
      "pnl": 2470.00,
      "pnl_percent": 8.65,
      "weight": 2.48
    }
  ],
  "allocation": {
    "by_type": {
      "shares": 60.5,
      "bonds": 39.5
    },
    "by_sector": {
      "financial": 35.2,
      "energy": 25.3
    }
  },
  "cached": true,
  "calculated_at": "2024-03-26T10:35:00Z"
}
```

**Логика**:
1. Проверить кэш: `portfolio:{id}:analytics`
2. Если есть → вернуть
3. Получить позиции портфеля из БД
4. Для каждой позиции: получить текущую цену (через BrokerApiService)
5. Рассчитать все метрики
6. Закэшировать (TTL 10 мин)

#### 6.2.5 POST /ai/sessions/{id}/messages

**Request**:
```json
{
  "content": "Проанализируй текущую ситуацию с акциями Сбербанка"
}
```

**Response (200)**:
```json
{
  "id": 123,
  "session_id": 45,
  "role": "assistant",
  "content": "На основе последних фундаментальных показателей Сбербанка:\n\n1. Капитализация составляет 394.9 млрд руб...",
  "created_date": "2024-03-26T10:40:00Z",
  "tokens_used": 450
}
```

**Логика**:
1. Проверить, что сессия принадлежит текущему пользователю
2. Загрузить **ВСЮ** историю сообщений сессии из БД
3. Добавить новое сообщение пользователя:
   ```json
   {"role": "user", "content": "Проанализируй..."}
   ```
4. Отправить весь массив в AI API
5. Получить ответ AI
6. Сохранить ответ в БД (`AiChatMessages`)
7. Вернуть ответ

---

## 7. FRONTEND АРХИТЕКТУРА

### 7.1 Структура проекта

```
frontend/
├── src/
│   ├── main.tsx               # Точка входа
│   ├── App.tsx                # Корневой компонент + роутинг
│   │
│   ├── features/              # Фичи (модульная структура)
│   │   ├── auth/
│   │   │   ├── components/
│   │   │   │   ├── LoginForm.tsx
│   │   │   │   └── ProtectedRoute.tsx
│   │   │   ├── hooks/
│   │   │   │   └── useAuth.ts
│   │   │   ├── api/
│   │   │   │   └── authApi.ts
│   │   │   └── types/
│   │   │
│   │   ├── portfolios/
│   │   │   ├── components/
│   │   │   │   ├── PortfolioList.tsx
│   │   │   │   ├── PortfolioCard.tsx
│   │   │   │   ├── PortfolioDetailPage.tsx
│   │   │   │   ├── PositionTable.tsx
│   │   │   │   ├── AddPositionModal.tsx
│   │   │   │   ├── AnalyticsPanel.tsx
│   │   │   │   ├── PerformanceChart.tsx     # График доходности
│   │   │   │   ├── AllocationPieChart.tsx   # Диаграммы структуры
│   │   │   │   └── RiskHeatmap.tsx          # Тепловая карта
│   │   │   ├── hooks/
│   │   │   │   ├── usePortfolios.ts
│   │   │   │   └── usePortfolioAnalytics.ts
│   │   │   └── api/
│   │   │
│   │   ├── instruments/
│   │   │   ├── components/
│   │   │   │   ├── InstrumentSearch.tsx
│   │   │   │   ├── InstrumentCard.tsx
│   │   │   │   └── FundamentalsPanel.tsx
│   │   │   └── hooks/
│   │   │
│   │   ├── ai/
│   │   │   ├── components/
│   │   │   │   ├── AiChatWindow.tsx
│   │   │   │   ├── MessageList.tsx
│   │   │   │   ├── MessageBubble.tsx
│   │   │   │   ├── MessageInput.tsx
│   │   │   │   └── QuickAnalysisButton.tsx
│   │   │   └── hooks/
│   │   │
│   │   ├── admin/
│   │   │   └── pages/
│   │   │       ├── UsersManagementPage.tsx
│   │   │       ├── ClientsManagementPage.tsx
│   │   │       └── AiConfigPage.tsx
│   │   │
│   │   └── analytics/
│   │       └── components/
│   │
│   ├── shared/                # Общие компоненты
│   │   ├── components/
│   │   │   ├── ui/            # UI kit
│   │   │   │   ├── Button.tsx
│   │   │   │   ├── Input.tsx
│   │   │   │   ├── Modal.tsx
│   │   │   │   ├── Table.tsx
│   │   │   │   ├── Card.tsx
│   │   │   │   └── Spinner.tsx
│   │   │   ├── layout/
│   │   │   │   ├── Header.tsx
│   │   │   │   ├── Sidebar.tsx
│   │   │   │   └── Layout.tsx
│   │   │   └── common/
│   │   │
│   │   ├── hooks/
│   │   │   ├── useDebounce.ts
│   │   │   └── usePagination.ts
│   │   │
│   │   └── utils/
│   │       ├── formatters.ts  # formatCurrency, formatPercent
│   │       └── calculations.ts
│   │
│   ├── store/                 # Zustand stores
│   │   ├── authStore.ts
│   │   └── uiStore.ts
│   │
│   ├── api/
│   │   ├── client.ts          # Axios instance
│   │   └── queryClient.ts     # TanStack Query setup
│   │
│   ├── router/
│   │   └── index.tsx          # React Router
│   │
│   └── styles/
│       └── globals.css
│
├── package.json
├── tsconfig.json
├── vite.config.ts
└── Dockerfile
```

### 7.2 Ключевые принципы Frontend

#### 7.2.1 SPA поведение

**Требования**:
- React Router для всего роутинга (без перезагрузки страницы)
- Оптимистичные обновления UI (мгновенная реакция на действия пользователя)
- Прелоадинг данных на hover (при наведении на ссылку — начать загружать данные)
- Ленивая загрузка страниц (React.lazy для code splitting)

**Пример навигации**:
Пользователь кликает на портфель → мгновенный переход на страницу портфеля → данные подгружаются в фоне → скелетоны или спиннеры на время загрузки.

#### 7.2.2 Управление состоянием

**Два слоя состояния**:

1. **Глобальное клиентское состояние** (Zustand):
   - Авторизация (токен, пользователь)
   - UI состояние (открытые модальные окна, выбранные элементы)

2. **Серверное состояние** (TanStack Query):
   - Портфели, позиции, инструменты
   - Аналитика, AI сообщения

**Настройка TanStack Query**:
```typescript
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000,     // 5 минут
      cacheTime: 10 * 60 * 1000,    // 10 минут
      refetchOnWindowFocus: false,
      retry: 1
    }
  }
});
```

#### 7.2.3 Типизация TypeScript

**Обязательные интерфейсы**:

```typescript
// types/portfolio.ts
interface Portfolio {
  id: number;
  name: string;
  client_id: number;
  client_name: string;
  risk_profile_id: number;
  risk_profile_name: string;
  create_date: string;
}

interface Position {
  id: number;
  portfolio_id: number;
  instrument_id: number;
  instrument_ticker: string;
  instrument_name: string;
  quantity: number;
  average_cost: number;
  last_updated: string;
}

interface PortfolioAnalytics {
  portfolio_id: number;
  total_value: number;
  total_cost: number;
  total_pnl: number;
  total_pnl_percent: number;
  positions: PositionAnalytics[];
  allocation: AllocationData;
  cached: boolean;
  calculated_at: string;
}

// И т.д. для всех сущностей
```

**Правила**:
- Все props компонентов типизированы
- Все API ответы типизированы
- Использовать `type` для union types, `interface` для объектов

#### 7.2.4 API клиент (Axios)

**Настройка**:

Создать файл `api/client.ts`:

```typescript
import axios from 'axios';
import { useAuthStore } from '@/store/authStore';

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
});

// Request interceptor: добавлять JWT токен
apiClient.interceptors.request.use(
  (config) => {
    const token = useAuthStore.getState().token;
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor: обработка 401
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      useAuthStore.getState().logout();
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export default apiClient;
```

### 7.3 Детальные требования к компонентам

#### 7.3.1 PortfolioCard

**Что показывает**: Карточка портфеля в списке.

**Props**:
```typescript
interface PortfolioCardProps {
  portfolio: Portfolio;
  analytics?: PortfolioAnalytics;
}
```

**Содержимое**:
- Название портфеля (заголовок)
- Имя клиента
- Риск-профиль (badge)
- Метрики (если есть analytics):
  * Стоимость (formatCurrency)
  * Доходность (formatPercent, зелёный/красный)
  * Количество позиций
- Кнопка "Подробнее" → переход на `/portfolios/{id}`
- Кнопка "Спросить AI" → переход на `/ai/chat?context=portfolio&id={id}`

**Интерактивность**:
- Весь Card кликабелен → открывает детали портфеля
- Кнопки имеют `stopPropagation` чтобы не триггерить клик по Card

#### 7.3.2 InstrumentSearch

**Что делает**: Поиск инструментов с автодополнением.

**Props**:
```typescript
interface InstrumentSearchProps {
  onSelect: (instrument: InstrumentSearchResult) => void;
  placeholder?: string;
}
```

**Логика**:
1. Input поле
2. Debounce на 300ms (useDebounce)
3. Когда запрос >= 2 символов → TanStack Query запрос к `/instruments/search?q=...`
4. Показать dropdown с результатами
5. Клик на результат → вызвать `onSelect(instrument)`

**UI dropdown**:
- Каждый элемент: тикер (bold) + название + тип инструмента (серый)
- Скроллбар если > 10 элементов
- Спиннер во время загрузки
- "Не найдено" если пусто

#### 7.3.3 PerformanceChart (График доходности)

**Что показывает**: Динамику стоимости портфеля.

**Props**:
```typescript
interface PerformanceChartProps {
  portfolioId: number;
}
```

**Логика**:
1. Загрузить аналитику портфеля
2. Если нет исторических данных → показать только текущую точку
3. Построить линейный график (Recharts LineChart)
4. Ось X: даты
5. Ось Y: стоимость (₽)
6. Цвет линии: зелёный если рост, красный если падение
7. Tooltip: дата + стоимость + процент изменения
8. Переключатель "Рубли" / "Проценты"

**Библиотека**: Recharts (`<LineChart>`, `<Line>`, `<XAxis>`, `<YAxis>`, `<Tooltip>`)

#### 7.3.4 AllocationPieChart (Диаграммы структуры)

**Что показывает**: Распределение по категориям.

**Props**:
```typescript
interface AllocationPieChartProps {
  data: { [category: string]: number };  // Например: {"Акции": 60.5, "Облигации": 39.5}
  title: string;  // "По типам" или "По секторам"
}
```

**Логика**:
1. Преобразовать объект в массив для Recharts
2. Построить PieChart
3. Каждый сегмент: подпись с процентом
4. Цвета: категориальная палитра
5. Легенда справа
6. Tooltip: название + стоимость + процент

**Библиотека**: Recharts (`<PieChart>`, `<Pie>`, `<Cell>`, `<Legend>`)

#### 7.3.5 RiskHeatmap (Тепловая карта рисков)

**Что показывает**: Визуализация риска позиций.

**Props**:
```typescript
interface RiskHeatmapProps {
  positions: PositionAnalytics[];
}
```

**Логика**:
1. Для каждой позиции: получить beta из фундаментальных данных
2. Определить цвет:
   - beta < 0.7 → зелёный
   - beta 0.7–1.3 → жёлтый
   - beta > 1.3 → красный
   - Облигации → всегда зелёный
3. Построить Treemap
4. Размер прямоугольника = вес позиции (%)
5. Внутри: тикер + процент
6. Tooltip: название + beta + волатильность + стоимость

**Библиотека**: Recharts (`<Treemap>`) или D3.js

#### 7.3.6 PositionTable (Таблица позиций)

**Что показывает**: Детальный список позиций.

**Props**:
```typescript
interface PositionTableProps {
  positions: Position[];
  analytics: PortfolioAnalytics;
}
```

**Колонки**:
1. Тикер
2. Название
3. Количество
4. Средняя цена
5. Текущая цена
6. Стоимость
7. P&L (₽)
8. P&L (%)
9. Вес (%)

**Функциональность**:
- Сортировка по клику на заголовок (ASC/DESC)
- Поиск по тикеру/названию (debounce 300ms)
- Цветовое кодирование P&L (зелёный/красный)
- Пагинация (20 на страницу)
- Итоговая строка внизу
- Кнопка "Экспорт в Excel"

**Интерактивность**:
- Клик на строку → навигация на `/instruments/{uid}`

#### 7.3.7 AiChatWindow (Чат с AI)

**Что показывает**: Интерфейс чата с AI.

**Props**:
```typescript
interface AiChatWindowProps {
  sessionId: number;
}
```

**Логика**:
1. Загрузить историю сообщений сессии (TanStack Query)
2. Показать список сообщений (MessageList)
3. Поле ввода внизу (MessageInput)
4. При отправке сообщения:
   - Добавить сообщение пользователя в UI оптимистично
   - Отправить POST `/ai/sessions/{sessionId}/messages`
   - Получить ответ AI
   - Обновить список сообщений
5. Автоскролл вниз при новых сообщениях

**UI**:
- Сообщения пользователя справа (синий фон)
- Сообщения AI слева (серый фон)
- Индикатор "AI печатает..." во время запроса
- Timestamp под каждым сообщением

#### 7.3.8 QuickAnalysisButton

**Что делает**: Кнопка "Спросить AI" на карточках.

**Props**:
```typescript
interface QuickAnalysisButtonProps {
  type: 'instrument' | 'portfolio';
  id: string | number;
}
```

**Логика**:
1. При клике → запрос POST `/ai/quick/analyze-{type}`
2. Получить результат анализа
3. Навигация на `/ai/quick-analysis/{temp_id}` с результатом
4. Или создать новую AI сессию и показать результат там

### 7.4 Утилиты и хелперы

#### 7.4.1 Форматирование (utils/formatters.ts)

**Обязательные функции**:

```typescript
export const formatCurrency = (value: number, currency = 'RUB'): string => {
  return new Intl.NumberFormat('ru-RU', {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(value);
};

export const formatPercent = (value: number): string => {
  const sign = value >= 0 ? '+' : '';
  return `${sign}${value.toFixed(2)}%`;
};

export const formatDate = (date: string | Date): string => {
  return new Intl.DateTimeFormat('ru-RU').format(new Date(date));
};

export const formatDateTime = (date: string | Date): string => {
  return new Intl.DateTimeFormat('ru-RU', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  }).format(new Date(date));
};
```

#### 7.4.2 Дебаунс (hooks/useDebounce.ts)

```typescript
export const useDebounce = <T>(value: T, delay: number): T => {
  const [debouncedValue, setDebouncedValue] = useState<T>(value);

  useEffect(() => {
    const handler = setTimeout(() => {
      setDebouncedValue(value);
    }, delay);

    return () => {
      clearTimeout(handler);
    };
  }, [value, delay]);

  return debouncedValue;
};
```

---

## 8. АВТОРИЗАЦИЯ И БЕЗОПАСНОСТЬ

### 8.1 JWT Authentication

**Backend**:
1. При логине: создать JWT токен с payload `{sub: login, role: role, exp: timestamp}`
2. Подписать токен ключом `SECRET_KEY` (из .env)
3. Алгоритм: HS256
4. TTL токена: 1 час

**Frontend**:
1. Сохранить токен в Zustand store + localStorage (persist)
2. При каждом запросе: добавлять `Authorization: Bearer {token}`
3. При 401 ответе: автоматический logout + redirect на /login

**Хэширование паролей**:
- Использовать bcrypt
- Salt rounds: 12

### 8.2 Role-Based Access Control (RBAC)

**Роли**:
- **Администратор**: полный доступ
- **Аналитик**: доступ ко всему кроме админ-панели

**Реализация на Backend**:
```python
def require_admin(current_user: Employee = Depends(get_current_user)) -> Employee:
    if current_user.role != "Администратор":
        raise ForbiddenException(detail="Недостаточно прав")
    return current_user

# Использование:
@router.delete("/admin/users/{id}", dependencies=[Depends(require_admin)])
async def delete_user(id: int):
    ...
```

**Реализация на Frontend**:
```typescript
// ProtectedRoute.tsx
const ProtectedRoute = ({ children, requiredRole }) => {
  const { isAuthenticated, user } = useAuthStore();

  if (!isAuthenticated) {
    return <Navigate to="/login" />;
  }

  if (requiredRole && user.role !== requiredRole && user.role !== 'Администратор') {
    return <Navigate to="/unauthorized" />;
  }

  return <>{children}</>;
};
```

### 8.3 Безопасность API ключей

**Хранение в БД**:
- API ключи (OpenAI, Claude, Tavily, Broker) хранятся **зашифрованными**
- Использовать Fernet encryption (Python cryptography)
- Ключ шифрования: переменная окружения `ENCRYPTION_KEY`

**Реализация**:
```python
from cryptography.fernet import Fernet

class SecureStorage:
    def __init__(self, encryption_key: str):
        self.cipher = Fernet(encryption_key.encode())

    def encrypt(self, value: str) -> str:
        return self.cipher.encrypt(value.encode()).decode()

    def decrypt(self, encrypted_value: str) -> str:
        return self.cipher.decrypt(encrypted_value.encode()).decode()
```

### 8.4 Дополнительные меры безопасности

**CORS**:
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
```

**Rate Limiting**:
Опционально, но желательно для production:
```python
from slowapi import Limiter

limiter = Limiter(key_func=get_remote_address)

@app.get("/api/search")
@limiter.limit("10/minute")
async def search():
    ...
```

**SQL Injection защита**:
- Использовать SQLAlchemy ORM → автоматическая защита
- Никогда не конкатенировать SQL строки вручную

**XSS защита**:
- React автоматически экранирует все значения
- Никогда не использовать `dangerouslySetInnerHTML` без sanitization

---

## 9. DOCKER COMPOSE КОНФИГУРАЦИЯ

### 9.1 Файл docker-compose.yml

```yaml
version: '3.8'

services:
  mssql:
    image: mcr.microsoft.com/mssql/server:2022-latest
    environment:
      ACCEPT_EULA: Y
      SA_PASSWORD: ${DB_PASSWORD}
      MSSQL_PID: Developer
    ports:
      - "1433:1433"
    volumes:
      - mssql_data:/var/opt/mssql
      - ./database:/docker-entrypoint-initdb.d
    networks:
      - app_network
    healthcheck:
      test: /opt/mssql-tools/bin/sqlcmd -S localhost -U sa -P ${DB_PASSWORD} -Q "SELECT 1"
      interval: 10s
      timeout: 3s
      retries: 10

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    networks:
      - app_network
    healthcheck:
      test: redis-cli ping
      interval: 5s
      timeout: 3s
      retries: 5

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    environment:
      DATABASE_URL: ${DATABASE_URL}
      REDIS_URL: redis://redis:6379
      SECRET_KEY: ${SECRET_KEY}
      ENCRYPTION_KEY: ${ENCRYPTION_KEY}
      BROKER_API_TOKEN: ${BROKER_API_TOKEN}
      BROKER_API_URL: ${BROKER_API_URL}
      OPENAI_API_KEY: ${OPENAI_API_KEY}
      ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY}
      TAVILY_API_KEY: ${TAVILY_API_KEY}
    ports:
      - "8000:8000"
    depends_on:
      mssql:
        condition: service_healthy
      redis:
        condition: service_healthy
    volumes:
      - ./backend:/app
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    networks:
      - app_network

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    environment:
      VITE_API_BASE_URL: http://backend:8000/api/v1
    ports:
      - "5173:5173"
    volumes:
      - ./frontend:/app
      - /app/node_modules
    command: npm run dev -- --host
    networks:
      - app_network

volumes:
  mssql_data:
  redis_data:

networks:
  app_network:
    driver: bridge
```

### 9.2 Файл .env (пример)

```env
# Database
DB_PASSWORD=YourStrongPassword123!
DATABASE_URL=mssql+pyodbc://sa:YourStrongPassword123!@mssql:1433/InvestmentPlatform?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes

# Redis
REDIS_URL=redis://redis:6379

# Security
SECRET_KEY=your-super-secret-jwt-key-change-this-in-production
ENCRYPTION_KEY=your-fernet-encryption-key-32-bytes

# Broker API
BROKER_API_TOKEN=your-broker-api-token
BROKER_API_URL=https://invest-public-api.tinkoff.ru/rest

# AI Providers
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
TAVILY_API_KEY=tvly-...
```

### 9.3 Backend Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    unixodbc \
    unixodbc-dev \
    curl \
    gnupg \
    && curl https://packages.microsoft.com/keys/microsoft.asc | apt-key add - \
    && curl https://packages.microsoft.com/config/debian/11/prod.list > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y msodbcsql18 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 9.4 Frontend Dockerfile

```dockerfile
FROM node:18-alpine

WORKDIR /app

# Install dependencies
COPY package.json package-lock.json ./
RUN npm ci

# Copy application
COPY . .

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host"]
```

---

## 10. ЭТАПЫ РЕАЛИЗАЦИИ

### ЭТАП 1: Инфраструктура (День 1)

**Задачи**:
1. Создать структуру проекта (backend, frontend, database)
2. Настроить Docker Compose
3. Создать .env файл с переменными окружения
4. Запустить MSSQL и Redis контейнеры
5. Применить SQL скрипты:
   - 01_create_tables.sql
   - 02_create_foreign_keys.sql
   - 03_insert_data.sql
   - migration_add_new_tables.sql
6. **Настроить UV** для управления Python пакетами:
   ```bash
   # Установить UV
   curl -LsSf https://astral.sh/uv/install.sh | sh
   
   # В директории backend/
   uv init
   uv python install 3.11
   ```
7. Создать `pyproject.toml` с зависимостями (вместо requirements.txt)
8. Настроить Backend: config.py, database.py
9. Настроить Frontend: package.json, vite.config.ts, tsconfig.json

**Критерий готовности**:
- `docker-compose up` запускает все сервисы
- UV установлен и настроен
- Backend зависимости управляются через UV
- Backend отвечает на `GET /api/v1/health` → 200 OK
- Frontend отображает базовую страницу на localhost:5173

---

## 10.1 УПРАВЛЕНИЕ ПАКЕТАМИ PYTHON ЧЕРЕЗ UV

### 10.1.1 Что такое UV

**UV** — современный, быстрый менеджер пакетов Python (замена pip, poetry, pipenv).

**Преимущества**:
- ⚡ **В 10-100 раз быстрее** чем pip
- 🔒 **Детерминированные сборки** через `uv.lock`
- 📦 **Управление версиями Python** (не нужен pyenv)
- 🎯 **Совместим с pip** (можно устанавливать любые пакеты)

**Официальный сайт**: https://docs.astral.sh/uv/

### 10.1.2 Установка UV

```bash
# Linux/macOS
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# Проверка
uv --version
```

### 10.1.3 Настройка проекта

**В директории `backend/`**:

1. **Инициализация**:
```bash
cd backend
uv init
```

Это создаст `pyproject.toml`:
```toml
[project]
name = "investment-platform-backend"
version = "0.1.0"
description = "Аналитическая платформа управления портфелями"
requires-python = ">=3.11"
dependencies = []

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

2. **Указать версию Python**:
```bash
uv python install 3.11
uv python pin 3.11
```

Создаст файл `.python-version` с содержимым `3.11`.

3. **Добавить зависимости**:

**ВАЖНО**: Используем `uv add`, НЕ `pip install`!

```bash
# FastAPI и сервер
uv add fastapi uvicorn[standard] python-multipart

# Database
uv add sqlalchemy pyodbc alembic

# Redis
uv add redis

# Validation
uv add pydantic pydantic-settings

# Authentication
uv add "python-jose[cryptography]" "passlib[bcrypt]"

# HTTP Client
uv add httpx

# Tinkoff Invest SDK
uv add tinkoff-investments

# LangChain + LangGraph (AI Agent)
uv add langchain langchain-openai langchain-anthropic langchain-community langgraph

# Web Search
uv add tavily-python

# Encryption
uv add cryptography
```

После каждого `uv add` автоматически обновляется:
- `pyproject.toml` (список зависимостей)
- `uv.lock` (точные версии всех пакетов и их зависимостей)

4. **Итоговый `pyproject.toml`**:

```toml
[project]
name = "investment-platform-backend"
version = "0.1.0"
description = "Аналитическая платформа управления портфелями с AI-агентом"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.110.0",
    "uvicorn[standard]>=0.27.0",
    "python-multipart>=0.0.9",
    "sqlalchemy>=2.0.27",
    "pyodbc>=5.0.1",
    "alembic>=1.13.1",
    "redis>=5.0.1",
    "pydantic>=2.6.1",
    "pydantic-settings>=2.2.1",
    "python-jose[cryptography]>=3.3.0",
    "passlib[bcrypt]>=1.7.4",
    "httpx>=0.27.0",
    "tinkoff-investments>=0.2.0",
    "langchain>=0.1.0",
    "langchain-openai>=0.0.5",
    "langchain-anthropic>=0.1.1",
    "langchain-community>=0.0.20",
    "langgraph>=0.0.20",
    "tavily-python>=0.3.0",
    "cryptography>=42.0.0"
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.uv]
dev-dependencies = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "black>=24.0.0",
    "ruff>=0.2.0"
]
```

### 10.1.4 Использование UV в разработке

**Установка всех зависимостей**:
```bash
uv sync
```

Это:
- Читает `uv.lock`
- Устанавливает точно те версии, которые зафиксированы
- Создаёт виртуальное окружение в `.venv/`

**Запуск Python с зависимостями**:
```bash
# Вместо: python main.py
uv run python app/main.py

# Или активировать окружение
source .venv/bin/activate  # Linux/macOS
.venv\Scripts\activate     # Windows
python app/main.py
```

**Запуск FastAPI сервера**:
```bash
uv run uvicorn app.main:app --reload
```

**Добавление новой зависимости**:
```bash
uv add <package-name>
```

**Обновление зависимостей**:
```bash
uv lock --upgrade
uv sync
```

**Удаление зависимости**:
```bash
uv remove <package-name>
```

### 10.1.5 Docker интеграция с UV

**Backend Dockerfile** (обновлённый):

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Установить UV
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Установить системные зависимости для MSSQL
RUN apt-get update && apt-get install -y \
    gcc g++ unixodbc unixodbc-dev curl gnupg \
    && curl https://packages.microsoft.com/keys/microsoft.asc | apt-key add - \
    && curl https://packages.microsoft.com/config/debian/11/prod.list > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y msodbcsql18 \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# Скопировать файлы зависимостей
COPY pyproject.toml uv.lock ./

# Установить зависимости через UV
RUN uv sync --frozen --no-dev

# Скопировать приложение
COPY . .

EXPOSE 8000

# Запустить через UV
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Преимущества в Docker**:
- `uv sync --frozen` — быстрая установка без пересборки lock-файла
- Кэширование слоёв Docker (зависимости меняются реже чем код)
- Детерминированные сборки (всегда одни и те же версии)

---

### ЭТАП 2: Авторизация (День 2)

**Backend**:
1. Создать модель Employee (SQLAlchemy)
2. Создать схемы: UserLogin, TokenResponse, UserResponse (Pydantic)
3. Реализовать AuthService:
   - `authenticate_user()`: проверка логина/пароля
   - `create_access_token()`: генерация JWT
   - `get_current_user()`: декодирование токена и получение пользователя
4. Создать эндпоинты:
   - POST /auth/login
   - GET /auth/me
5. Настроить middleware для проверки JWT

**Frontend**:
1. Создать authStore (Zustand) с методами login(), logout()
2. Создать LoginForm компонент
3. Создать ProtectedRoute компонент
4. Настроить Axios interceptors (добавление токена, обработка 401)
5. Создать роутинг: /login, /

**Критерий готовности**:
- Пользователь может войти с тестовым логином/паролем
- Токен сохраняется в localStorage
- Неавторизованные запросы перенаправляются на /login
- Токен автоматически добавляется к каждому запросу

---

### ЭТАП 3: Интеграция Broker API + Кэширование (День 3-4)

**Backend**:
1. Создать BrokerApiService:
   - `search_instruments(query)`: поиск инструментов
   - `get_fundamentals(uid)`: получение фундаментальных данных
   - `get_current_price(uid)`: получение текущей цены
2. Создать CacheService:
   - `get(key)`, `set(key, value, ttl)`, `delete(key)`
   - `get_or_fetch(key, fetcher, ttl)`
3. Интеграция с Tinkoff Invest API (или MOEX)
4. Создать эндпоинты:
   - GET /instruments/search?q=...
   - GET /instruments/{uid}/fundamentals
   - GET /instruments/{uid}/price
   - POST /instruments/{uid}/refresh
5. Логирование в ApiRequestLog

**Frontend**:
1. Создать InstrumentSearch компонент
2. Создать InstrumentCard компонент
3. Создать FundamentalsPanel компонент
4. Хук useInstrumentSearch (TanStack Query)
5. Хук useInstrumentData (TanStack Query)

**Критерий готовности**:
- Поиск "SBER" возвращает результаты
- Клик на результат открывает карточку инструмента
- Фундаментальные данные загружаются и кэшируются
- Ручное обновление (refresh) инвалидирует кэш
- В Redis видны ключи `instrument:*:*`

---

### ЭТАП 4: Управление портфелями (День 5-6)

**Backend**:
1. Создать модели Portfolio, PortfolioPosition (SQLAlchemy)
2. Создать схемы Portfolio*, Position* (Pydantic)
3. Создать PortfolioRepository:
   - CRUD методы для портфелей
   - CRUD методы для позиций
4. Создать PortfolioService:
   - `get_portfolios()`
   - `create_portfolio()`
   - `add_position()`
   - `update_position()`
   - `delete_position()`
5. Создать эндпоинты:
   - GET/POST /portfolios
   - GET/PUT/DELETE /portfolios/{id}
   - GET/POST /portfolios/{id}/positions
   - PUT/DELETE /portfolios/{id}/positions/{pos_id}

**Frontend**:
1. Создать PortfolioList компонент
2. Создать PortfolioCard компонент
3. Создать PortfolioDetailPage
4. Создать PositionTable компонент
5. Создать AddPositionModal
6. Хуки usePortfolios, usePortfolioPositions

**Критерий готовности**:
- Аналитик может создать портфель
- Аналитик может добавить позицию (с InstrumentSearch)
- Позиции отображаются в таблице
- Можно редактировать/удалять позиции

---

### ЭТАП 5: Аналитика портфеля (День 7-8)

**Backend**:
1. Создать AnalyticsService:
   - `calculate_portfolio_metrics(portfolio_id)`
   - `calculate_risk_metrics(portfolio_id)`
2. Реализовать логику расчёта:
   - Получить позиции → получить цены → рассчитать P&L
   - Рассчитать распределение по типам/секторам
   - Рассчитать beta портфеля
3. Кэширование аналитики (TTL 10 мин)
4. Создать эндпоинты:
   - GET /portfolios/{id}/analytics
   - GET /portfolios/{id}/risk

**Frontend**:
1. Создать AnalyticsPanel компонент
2. Создать PerformanceChart (Recharts LineChart)
3. Создать AllocationPieChart × 2 (по типам, по секторам)
4. Создать RiskHeatmap (Recharts Treemap)
5. Доработать PositionTable: сортировка, поиск, экспорт
6. Хук usePortfolioAnalytics

**Критерий готовности**:
- Аналитика рассчитывается корректно
- Все 4 вида визуализации отображаются:
  * График доходности
  * Pie charts распределения
  * Тепловая карта рисков
  * Таблица позиций
- Аналитика кэшируется и обновляется при изменении позиций

---

### ЭТАП 6: AI Ассистент (День 9-11)

**Backend**:
1. Установить зависимости:
   ```
   langchain==0.1.0
   langchain-openai==0.0.5
   langchain-anthropic==0.1.1
   langchain-community==0.0.20
   langgraph==0.0.20
   ```

2. Создать модели AiChatSession, AiChatMessage, AiConfiguration

3. Реализовать **инструменты (Tools)** для агента:
   - `get_instrument_fundamentals(uid)` → вызов BrokerApiService
   - `get_instrument_price(uid)` → получение цены
   - `search_instruments(query)` → поиск инструментов
   - `get_portfolio_analytics(portfolio_id)` → аналитика портфеля
   - `search_web(query)` → поиск через Tavily
   - `calculate_metrics(metric_type, data)` → расчёт метрик

4. Построить **LangGraph State Graph**:
   - Узлы: agent_node (LLM), tools_node (выполнение инструментов), response_node (ответ)
   - Рёбра: agent → tools → agent → response
   - Условная логика: нужны ли инструменты или можно ответить сразу

5. Реализовать AiService:
   - `_init_llm()` — инициализация LangChain LLM (OpenAI/Claude/Ollama)
   - `_init_tools()` — создание списка LangChain Tools
   - `_build_graph()` — построение LangGraph workflow
   - `send_message()` — основной метод с запуском графа
   - `analyze_instrument()`, `analyze_portfolio()` — быстрые анализы

6. Создать эндпоинты:
   - POST /ai/sessions
   - GET /ai/sessions (список сессий пользователя)
   - GET /ai/sessions/{id}/messages
   - POST /ai/sessions/{id}/messages
   - POST /ai/quick/analyze-instrument
   - POST /ai/quick/analyze-portfolio

**Frontend**:
1. Создать AiChatWindow компонент
2. Создать MessageList, MessageBubble, MessageInput
3. Создать QuickAnalysisButton
4. Хук useAiChat
5. Интеграция кнопок "Спросить AI" на карточках портфелей/инструментов

**Критерий готовности**:
- AI агент использует LangChain + LangGraph
- Агент корректно вызывает инструменты (tools)
- Агент может цепочкой вызывать несколько инструментов
- История сообщений сохраняется и отображается
- Быстрый анализ работает из карточек
- Переключение между провайдерами (OpenAI/Claude/Ollama) работает
- AI помнит контекст разговора
- **Тестовый сценарий**:
  * Пользователь: "Проанализируй портфель 5"
  * Агент вызывает: get_portfolio_analytics(5)
  * Агент анализирует данные и отвечает
  * Пользователь: "А что с рисками?"
  * Агент помнит контекст (портфель 5) и отвечает про риски
  * Пользователь: "Стоит ли увеличить долю Сбербанка?"
  * Агент вызывает: search_instruments("Сбербанк"), get_instrument_fundamentals(uid)
  * Агент даёт рекомендацию на основе реальных данных

---

### ЭТАП 7: Админ-панель (День 12-13)

**Backend**:
1. Создать эндпоинты (с `require_admin`):
   - CRUD /admin/users
   - CRUD /admin/clients
   - GET/PUT /admin/ai/config
   - GET/PUT /admin/settings
2. Реализовать шифрование API ключей (Fernet)

**Frontend**:
1. Создать UsersManagementPage (таблица + модальные окна CRUD)
2. Создать ClientsManagementPage
3. Создать AiConfigPage (форма с выбором провайдера, API ключи, промпт)
4. Роутинг с ProtectedRoute (requiredRole="Администратор")

**Критерий готовности**:
- Админ может создавать/редактировать/удалять пользователей
- Админ может настраивать AI (провайдер, модель, промпт, API ключи)
- Аналитики НЕ имеют доступа к админ-панели (403)

---

### ЭТАП 8: Отчёты и доработка UI (День 14-15)

**Backend**:
1. Опционально: генерация PDF/Excel отчётов
2. Эндпоинты:
   - GET /reports/portfolio/{id}
   - GET /reports/client/{id}

**Frontend**:
1. Доработка UI:
   - Единый стиль для всех компонентов
   - Responsive дизайн
   - Анимации (fade-in, transitions)
2. Экспорт таблиц в CSV/Excel
3. Скачивание графиков как PNG
4. Header, Sidebar, Layout
5. Error boundaries
6. Loading states (спиннеры, скелетоны)

**Критерий готовности**:
- UI выглядит профессионально
- Всё работает на мобильных устройствах
- Экспорт данных работает

---

### ЭТАП 9: Тестирование и оптимизация (День 16-17)

**Backend**:
1. Unit-тесты для сервисов (pytest)
2. Интеграционные тесты для API
3. Оптимизация запросов к БД (индексы, eager loading)
4. Мониторинг cache hit rate

**Frontend**:
1. E2E тесты (Playwright/Cypress) — опционально
2. Проверка производительности (React DevTools Profiler)
3. Оптимизация bundle size (code splitting)

**Критерий готовности**:
- Покрытие тестами > 50%
- Нет критичных багов
- Производительность аналитики < 2 сек

---

### ЭТАП 10: Деплой и документация (День 18)

**Задачи**:
1. Production docker-compose.yml
2. Настройка production переменных окружения
3. HTTPS (если требуется)
4. Backup стратегия для БД
5. Документация API (FastAPI автогенерация → /docs)
6. README с инструкциями по запуску

**Критерий готовности**:
- Система развернута
- Документация готова

---

## 11. ТРЕБОВАНИЯ К КОДУ

### 11.1 Общие принципы

**БЕЗ КОММЕНТАРИЕВ**:
- Код должен быть самодокументируемым
- Названия переменных/функций говорящие
- Комментарии только для сложной бизнес-логики

**ООП**:
- Backend: классы для сервисов, репозиториев
- Инкапсуляция логики в методы классов

**DRY (Don't Repeat Yourself)**:
- Вынос повторяющегося кода в функции/методы
- Базовые классы (BaseRepository, BaseService)
- Утилиты (formatters, calculations)

**Безопасность**:
- Валидация всех входных данных (Pydantic)
- Хэширование паролей (bcrypt)
- Шифрование API ключей (Fernet)
- SQL injection защита (ORM)
- XSS защита (React auto-escaping)

**Маппинг**:
- Всегда маппить DB модели в Pydantic схемы
- Никогда не возвращать DB модели напрямую

### 11.2 Backend (Python)

**Стиль кода**: PEP 8

**Структура классов**:
```python
class PortfolioService:
    def __init__(self, repository: PortfolioRepository, broker_service: BrokerApiService):
        self.repository = repository
        self.broker_service = broker_service

    async def calculate_analytics(self, portfolio_id: int) -> PortfolioAnalytics:
        positions = await self.repository.get_positions(portfolio_id)
        # логика расчёта
        return PortfolioAnalytics(...)
```

**Типизация**:
- Использовать type hints везде
- Pydantic для валидации входных данных

**Обработка ошибок**:
```python
if not portfolio:
    raise NotFoundException(detail="Portfolio not found")
```

### 11.3 Frontend (TypeScript)

**Стиль кода**: ESLint + Prettier

**Структура компонентов**:
```typescript
interface PortfolioCardProps {
  portfolio: Portfolio;
  analytics?: PortfolioAnalytics;
}

export const PortfolioCard: React.FC<PortfolioCardProps> = ({ portfolio, analytics }) => {
  const navigate = useNavigate();

  const handleClick = () => {
    navigate(`/portfolios/${portfolio.id}`);
  };

  return <Card onClick={handleClick}>...</Card>;
};
```

**Хуки**:
```typescript
const usePortfolioAnalytics = (portfolioId: number) => {
  return useQuery({
    queryKey: ['portfolios', portfolioId, 'analytics'],
    queryFn: () => fetchAnalytics(portfolioId),
    staleTime: 10 * 60 * 1000
  });
};
```

---

## 12. ГЛОССАРИЙ

- **uid** — Уникальный идентификатор инструмента в API брокера
- **figi** — Financial Instrument Global Identifier
- **isin** — International Securities Identification Number
- **TTL** — Time To Live (время жизни кэша в Redis)
- **P&L** — Profit and Loss (прибыль и убытки)
- **beta** — Коэффициент бета (волатильность относительно рынка)
- **DRY** — Don't Repeat Yourself (не повторяйся)
- **SPA** — Single Page Application
- **RBAC** — Role-Based Access Control

---

## 13. КРИТИЧЕСКИЕ МОМЕНТЫ ДЛЯ ВНИМАНИЯ

### 13.1 История транзакций НЕ нужна
- **НЕ создавать** таблицу PortfolioTransactions
- Портфель содержит только текущие позиции
- История изменений НЕ отслеживается

### 13.2 AI контекст
- При каждом запросе к AI передаётся **ВСЯ** история сообщений сессии
- Это критично для понимания контекста
- Пример: "Как дела у Сбербанка?" → "А что с дивидендами?" — AI должен понимать, что речь о Сбербанке

### 13.3 Кэширование
- **Всё** кэшируется в Redis
- TTL строго соблюдается (5 мин для данных, 10 мин для аналитики)
- Инвалидация кэша при изменении данных

### 13.4 Разделение ролей
- Администратор: полный доступ
- Аналитик: всё кроме админ-панели
- Проверка прав на **каждом** защищённом эндпоинте

### 13.5 Визуализация
- **Обязательно** реализовать все 4 типа:
  1. График доходности
  2. Pie charts распределения
  3. Тепловая карта рисков
  4. Таблица с сортировкой
- Использовать Recharts или Chart.js

---

## ЗАКЛЮЧЕНИЕ

Данное техническое задание содержит полную спецификацию для разработки аналитической платформы. Следование этим требованиям гарантирует создание работающей, безопасной и производительной системы.

**Ключевые принципы**:
1. Нет истории транзакций — только текущие позиции
2. AI помнит весь контекст чата
3. Всё кэшируется в Redis (5-10 мин TTL)
4. Обязательные 4 типа визуализации
5. Строгое разделение ролей (RBAC)
6. Безопасность на всех уровнях

**Следуйте этапам последовательно** — тестируйте каждый этап перед переходом к следующему.

Удачи в разработке!
