# Техническое задание: RiskNova — Аналитическая Инвестиционная Платформа

**Версия:** 1.0  
**Дата:** 2025  
**Статус:** Draft

---

## Содержание

1. [Общее описание](#1-общее-описание)
2. [Стек технологий](#2-стек-технологий)
3. [Архитектура системы](#3-архитектура-системы)
4. [Роли и права доступа](#4-роли-и-права-доступа)
5. [Авторизация и аутентификация](#5-авторизация-и-аутентификация)
6. [Модули фронтенда](#6-модули-фронтенда)
7. [Backend API](#7-backend-api)
8. [Интеграция с T-Invest API](#8-интеграция-с-t-invest-api)
9. [База данных](#9-база-данных)
10. [Кэширование (Redis)](#10-кэширование-redis)
11. [AI-Агент](#11-ai-агент)
12. [Отчёты](#12-отчёты)
13. [Инфраструктура и деплой](#13-инфраструктура-и-деплой)
14. [Требования к коду](#14-требования-к-коду)
15. [Нефункциональные требования](#15-нефункциональные-требования)

---

## 1. Общее описание

**RiskNova** — веб-приложение для инвестиционного анализа, предоставляющее аналитикам и администраторам инструменты для работы с эмитентами, финансовыми инструментами, клиентскими портфелями, генерации отчётов и взаимодействия с AI-агентом.

Платформа интегрируется с T-Invest API (T-Bank) через официальный Python SDK `t_tech.invest` для получения котировок, исторических данных, информации по инструментам и работы в режиме Sandbox или боевого контура.

### Ключевые характеристики

- SPA-поведение без перезагрузок страницы
- Ролевая модель доступа (Аналитик / Администратор)
- Поддержка двух контуров T-Invest API: Sandbox и Production
- Генерация отчётов в форматах PDF, XLSX и отображение на странице
- Полноэкранный чат с AI-аналитиком с историей сессий
- Адаптивный интерфейс (Desktop, Tablet, Mobile)

---

## 2. Стек технологий

### Frontend

| Компонент | Технология |
|---|---|
| Язык | TypeScript |
| Фреймворк | React 18+ |
| Роутинг | React Router v6 |
| Состояние | Zustand или Redux Toolkit |
| UI-компоненты | shadcn/ui + Tailwind CSS |
| Графики | Recharts или TradingView Lightweight Charts |
| HTTP-клиент | Axios + React Query (TanStack Query) |
| Формы | React Hook Form + Zod |
| Таблицы | TanStack Table |
| Экспорт PDF на клиенте | — (генерация на сервере) |

### Backend

| Компонент | Технология |
|---|---|
| Язык | Python 3.12+ |
| Фреймворк | FastAPI |
| ORM | SQLAlchemy 2.x (async) |
| Миграции | Alembic |
| Менеджер пакетов | uv |
| Виртуальное окружение | venv (управляется через uv) |
| Валидация | Pydantic v2 |
| Авторизация | JWT (python-jose) + bcrypt |
| Генерация PDF | WeasyPrint или ReportLab |
| Генерация XLSX | openpyxl |
| T-Invest SDK | `t_tech.invest` (t-tech-investments) |
| AI-агент | LangChain + LangGraph |
| Веб-поиск (AI) | Tavily API (`langchain-community`) |
| Логирование | structlog |
| Тестирование | pytest + httpx |

### Инфраструктура

| Компонент | Технология |
|---|---|
| База данных | PostgreSQL 16 |
| Кэш | Redis 7 |
| Контейнеризация | Docker + Docker Compose |
| Reverse proxy | Nginx |
| Переменные окружения | .env + python-dotenv |

---

## 3. Архитектура системы

```
┌─────────────────────────────────────────────────────────┐
│                        Browser                          │
│              React SPA (TypeScript)                     │
└──────────────────────┬──────────────────────────────────┘
                       │ HTTPS / REST + SSE
┌──────────────────────▼──────────────────────────────────┐
│                       Nginx                             │
│          (reverse proxy + static files)                 │
└──────────┬───────────────────────────────────┬──────────┘
           │                                   │
┌──────────▼──────────┐             ┌──────────▼──────────┐
│   FastAPI Backend   │             │     FastAPI          │
│   (REST API)        │◄────────────│  (WebSocket / SSE   │
│                     │             │   для AI-чата)       │
└──────┬──────────────┘             └─────────────────────┘
       │
  ┌────┴──────────────────────────────────────┐
  │                                           │
┌─▼──────────┐  ┌────────┐  ┌──────────────┐ │
│ PostgreSQL │  │ Redis  │  │  T-Invest    │ │
│            │  │ Cache  │  │  gRPC API    │ │
└────────────┘  └────────┘  └──────────────┘ │
  └────────────────────────────────────────────┘
```

### Структура проекта

```
risknova/
├── frontend/
│   ├── src/
│   │   ├── api/              # axios-клиенты, хуки React Query
│   │   ├── components/       # переиспользуемые UI-компоненты
│   │   ├── features/         # модули по разделам (dashboard, issuers, ...)
│   │   ├── layouts/          # AppLayout, AuthLayout
│   │   ├── pages/            # страницы роутера
│   │   ├── store/            # Zustand-сторы
│   │   ├── types/            # TypeScript-типы
│   │   └── utils/            # helpers, formatters
│   ├── Dockerfile
│   └── package.json
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── endpoints/    # роуты FastAPI
│   │   │       └── dependencies/ # DI: auth, db, cache
│   │   ├── core/
│   │   │   ├── config.py         # Settings (pydantic BaseSettings)
│   │   │   ├── security.py       # JWT, хэширование паролей
│   │   │   └── logging.py        # structlog
│   │   ├── db/
│   │   │   ├── models/           # SQLAlchemy ORM-модели
│   │   │   ├── repositories/     # паттерн Repository
│   │   │   └── session.py        # async engine/session
│   │   ├── schemas/              # Pydantic-схемы (Request/Response)
│   │   ├── services/             # бизнес-логика
│   │   ├── integrations/
│   │   │   └── tinvest/          # обёртка над t_tech.invest SDK
│   │   └── main.py
│   ├── alembic/
│   ├── tests/
│   ├── pyproject.toml            # uv / PEP 517
│   ├── Dockerfile
│   └── .env.example
│
├── nginx/
│   └── nginx.conf
├── docker-compose.yml
└── docker-compose.override.yml   # dev-режим
```

---

## 4. Роли и права доступа

### Роли

| Роль | Описание |
|---|---|
| `analyst` | Базовый пользователь. Полный доступ к аналитическому функционалу. |
| `admin` | Расширенный доступ. Включает всё, что доступно аналитику, плюс административный раздел. |

### Матрица доступа

| Раздел | Аналитик | Администратор |
|---|---|---|
| Dashboard | ✅ | ✅ |
| Issuers (просмотр, карточки) | ✅ | ✅ |
| Instruments (просмотр, карточки) | ✅ | ✅ |
| Clients (просмотр, карточки) | ✅ | ✅ |
| AI Agent (чат) | ✅ | ✅ |
| Portfolios (просмотр, карточки) | ✅ | ✅ |
| Reports (просмотр, генерация) | ✅ | ✅ |
| Profile (свой профиль) | ✅ | ✅ |
| Admin → Управление пользователями | ❌ | ✅ |
| Admin → Управление платформой (CRUD) | ❌ | ✅ |
| Admin → Настройка AI-агента | ❌ | ✅ |
| Admin → Настройка T-Invest API | ❌ | ✅ |

---

## 5. Авторизация и аутентификация

### Механизм

- **Логин:** email + пароль
- **Токены:** Access Token (JWT, TTL: 30 мин) + Refresh Token (JWT, TTL: 7 дней)
- **Хранение на клиенте:** Access Token в памяти (in-memory), Refresh Token в `httpOnly` cookie
- **Хэширование паролей:** bcrypt (rounds: 12)

### Эндпоинты

```
POST /api/v1/auth/login          — получение токенов
POST /api/v1/auth/refresh        — обновление access token
POST /api/v1/auth/logout         — инвалидация refresh token
GET  /api/v1/auth/me             — данные текущего пользователя
```

### Поведение на фронте

- Все запросы к API включают `Authorization: Bearer <access_token>`
- При 401 — автоматический refresh через interceptor Axios
- После logout — редирект на `/login`
- Защищённые роуты проверяют роль через `PrivateRoute` компонент

---

## 6. Модули фронтенда

### Навигация (Sidebar)

Боковая панель с пунктами:

```
🏠 Dashboard
🏢 Issuers
📊 Instruments
👥 Clients
🤖 AI Agent
💼 Portfolios
📄 Reports
⚙️  Admin          ← только для admin
👤 Profile
```

---

### 6.1 Dashboard

**Назначение:** Главная сводная панель. Виджеты с ключевыми метриками и быстрым доступом к важному функционалу.

**Виджеты:**

| Виджет | Описание |
|---|---|
| Общая стоимость портфелей | Суммарная стоимость всех портфелей клиентов |
| Количество клиентов | Общее число клиентов в системе |
| Количество инструментов | Число отслеживаемых инструментов |
| Топ-5 инструментов по изменению цены | Таблица с gainers/losers за день |
| Последние отчёты | Список 5 последних созданных отчётов со ссылками |
| Быстрый поиск инструмента | Строка поиска по ISIN/тикеру с переходом на карточку |
| Статус T-Invest API | Индикатор доступности API (Sandbox / Production) |

---

### 6.2 Issuers (Эмитенты)

**Список (таблица):**

| Колонка | Описание |
|---|---|
| Название | Полное наименование эмитента |
| Тикер | Основной тикер |
| Сектор | Отрасль |
| Страна | Страна регистрации |
| Кол-во инструментов | Сколько инструментов связано |
| Действия | Кнопка "Открыть карточку" |

Функции: поиск, фильтр по сектору/стране, сортировка по колонкам, пагинация.

**Карточка эмитента (`/issuers/:id`):**

- Основная информация: полное название, тикер, ISIN, страна, отрасль, описание, сайт
- Финансовые мультипликаторы: P/E, P/B, EV/EBITDA, ROE, Debt/Equity, Dividend Yield (рассчитываются на бэке)
- Список связанных инструментов (таблица с переходом на карточку инструмента)
- График динамики основного инструмента (свечи, период на выбор: 1D / 1W / 1M / 3M / 1Y)
- Новостная лента по эмитенту (опционально, если доступно через API)

---

### 6.3 Instruments (Инструменты)

**Список (таблица):**

| Колонка | Описание |
|---|---|
| Название | Полное наименование |
| Тикер | Тикер инструмента |
| FIGI | Идентификатор FIGI |
| Тип | Акция / Облигация / ETF / Фонд |
| Последняя цена | Текущая котировка |
| Изменение за день | Дельта в % |
| Эмитент | Ссылка на карточку эмитента |

Функции: поиск по названию/тикеру/FIGI/ISIN, фильтр по типу инструмента, сортировка.

**Карточка инструмента (`/instruments/:figi`):**

- Основная информация: название, тикер, FIGI, ISIN, тип, эмитент (ссылка), биржа, валюта
- Интерактивный график котировок:
  - Типы: свечной (Candlestick), линейный
  - Периоды: 1D, 1W, 1M, 3M, 6M, 1Y
  - Объём (Volume bars под графиком)
- Текущая цена, изменение за день (₽ и %)
- Мультипликаторы (для акций): P/E, P/S, P/B, EV/EBITDA, ROE, Beta
- Для акций — дивиденды: таблица выплат (дата, размер, тип), Dividend Yield
- Для облигаций — купоны: размер купона, частота, НКД, дата погашения, доходность к погашению (YTM)
- Для ETF/Фондов: состав (если доступно), комиссия управления
- Кнопка "Добавить в портфель" (выбор портфеля из списка)

---

### 6.4 Clients (Клиенты)

**Список (таблица):**

| Колонка | Описание |
|---|---|
| ФИО | Полное имя клиента |
| Email | Контактный email |
| Телефон | Номер телефона |
| Кол-во портфелей | Число портфелей клиента |
| Общая стоимость | Суммарная стоимость всех портфелей |
| Дата регистрации | Дата добавления в систему |

Функции: поиск по имени/email, сортировка, пагинация. Кнопки: "Добавить клиента", "Редактировать", "Удалить".

**Карточка клиента (`/clients/:id`):**

- Персональные данные: ФИО, email, телефон, дата рождения, заметки
- Риск-профиль: Conservative / Moderate / Aggressive (выбирается вручную)
- Список портфелей клиента: таблица с переходом на карточку каждого портфеля
- Сводная статистика: общая стоимость, прибыль/убыток за период, аллокация по типам активов (pie chart)
- Кнопка "Создать портфель" для данного клиента

---

### 6.5 AI Agent (ИИ-Агент)

**Интерфейс:** Полноэкранный чат, разделённый на две зоны:
- **Левая панель** (260px): история диалогов, кнопка "Новый чат"
- **Правая зона**: область диалога + поле ввода

**Функционал:**

- Создание нового чата (новая сессия)
- Список прошлых чатов с датой и превью первого сообщения
- Переключение между чатами без потери истории
- Удаление чата
- Переименование чата
- Поддержка markdown в ответах агента (рендеринг `react-markdown`)
- Индикатор печати (typing indicator) во время генерации ответа
- Стриминг ответа (SSE или WebSocket)
- Контекст платформы: агент имеет доступ к системному промпту, настроенному администратором
- Кнопка "Копировать" для каждого сообщения агента

**Хранение истории:** Все чаты хранятся в PostgreSQL, привязаны к пользователю.

---

### 6.6 Portfolios (Портфели)

**Список (таблица):**

| Колонка | Описание |
|---|---|
| Название | Имя портфеля |
| Клиент | ФИО клиента (ссылка на карточку) |
| Стоимость | Текущая рыночная стоимость |
| Прибыль/Убыток | В рублях и % |
| Кол-во позиций | Количество активов |
| Дата создания | |

**Карточка портфеля (`/portfolios/:id`):**

- Заголовок: название, клиент, даты, описание
- Сводка: текущая стоимость, вложенная сумма, P&L (абс. и %), доходность годовых
- Аллокация по типам активов: pie chart (акции / облигации / ETF / деньги)
- Таблица позиций:
  - Инструмент (ссылка на карточку инструмента)
  - Тикер, FIGI
  - Количество лотов
  - Средняя цена покупки
  - Текущая цена
  - Стоимость позиции
  - P&L позиции (₽ и %)
  - Доля в портфеле (%)
- Кнопки: "Добавить позицию", "Удалить позицию", "Редактировать портфель"
- Кнопка **"Создать отчёт"** → открывает модальное окно с выбором параметров отчёта

---

### 6.7 Reports (Отчёты)

**Список (таблица):**

| Колонка | Описание |
|---|---|
| Название | Название отчёта |
| Портфель | Ссылка на портфель |
| Клиент | Ссылка на клиента |
| Тип | Сводный / Детальный / По инструменту |
| Период | Дата начала — дата конца |
| Создан | Дата создания |
| Формат | PDF / XLSX / На странице |
| Действия | Скачать, Просмотреть, Удалить |

**Генерация отчёта** (из портфеля или через кнопку "Создать"):

Модальное окно с параметрами:
- Выбор портфеля
- Тип отчёта: Сводный / Детальный / Транзакционный
- Период: дата от — до
- Формат вывода: PDF, XLSX, На странице

**Содержание сгенерированного отчёта:**

1. Обложка: название отчёта, период, клиент, портфель, дата генерации
2. Исполнительное резюме: итоговые показатели портфеля
3. Состав портфеля: таблица позиций на дату конца периода
4. Динамика стоимости: график изменения стоимости за период
5. P&L по каждой позиции
6. Аллокация активов (таблица + структура в %)
7. Дивиденды / купоны за период (если есть)

---

### 6.8 Profile (Профиль)

- Просмотр и редактирование личных данных: ФИО, email
- Смена пароля (текущий + новый + подтверждение)
- Отображение роли пользователя
- Настройки интерфейса: тема (Light / Dark), язык (RU / EN — опционально)

---

### 6.9 Admin Panel (только для Администратора)

Раздел `/admin` с подразделами:

#### Управление пользователями

- Таблица пользователей: имя, email, роль, статус (активен/заблокирован), дата создания
- CRUD: создать пользователя, редактировать, сменить роль, заблокировать/разблокировать, удалить
- Сброс пароля пользователя

#### Управление платформой

- CRUD для эмитентов (ручное добавление/редактирование)
- CRUD для клиентов
- CRUD для портфелей
- Просмотр всех отчётов с возможностью удаления

#### Настройка T-Invest API

- Переключение контура: **Sandbox** / **Production** (переключатель с подтверждением)
- Поле для ввода API-токена (значение маскируется, хранится зашифрованным)
- Кнопка "Проверить подключение" — тест вызова `get_accounts()` с выводом статуса
- Текущий статус подключения (последняя проверка, код ответа)

#### Настройка AI-Агента

- Выбор провайдера: OpenAI / Anthropic / YandexGPT / Custom (поле base_url)
- Выбор модели (dropdown с моделями выбранного провайдера или ручной ввод)
- Поле для API-ключа провайдера (маскируется)
- Редактирование системного промпта (textarea с подсветкой, предпросмотр)
- Настройки: Temperature, Max Tokens, Top-P
- Кнопка "Проверить агента" — тест с тестовым запросом, вывод ответа
- История изменений промпта (версионирование)

---

## 7. Backend API

### Структура роутов

```
/api/v1/
├── auth/
│   ├── POST   login
│   ├── POST   refresh
│   ├── POST   logout
│   └── GET    me

├── users/
│   ├── GET    /                  (admin)
│   ├── POST   /                  (admin)
│   ├── GET    /:id               (admin)
│   ├── PUT    /:id               (admin)
│   └── DELETE /:id               (admin)

├── issuers/
│   ├── GET    /
│   ├── POST   /                  (admin)
│   ├── GET    /:id
│   ├── PUT    /:id               (admin)
│   └── DELETE /:id               (admin)

├── instruments/
│   ├── GET    /
│   ├── GET    /:figi
│   ├── GET    /:figi/candles     ?from=&to=&interval=
│   ├── GET    /:figi/dividends   (для акций)
│   ├── GET    /:figi/coupons     (для облигаций)
│   └── POST   /search            { query: string }

├── clients/
│   ├── GET    /
│   ├── POST   /
│   ├── GET    /:id
│   ├── PUT    /:id
│   └── DELETE /:id

├── portfolios/
│   ├── GET    /
│   ├── POST   /
│   ├── GET    /:id
│   ├── PUT    /:id
│   ├── DELETE /:id
│   ├── GET    /:id/positions
│   ├── POST   /:id/positions
│   ├── PUT    /:id/positions/:pos_id
│   └── DELETE /:id/positions/:pos_id

├── reports/
│   ├── GET    /
│   ├── POST   /generate
│   ├── GET    /:id
│   ├── GET    /:id/download      ?format=pdf|xlsx
│   └── DELETE /:id

├── ai/
│   ├── GET    /chats
│   ├── POST   /chats
│   ├── GET    /chats/:id
│   ├── PUT    /chats/:id
│   ├── DELETE /chats/:id
│   └── POST   /chats/:id/messages   (SSE stream)

├── admin/
│   ├── GET    /settings
│   ├── PUT    /settings
│   ├── POST   /settings/test-tinvest
│   ├── GET    /settings/ai
│   ├── PUT    /settings/ai
│   └── POST   /settings/ai/test

└── market/
    ├── GET    /last-prices        ?figi[]=...
    └── GET    /status             (статус T-Invest API)
```

### Общие принципы API

- Все ответы оборачиваются в единый конверт:
  ```json
  {
    "data": { ... },
    "meta": { "page": 1, "total": 100, "per_page": 20 }
  }
  ```
- Ошибки:
  ```json
  {
    "error": {
      "code": "NOT_FOUND",
      "message": "Instrument not found",
      "details": {}
    }
  }
  ```
- Пагинация: query-параметры `page`, `per_page` (default: 20, max: 100)
- Сортировка: `sort_by`, `sort_order` (`asc` | `desc`)
- Поиск: `search` (полнотекстовый поиск по основным полям)

---

## 8. Интеграция с T-Invest API

### Архитектурная основа SDK

SDK `t-tech-investments` построен на протоколе **gRPC**, что обеспечивает строгую типизацию и высокую производительность. Начиная с версии `0.3.x` единственный корректный namespace для импорта — `t_tech.invest`. Устаревший `tinkoff.invest` не использовать.

Для работы с платформой используется `AsyncClient` — асинхронный клиент, обязательный для всех I/O операций в FastAPI. Синхронный `Client` допустим только в скриптах и тестах.

### Сервисы SDK

| Сервис | Класс в SDK | Назначение |
|---|---|---|
| Инструменты | `InstrumentsService` | Справочник, дивиденды, купоны, фундаментал, мультипликаторы |
| Рыночные данные | `MarketDataService` | Свечи, последние цены, стакан, торговые статусы |
| Сигналы | `SignalsService` | Торговые рекомендации, технические сигналы T-Bank |
| Пользователи | `UsersService` | Проверка соединения через `get_accounts()` |

### Структура интеграционного слоя

```
app/integrations/tinvest/
├── client_factory.py          # фабрика AsyncClient, управление контуром
├── instruments_service.py     # InstrumentsService: поиск, дивиденды, купоны, фундаментал
├── market_data_service.py     # MarketDataService: свечи, цены, стакан
├── signals_service.py         # SignalsService: торговые сигналы
├── mappers.py                 # Quotation/MoneyValue → Decimal, DTO-маппинг
└── exceptions.py              # иерархия ошибок SDK → внутренние исключения
```

### Фабрика клиента

```python
# app/integrations/tinvest/client_factory.py
from t_tech.invest import AsyncClient
from t_tech.invest.constants import INVEST_GRPC_API, INVEST_GRPC_API_SANDBOX
from app.core.config import settings

class TInvestClientFactory:
    def get_target(self) -> str:
        return INVEST_GRPC_API_SANDBOX if settings.tinvest_use_sandbox else INVEST_GRPC_API

    def create_client(self) -> AsyncClient:
        return AsyncClient(
            token=settings.tinvest_token,
            target=self.get_target()
        )
```

### Паттерн: массовая загрузка и uid-маппинг

При первичном заполнении БД или обновлении справочника инструментов используется `shares()` / `bonds()` для получения `uid`, который затем сохраняется в таблицу `financial_instruments` (отдельное поле `tinvest_uid`). Это необходимо для последующих вызовов фундаментальных методов.

```python
# app/integrations/tinvest/instruments_service.py
from t_tech.invest import AsyncClient
from t_tech.invest.schemas import GetDividendsRequest
from t_tech.invest.utils import quotation_to_decimal
from datetime import datetime, timedelta

async def build_ticker_uid_map(client: AsyncClient) -> dict[str, str]:
    """Строит маппинг ticker → uid для всех акций. Кэшируется на 6 часов."""
    response = await client.instruments.shares()
    return {s.ticker: s.uid for s in response.instruments}

async def get_dividends_for_instrument(
    client: AsyncClient,
    uid: str,
    months_back: int = 12,
    months_forward: int = 12
) -> list[dict]:
    """Получение дивидендного календаря через uid."""
    request = GetDividendsRequest(
        instrument_id=uid,
        from_=datetime.now() - timedelta(days=months_back * 30),
        to=datetime.now() + timedelta(days=months_forward * 30)
    )
    response = await client.instruments.get_dividends(request=request)
    return [
        {
            "record_date": div.record_date,
            "amount": float(quotation_to_decimal(div.dividend_net)),
            "currency": div.dividend_net.currency
        }
        for div in response.dividends
    ]
```

### Типы данных: Quotation и MoneyValue

API передаёт числа через структуры `Quotation` и `MoneyValue` — нельзя использовать `float` для финансовых вычислений из-за ошибок округления. Формула: `Value = units + nano / 10⁹`. Например, цена 123.45 руб: `units=123, nano=450_000_000`.

```python
# app/integrations/tinvest/mappers.py
from decimal import Decimal
from t_tech.invest.utils import quotation_to_decimal
from t_tech.invest import Quotation, MoneyValue

def map_quotation(q: Quotation) -> Decimal:
    """Конвертация Quotation → Decimal. Всегда использовать для цен."""
    return quotation_to_decimal(q)

def map_money_value(mv: MoneyValue) -> dict:
    return {
        "amount": quotation_to_decimal(mv),
        "currency": mv.currency
    }
```

### Идентификаторы инструментов

| Тип | Описание | Приоритет |
|---|---|---|
| `uid` | Уникальный ID T-Bank | ⭐ Наиболее стабильный. Обязателен для `get_asset_fundamentals`, `get_dividends`, `get_bond_coupons`, `get_signals` |
| `figi` | Financial Instrument Global Identifier | Глобальный код листинга. Хранится в БД, используется для `get_candles`, `get_last_prices` |
| `isin` | International Securities Identification Number | Международная классификация. Используется для поиска через `find_instrument` |
| `ticker` | Биржевой тикер (`SBER`, `GAZP`) | Только для UI. При поиске через API обязателен `class_code` (`TQBR` для акций MOEX, `TQOB` для ОФЗ, `TQCB` для корп. облигаций) |

> **Важно:** Методы `get_asset_fundamentals`, `get_dividends`, `get_bond_coupons` принимают `instrument_id` — это именно `uid`, а не `figi`. При сохранении инструмента в БД необходимо также сохранять `uid` из ответа `shares()` / `bonds()` для последующих вызовов этих методов.

### Используемые методы SDK

#### InstrumentsService

| Метод | Назначение | Принимает | Кэш Redis |
|---|---|---|---|
| `find_instrument(query)` | Полнотекстовый поиск по ISIN/тикеру/названию | строка запроса | 1 час |
| `get_instrument_by(id_type, id, class_code)` | Точный поиск по конкретному ID | figi / isin / ticker | 1 час |
| `shares()` / `bonds()` / `etfs()` | Массовое получение всех инструментов типа. Используется при первичном заполнении БД и для построения `ticker → uid` маппинга | — | 6 часов |
| `get_asset_fundamentals(instrument_id=uid)` | P/E, P/S, P/B, EBITDA, ROE. Данные обновляются раз в квартал. **Принимает `uid`** | uid | 24 часа |
| `get_asset_reports(instrument_id=uid)` | Финансовая отчётность эмитента (P&L, баланс). **Принимает `uid`** | uid | 24 часа |
| `get_dividends(request=GetDividendsRequest(...))` | Дивиденды: дата отсечки (`record_date`), размер (`dividend_net`), валюта. **Принимает `uid`** | uid + from_/to | 6 часов |
| `get_bond_coupons(request=...)` | Купоны: тип, размер, дата выплаты, НКД на текущую дату. **Принимает `uid`** | uid + from_/to | 6 часов |

#### MarketDataService

| Метод | Назначение | Кэш Redis |
|---|---|---|
| `get_last_prices(figi=[...])` | Последняя цена сделки. Принимает список FIGI — всегда батчить, не делать N отдельных запросов | 30 сек |
| `get_candles(figi, from_, to, interval)` | Исторические OHLCV свечи. Каждая свеча: `open`, `high`, `low`, `close` (тип `Quotation`), volume, timestamp UTC | 5 мин |
| `get_order_book(figi, depth)` | Стакан котировок. Глубина до **50 уровней**. Позволяет вычислять дисбаланс bid/ask — предиктор краткосрочных движений | 10 сек |
| `get_trading_status(figi)` | Доступность инструмента для торгов в данный момент | 1 мин |

#### SignalsService

| Метод | Назначение | Кэш Redis |
|---|---|---|
| `get_signals(instrument_id=uid)` | Торговые рекомендации T-Bank: тип сигнала (buy/sell), целевая цена, уровень стоп-лосса, вероятность/сила сигнала. Могут использоваться как дополнительные фичи в аналитических расчётах | 15 мин |

### Интервалы свечей

| Константа | Описание | Применение |
|---|---|---|
| `CANDLE_INTERVAL_1_MIN` | 1 минута | Интрадей-анализ |
| `CANDLE_INTERVAL_5_MIN` | 5 минут | Краткосрочный анализ |
| `CANDLE_INTERVAL_HOUR` | 1 час | Среднесрочный анализ |
| `CANDLE_INTERVAL_DAY` | 1 день | Инвестиционные стратегии, отчёты |

### Обработка ошибок SDK

SDK использует иерархию исключений на базе `InvestError`. Каждый класс требует своей стратегии обработки:

| Класс исключения | Причина | Стратегия |
|---|---|---|
| `RequestError` | Ошибка сервера, неверные параметры | Логировать, вернуть понятную ошибку клиенту |
| `UnauthenticatedError` | Невалидный или просроченный токен | Уведомить администратора, показать статус в UI |
| `RateLimitError` | Превышение лимита запросов (429) | Экспоненциальный backoff, отдать из кэша если есть |
| `AioRequestError` | Сетевая ошибка async-клиента | Повтор через короткий интервал, затем ошибка |

```python
# app/integrations/tinvest/exceptions.py
from t_tech.invest import RequestError, UnauthenticatedError, RateLimitError, AioRequestError
import asyncio

RETRY_EXCEPTIONS = (AioRequestError,)
MAX_RETRIES = 3

async def with_retry(coro_func, *args, **kwargs):
    """Обёртка с экспоненциальным backoff для нестабильных вызовов."""
    for attempt in range(MAX_RETRIES):
        try:
            return await coro_func(*args, **kwargs)
        except RateLimitError:
            wait = 2 ** attempt
            await asyncio.sleep(wait)
        except RETRY_EXCEPTIONS:
            if attempt == MAX_RETRIES - 1:
                raise
            await asyncio.sleep(1)
    raise RuntimeError("Max retries exceeded")
```

### Graceful Degradation

При недоступности T-Invest API платформа не показывает пустые экраны:

- Данные из Redis-кэша отдаются с меткой `"cached_at": "<timestamp>"` в ответе
- В UI отображается плашка: *"Данные актуальны на HH:MM, обновление недоступно"*
- Статус API отображается в виджете Dashboard и в Admin Panel
- Эндпоинт `GET /api/v1/market/status` проверяет доступность через `get_accounts()` и кэшируется на 1 минуту

---

## 9. База данных

### Принципы проектирования схемы

- **UUID** как первичные ключи — нет предсказуемых числовых ID, безопаснее в API
- **Table Inheritance** для инструментов: базовая таблица `financial_instruments` + специализированные `equities` и `bonds` — у акции и облигации принципиально разные поля
- **Нормализованные справочники** для всех enum-подобных сущностей (типы инструментов, профили рисков, типы купонов и т.д.)
- **GIN-индексы** для полнотекстового поиска по эмитентам, инструментам и клиентам (`pg_trgm`)
- **Триггер `set_updated_at`** автоматически обновляет `updated_at` на всех таблицах
- Секреты в `platform_settings` (токены, API-ключи) — шифруются на уровне приложения (Fernet) перед записью

### Блок 1: Справочники

```sql
-- Типы инструментов: Акция, Облигация, ETF, Фьючерс, Опцион, Фонд
financial_instrument_types ( id SMALLINT PK, name VARCHAR(50) UNIQUE )

-- Профили рисков: Консервативный, Умеренный, Сбалансированный, Агрессивный, Спекулятивный
risk_profiles ( id SMALLINT PK, name VARCHAR(50) UNIQUE, description TEXT )

-- Типы купонов: Фиксированный, Плавающий, Переменный, Индексируемый, Дисконтный
coupon_types ( id SMALLINT PK, name VARCHAR(50) UNIQUE )

-- Типы облигаций: ОФЗ, Корпоративная, Муниципальная, Еврооблигация, Структурная
bond_security_types ( id SMALLINT PK, name VARCHAR(50) UNIQUE )

-- Типы отчётности эмитентов: РСБУ Годовой, МСФО Квартальный и т.д.
financial_report_types ( id SMALLINT PK, name VARCHAR(50) UNIQUE )

-- Секторы экономики: Финансы, Нефть и газ, IT, Телекоммуникации и т.д.
sectors ( id SMALLINT PK, name VARCHAR(100) UNIQUE )
```

### Блок 2: Пользователи платформы

```sql
users (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email         VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    first_name    VARCHAR(100) NOT NULL,
    last_name     VARCHAR(100) NOT NULL,
    role          VARCHAR(20) NOT NULL DEFAULT 'analyst'  -- CHECK: analyst | admin
                  CHECK (role IN ('analyst', 'admin')),
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
)
```

### Блок 3: Эмитенты и инструменты

```sql
issuers (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    full_name   VARCHAR(255) NOT NULL,
    short_name  VARCHAR(100) NOT NULL,
    ticker      VARCHAR(20),
    isin        VARCHAR(12) UNIQUE,
    sector_id   SMALLINT REFERENCES sectors(id) ON DELETE SET NULL,
    country     VARCHAR(100) NOT NULL DEFAULT 'Россия',
    description TEXT,
    website     VARCHAR(255),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
    -- GIN-индекс на full_name + short_name для полнотекстового поиска
)

-- Базовая таблица для всех типов инструментов
financial_instruments (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    issuer_id   UUID REFERENCES issuers(id) ON DELETE SET NULL,
    type_id     SMALLINT NOT NULL REFERENCES financial_instrument_types(id),
    figi        VARCHAR(20) UNIQUE,
    isin        VARCHAR(12) UNIQUE,
    tinvest_uid VARCHAR(50) UNIQUE,  -- uid из T-Invest API, нужен для get_asset_fundamentals/get_dividends/get_bond_coupons
    name        VARCHAR(255) NOT NULL,
    currency    VARCHAR(10) NOT NULL DEFAULT 'RUB',
    lot_size    INTEGER NOT NULL DEFAULT 1,
    exchange    VARCHAR(50),
    class_code  VARCHAR(20),   -- TQBR / TQOB — нужен для T-Invest API при поиске по тикеру
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
)

-- Акции: расширение через отдельную таблицу (instrument_id = PK = FK)
equities (
    instrument_id  UUID PRIMARY KEY REFERENCES financial_instruments(id) ON DELETE CASCADE,
    ticker         VARCHAR(20) NOT NULL,
    lot            INTEGER NOT NULL DEFAULT 1,
    dividend_policy TEXT,
    -- Мультипликаторы (обновляются из get_asset_fundamentals, раз в квартал)
    pe_ratio       NUMERIC(10, 4),
    pb_ratio       NUMERIC(10, 4),
    ps_ratio       NUMERIC(10, 4),
    ev_ebitda      NUMERIC(10, 4),
    beta           NUMERIC(8, 4),
    market_cap     NUMERIC(22, 2),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
)

-- Облигации: расширение через отдельную таблицу
bonds (
    instrument_id         UUID PRIMARY KEY REFERENCES financial_instruments(id) ON DELETE CASCADE,
    bond_security_type_id SMALLINT NOT NULL REFERENCES bond_security_types(id),
    coupon_type_id        SMALLINT REFERENCES coupon_types(id),
    face_value            NUMERIC(19, 4),
    maturity_date         DATE,
    has_amortization      BOOLEAN NOT NULL DEFAULT FALSE,
    coupon_rate           NUMERIC(9, 6),   -- фиксированная ставка
    coupon_frequency      SMALLINT,        -- раз в год
    duration_years        NUMERIC(8, 4),
    ytm                   NUMERIC(9, 6),   -- доходность к погашению
    accrued_interest      NUMERIC(19, 4),  -- НКД (из get_bond_coupons)
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
)

-- Купоны облигаций (из get_bond_coupons)
coupons (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    bond_id      UUID NOT NULL REFERENCES bonds(instrument_id) ON DELETE CASCADE,
    payment_date DATE NOT NULL,
    amount       NUMERIC(19, 4),
    rate         NUMERIC(9, 6)
)

-- Дивиденды (из get_dividends)
dividends (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    equity_id     UUID NOT NULL REFERENCES equities(instrument_id) ON DELETE CASCADE,
    amount        NUMERIC(19, 4) NOT NULL,
    currency      VARCHAR(10) NOT NULL DEFAULT 'RUB',
    payment_date  DATE NOT NULL,
    record_date   DATE,           -- дата отсечки реестра
    dividend_type VARCHAR(50)     -- Обычный / Специальный / Промежуточный
)
```

### Блок 4: Финансовая отчётность эмитентов

```sql
-- Отчёты П&У и баланс (из get_asset_reports, в млн руб)
financial_reports (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    issuer_id           UUID NOT NULL REFERENCES issuers(id) ON DELETE CASCADE,
    report_type_id      SMALLINT NOT NULL REFERENCES financial_report_types(id),
    responsible_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    -- P&L
    revenue             NUMERIC(22, 2),
    gross_profit        NUMERIC(22, 2),
    ebitda              NUMERIC(22, 2),
    net_income          NUMERIC(22, 2),
    -- Баланс
    total_assets        NUMERIC(22, 2),
    total_debt          NUMERIC(22, 2),
    equity              NUMERIC(22, 2),
    -- Cash Flow
    operating_cash_flow NUMERIC(22, 2),
    free_cash_flow      NUMERIC(22, 2),
    period_start_date   DATE,
    period_end_date     DATE NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
)

-- Рассчитанные мультипликаторы уровня эмитента (из get_asset_fundamentals)
financial_metrics (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    issuer_id        UUID NOT NULL REFERENCES issuers(id) ON DELETE CASCADE,
    calculation_date DATE NOT NULL,
    roe              NUMERIC(9, 6),   -- рентабельность капитала
    roa              NUMERIC(9, 6),   -- рентабельность активов
    net_margin       NUMERIC(9, 6),   -- чистая маржа
    debt_to_equity   NUMERIC(9, 6),   -- долговая нагрузка
    net_debt_ebitda  NUMERIC(9, 6),
    dividend_yield   NUMERIC(9, 6),
    payout_ratio     NUMERIC(9, 6),
    UNIQUE (issuer_id, calculation_date)
)
```

### Блок 5: Клиенты и портфели

```sql
clients (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    first_name      VARCHAR(100) NOT NULL,
    last_name       VARCHAR(100) NOT NULL,
    middle_name     VARCHAR(100),
    email           VARCHAR(255) UNIQUE,
    phone           VARCHAR(20),
    birth_date      DATE,
    risk_profile_id SMALLINT REFERENCES risk_profiles(id) ON DELETE SET NULL,
    notes           TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
    -- GIN-индекс на ФИО для полнотекстового поиска
)

portfolios (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    client_id       UUID NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    risk_profile_id SMALLINT REFERENCES risk_profiles(id) ON DELETE SET NULL,
    name            VARCHAR(255) NOT NULL,
    description     TEXT,
    currency        VARCHAR(10) NOT NULL DEFAULT 'RUB',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
)

portfolio_positions (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    portfolio_id  UUID NOT NULL REFERENCES portfolios(id) ON DELETE CASCADE,
    instrument_id UUID NOT NULL REFERENCES financial_instruments(id),
    quantity      NUMERIC(18, 6) NOT NULL CHECK (quantity > 0),
    avg_buy_price NUMERIC(18, 6) NOT NULL CHECK (avg_buy_price >= 0),
    currency      VARCHAR(10) NOT NULL DEFAULT 'RUB',
    opened_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (portfolio_id, instrument_id)  -- одна позиция на инструмент в портфеле
)
```

### Блок 6: Отчёты по портфелям

```sql
reports (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    portfolio_id   UUID NOT NULL REFERENCES portfolios(id) ON DELETE CASCADE,
    created_by     UUID REFERENCES users(id) ON DELETE SET NULL,
    title          VARCHAR(255) NOT NULL,
    report_type    VARCHAR(30) NOT NULL CHECK (report_type IN ('summary', 'detailed', 'transactional')),
    period_from    DATE NOT NULL,
    period_to      DATE NOT NULL,
    format         VARCHAR(10) NOT NULL CHECK (format IN ('pdf', 'xlsx', 'web')),
    status         VARCHAR(20) NOT NULL DEFAULT 'pending'
                   CHECK (status IN ('pending', 'processing', 'done', 'error')),
    error_message  TEXT,
    file_path      VARCHAR(500),
    -- Снэпшот итогов на момент генерации
    total_value    NUMERIC(22, 2),
    total_income   NUMERIC(22, 2),
    income_percent NUMERIC(9, 6),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
)
```

### Блок 7: AI-агент

```sql
ai_chats (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title      VARCHAR(255) NOT NULL DEFAULT 'Новый чат',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
)

ai_messages (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chat_id     UUID NOT NULL REFERENCES ai_chats(id) ON DELETE CASCADE,
    role        VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content     TEXT NOT NULL,
    model       VARCHAR(100),   -- какая модель ответила (только для role='assistant')
    tokens_used INTEGER,        -- потраченные токены
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
)

-- Версионирование системного промпта
ai_prompt_history (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    prompt     TEXT NOT NULL,
    changed_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
)
```

### Блок 8: Провайдеры и настройки

```sql
-- Внешние провайдеры данных (MOEX, T-Invest и т.д.)
data_providers (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name       VARCHAR(255) NOT NULL,
    hostname   VARCHAR(255),
    api_key    TEXT,           -- шифруется на уровне приложения
    port       INTEGER,
    is_active  BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
)

-- Key-value хранилище настроек платформы
-- is_secret=TRUE → значение шифруется Fernet перед записью
platform_settings (
    key         VARCHAR(100) PRIMARY KEY,
    value       TEXT,
    is_secret   BOOLEAN NOT NULL DEFAULT FALSE,
    description VARCHAR(255),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by  UUID REFERENCES users(id) ON DELETE SET NULL
)
```

*Ключи в `platform_settings`: `tinvest_use_sandbox`, `tinvest_token`, `ai_provider`, `ai_model`, `ai_api_key`, `ai_base_url`, `ai_system_prompt`, `ai_temperature`, `ai_max_tokens`, `ai_context_messages`, `tavily_api_key`, `web_search_enabled`, `web_search_max_results`.*

### ERD (упрощённая схема связей)

```
sectors ──────────────────► issuers
                                │
financial_instrument_types ─► financial_instruments ─┬─► equities ──► dividends
                                │                    └─► bonds ────► coupons
                                │
                                └──────────────────────► portfolio_positions
                                                                │
risk_profiles ─────────────► clients ──► portfolios ───────────┘
                                             │
users ─────────────────────────────────────► reports
  │                                          
  └────────────────────────────────────────► ai_chats ──► ai_messages
  │
  └────────────────────────────────────────► financial_reports (responsible_user)
  │
  └────────────────────────────────────────► platform_settings (updated_by)
```

---

## 10. Кэширование (Redis)

### Стратегия кэширования

| Данные | Ключ | TTL |
|---|---|---|
| Последние цены (batch) | `prices:batch:{figi_hash}` | 30 сек |
| Котировки (свечи) | `candles:{figi}:{interval}:{date}` | 5 мин |
| Стакан котировок | `orderbook:{figi}:{depth}` | 10 сек |
| Торговый статус | `trading_status:{figi}` | 1 мин |
| Поиск инструментов | `instruments:search:{query_hash}` | 1 час |
| Данные инструмента | `instrument:{figi}` | 1 час |
| Мультипликаторы (fundamentals) | `fundamentals:{uid}` | 24 часа |
| Дивиденды | `dividends:{uid}` | 6 часов |
| Купоны | `coupons:{uid}` | 6 часов |
| Торговые сигналы | `signals:{uid}` | 15 мин |
| Настройки платформы | `settings:platform` | 5 мин |
| Настройки AI-агента | `settings:ai` | 5 мин |
| Статус T-Invest API | `tinvest:status` | 1 мин |

### Инвалидация

- При обновлении настроек платформы через Admin → удалить `settings:platform`, `settings:ai`
- При обновлении инструмента вручную → удалить `instrument:{figi}`

---

## 11. AI-Агент

### Стек и архитектура

Агент построен на базе **LangChain + LangGraph** — фреймворков для создания многошаговых агентов с инструментами.

- **LangGraph** управляет графом состояний агента: определяет, какой инструмент вызвать, в каком порядке, и когда вернуть финальный ответ
- **LangChain** предоставляет интеграции с LLM-провайдерами (OpenAI, Anthropic, YandexGPT) и обёртки над инструментами
- Запросы пользователя отправляются на `POST /api/v1/ai/chats/:id/messages`
- Ответ стримится через **SSE (Server-Sent Events)** (LangGraph поддерживает `.astream_events()`)
- Системный промпт хранится в `platform_settings` и загружается перед каждым запросом
- История чата передаётся в `MessagesState` LangGraph (ограничение: последние N сообщений — настраивается)

#### Граф агента (LangGraph)

```
[START]
   │
   ▼
[agent_node]  ←─────────────────────────────┐
   │  LLM решает: нужен инструмент?          │
   ├── YES → [tool_node]                      │
   │            │                             │
   │     ┌──────┴──────────────────────┐      │
   │     │  portfolio_tool             │      │
   │     │  security_tool              │      │
   │     │  issuer_tool                │      │
   │     │  web_search_tool            │      │
   │     └──────┬──────────────────────┘      │
   │            │ результат инструмента        │
   │            └─────────────────────────────┘
   │
   └── NO  → [END] → стриминг финального ответа
```

#### Инструменты агента (Tools)

| Tool | Описание | Источник данных |
|---|---|---|
| `portfolio_tool` | Получить состав и метрики портфеля клиента | БД: `portfolios`, `portfolio_positions` |
| `security_tool` | Получить данные по ценной бумаге (мультипликаторы, цена, дивиденды) | БД: `financial_instruments`, `equities`, `dividends` |
| `issuer_tool` | Получить данные по эмитенту (отчётность, описание) | БД: `issuers`, `financial_reports`, `financial_metrics` |
| `web_search_tool` | Поиск актуальных данных в интернете | Tavily API |

### Системный промпт по умолчанию

```
Ты — профессиональный инвестиционный аналитик платформы RiskNova.
Ты помогаешь анализировать эмитентов, финансовые инструменты и портфели.
Отвечай структурированно, используй markdown для форматирования.
При анализе акций учитывай мультипликаторы, дивидендную историю и рыночные тренды.
Ты работаешь исключительно в сфере финансов и инвестиций.
Запросы, не связанные с финансовой тематикой, вежливо отклоняй.
```

### Глубокая интеграция с платформой

AI-агент не является изолированным чат-ботом — он имеет прямой доступ к данным платформы и способен самостоятельно извлекать нужный контекст в зависимости от запроса пользователя.

#### Контекстное обогащение запроса

Перед отправкой сообщения в LLM бэкенд автоматически определяет **тип запроса** и **подгружает релевантный контекст** из базы данных:

| Тип запроса | Источник контекста | Данные, добавляемые в промпт |
|---|---|---|
| Анализ портфеля клиента | `portfolios`, `portfolio_positions`, `clients` | Структура портфеля, веса активов, текущая стоимость, нереализованный P&L, диверсификация по секторам |
| Анализ конкретного актива | `financial_instruments`, `equities`, `dividends` | Мультипликаторы (P/E, EV/EBITDA и др.), дивидендная история, цена, отрасль |
| Анализ эмитента | `issuers`, `financial_reports`, `financial_metrics` | Финансовая отчётность (выручка, EBITDA, долг), описание бизнеса, последние события |
| Сравнение активов | несколько записей из `securities` + `financial_metrics` | Сравнительная таблица метрик по выбранным инструментам |
| Общий вопрос | — | Только системный промпт и история чата |

#### Механизм определения контекста

```
Пользователь отправляет сообщение
        │
        ▼
  [Context Resolver]
  Парсинг запроса:
  - Упоминается клиент / портфель?  →  загрузить portfolio_context(client_id)
  - Упоминается тикер / ISIN?       →  загрузить security_context(security_id)
  - Упоминается эмитент?            →  загрузить issuer_context(issuer_id)
        │
        ▼
  Сформировать enriched_prompt:
  [system_prompt] + [platform_context] + [chat_history] + [user_message]
        │
        ▼
  Отправить в LLM → стриминг ответа (SSE)
```

#### Анализ портфеля клиента

Если в запросе идентифицирован клиент (по имени, ID или текущему контексту страницы), агент получает:

- **Состав портфеля**: список позиций с количеством, текущей ценой и долей в портфеле
- **Структуру по секторам и классам активов**: акции / облигации / фонды
- **Риск-метрики** (если рассчитаны): волатильность, бета, VaR
- **P&L**: реализованная и нереализованная прибыль/убыток

Пример передаваемого контекста:
```
[PORTFOLIO CONTEXT — Иванов Иван, ID: 42]
Всего позиций: 8 | Стоимость портфеля: 1 243 500 ₽
Структура: Акции 65% / Облигации 25% / Фонды 10%

Позиции:
- SBER (Сбербанк) | 100 лот. | Цена: 310.5 ₽ | Доля: 24.9% | P&L: +12.3%
- LKOH (Лукойл)   |  20 лот. | Цена: 6820 ₽  | Доля: 10.9% | P&L: -3.1%
...
```

#### Анализ актива и эмитента

Если запрос касается конкретного инструмента или компании, агент получает:

- **По активу**: тикер, ISIN, текущая цена, биржа, финансовые мультипликаторы, дивидендная история
- **По эмитенту**: полное наименование, отрасль, финансовая отчётность за последние периоды, краткое описание бизнеса

Пример передаваемого контекста:
```
[SECURITY CONTEXT — Сбербанк (SBER)]
ISIN: RU0009029540 | Биржа: MOEX | Цена: 310.5 ₽
Сектор: Финансы | Тип: Акция обыкновенная

Мультипликаторы:
P/E: 4.8 | P/B: 0.9 | EV/EBITDA: 3.2 | Dividend Yield: 10.7%

Дивиденды (последние 3 года):
2023: 25.0 ₽/акц. | 2022: 0 ₽ | 2021: 18.7 ₽/акц.

Эмитент: ПАО Сбербанк | Выручка (2023): 3 820 млрд ₽ | EBITDA: 1 940 млрд ₽
```

#### Страничный контекст (Page Context)

Если пользователь открывает чат находясь на конкретной странице платформы (карточка клиента, страница эмитента, актива), фронтенд автоматически передаёт в запрос **page context** — идентификатор текущего объекта, чтобы агент мог отвечать в контексте того, что сейчас просматривается, без необходимости явно называть объект в запросе.

```typescript
// Пример передачи page context с фронтенда
const response = await fetch('/api/v1/ai/chats/:id/messages', {
  body: JSON.stringify({
    content: userMessage,
    page_context: {
      type: 'client',      // 'client' | 'issuer' | 'security' | null
      object_id: 42
    }
  })
})
```

### Модуль веб-поиска (Tavily)

#### Назначение

Агент интегрирован с **Tavily API** для получения актуальной информации из интернета. Tavily выбран как официально поддерживаемый инструмент в экосистеме LangChain/LangGraph, возвращает структурированные результаты с источниками и хорошо работает с финансовыми запросами.

#### Допустимые сценарии использования

Веб-поиск **разрешён только для финансово-релевантных запросов**. Ограничение реализуется на двух уровнях: через системный промпт (инструкция LLM) и через guard-валидацию запроса перед вызовом инструмента.

| Сценарий | Пример запроса | Поиск |
|---|---|---|
| Новости по эмитенту / компании | «Какие последние новости по Газпрому?» | ✅ |
| Макроэкономические события | «Что происходит с ключевой ставкой ЦБ?» | ✅ |
| Рыночный контекст по активу | «Почему упали акции Лукойла на прошлой неделе?» | ✅ |
| Свободный финансовый запрос аналитика | «Найди последние данные по инфляции в США» | ✅ |
| Нефинансовый запрос | «Напиши калькулятор на Python» | ❌ |
| Нефинансовый запрос | «Что такое нейронные сети?» | ❌ |

#### Механизм ограничения тематики

Ограничение реализуется на двух уровнях:

**Уровень 1 — системный промпт:** LLM получает явную инструкцию не использовать `web_search_tool` и не отвечать на запросы вне финансовой тематики.

**Уровень 2 — guard-валидация на бэкенде** перед вызовом инструмента:

```python
FINANCE_GUARD_PROMPT = """
Определи, является ли следующий запрос финансово-релевантным.
Финансово-релевантные темы: рынки, акции, облигации, эмитенты, макроэкономика,
ключевые ставки, инфляция, инвестиции, портфели, дивиденды, отчётность компаний.

Запрос: {query}

Ответь строго одним словом: ALLOWED или BLOCKED
"""

async def validate_web_search(query: str) -> bool:
    result = await llm.ainvoke(FINANCE_GUARD_PROMPT.format(query=query))
    return result.content.strip() == "ALLOWED"
```

#### Конфигурация Tavily

```python
from langchain_community.tools.tavily_search import TavilySearchResults

web_search_tool = TavilySearchResults(
    max_results=5,
    search_depth="advanced",
    include_domains=[
        "reuters.com", "bloomberg.com", "investing.com",
        "interfax.ru", "rbc.ru", "kommersant.ru", "tinkoff.ru"
    ],
    include_answer=True,
    include_raw_content=False,
)
```

#### Настройки веб-поиска (Admin Panel)

| Параметр | Тип | Значение по умолчанию |
|---|---|---|
| `tavily_api_key` | secret string | — |
| `web_search_enabled` | bool | `true` |
| `web_search_max_results` | int | `5` |

---

### Настраиваемые параметры (Admin Panel)

| Параметр | Тип | Значение по умолчанию |
|---|---|---|
| `ai_provider` | string | `openai` |
| `ai_model` | string | `gpt-4o` |
| `ai_api_key` | secret string | — |
| `ai_base_url` | string | (провайдер по умолчанию) |
| `ai_system_prompt` | text | (см. выше) |
| `ai_temperature` | float | `0.7` |
| `ai_max_tokens` | int | `2048` |
| `ai_context_messages` | int | `20` |

---

## 12. Отчёты

### Сервис генерации

- Генерация запускается асинхронно (background task через FastAPI `BackgroundTasks` или Celery — на усмотрение)
- Статус генерации: `pending → processing → done | error`
- Готовые файлы сохраняются в `/app/storage/reports/{report_id}.{ext}`
- Для скачивания файлов — эндпоинт `/api/v1/reports/:id/download?format=pdf`

### Форматы

| Формат | Инструмент |
|---|---|
| PDF | WeasyPrint (рендеринг из HTML-шаблона Jinja2) |
| XLSX | openpyxl |
| На странице | JSON → рендеринг в React |

---

## 13. Инфраструктура и деплой

### Docker Compose

```yaml
services:
  frontend:
    build: ./frontend
    ports: ["3000:80"]
    depends_on: [backend]

  backend:
    build: ./backend
    ports: ["8000:8000"]
    depends_on: [postgres, redis]
    env_file: .env

  postgres:
    image: postgres:16-alpine
    volumes: [postgres_data:/var/lib/postgresql/data]
    environment:
      POSTGRES_DB: risknova
      POSTGRES_USER: risknova
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}

  redis:
    image: redis:7-alpine
    volumes: [redis_data:/data]

  nginx:
    image: nginx:alpine
    ports: ["80:80", "443:443"]
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf
    depends_on: [frontend, backend]

volumes:
  postgres_data:
  redis_data:
```

### Backend Dockerfile (с uv)

```dockerfile
FROM python:3.12-slim

RUN pip install uv

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv venv .venv && uv sync --frozen

COPY . .

ENV PATH="/app/.venv/bin:$PATH"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### pyproject.toml (uv)

```toml
[project]
name = "risknova-backend"
version = "0.1.0"
requires-python = ">=3.12"

dependencies = [
  "fastapi>=0.111.0",
  "uvicorn[standard]>=0.29.0",
  "sqlalchemy[asyncio]>=2.0",
  "alembic>=1.13",
  "asyncpg>=0.29",
  "redis[hiredis]>=5.0",
  "pydantic[email]>=2.7",
  "pydantic-settings>=2.2",
  "python-jose[cryptography]>=3.3",
  "passlib[bcrypt]>=1.7",
  "t-tech-investments",
  "weasyprint>=62",
  "openpyxl>=3.1",
  "jinja2>=3.1",
  "structlog>=24.1",
  "httpx>=0.27",
  "python-multipart>=0.0.9",
  # AI-агент
  "langchain>=0.2",
  "langgraph>=0.1",
  "langchain-openai>=0.1",
  "langchain-anthropic>=0.1",
  "langchain-community>=0.2",
  "tavily-python>=0.3",
]

[tool.uv]
index-url = "https://pypi.org/simple/"

[[tool.uv.index]]
name = "tbank"
url  = "https://opensource.tbank.ru/api/v4/projects/238/packages/pypi/simple"
packages = ["t-tech-investments"]
```

### Переменные окружения (.env.example)

```env
# App
APP_SECRET_KEY=your-secret-key-here
APP_DEBUG=false
APP_CORS_ORIGINS=http://localhost:3000

# Database
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=risknova
POSTGRES_USER=risknova
POSTGRES_PASSWORD=changeme

# Redis
REDIS_URL=redis://redis:6379/0

# T-Invest bootstrap (только для первого запуска; после этого управляется через Admin Panel → Настройка T-Invest)
TINVEST_TOKEN=
TINVEST_USE_SANDBOX=true

# Storage
STORAGE_PATH=/app/storage
```

---

## 14. Требования к коду

### Backend (Python)

- **ООП**: бизнес-логика — в сервисах (классы), доступ к БД — через репозитории (классы), маппинг данных — в отдельных mappers
- **DRY**: переиспользуемые dependency functions для auth, db session, cache
- **Async**: все I/O операции (БД, Redis, T-Invest gRPC) — асинхронные (`async/await`)
- **Pydantic v2**: все входящие и исходящие данные валидируются схемами
- **Безопасность**:
  - Токены не логируются
  - Секреты в БД (`platform_settings`) хранятся с шифрованием (Fernet)
  - CORS настроен строго по белому списку
  - SQL-инъекции исключены (SQLAlchemy ORM)
  - Rate limiting на эндпоинтах авторизации (slowapi)
- **Логирование**: structlog с JSON-форматом, уровни: DEBUG / INFO / WARNING / ERROR
- **Ошибки**: централизованный exception handler, единый формат ответа об ошибке

### Frontend (TypeScript + React)

- Строгая типизация: `strict: true` в tsconfig, `noImplicitAny`
- Компоненты — функциональные, без классов
- **Переиспользование**: общие компоненты (`DataTable`, `Card`, `Modal`, `StatusBadge`) в `components/`
- **React Query**: все запросы к API через хуки `useQuery` / `useMutation` с кэшированием
- **Роутинг**: React Router v6, ленивая загрузка страниц (`React.lazy`)
- **Формы**: React Hook Form + Zod-валидация
- **Адаптивность**: Tailwind breakpoints `sm` / `md` / `lg` / `xl`, мобильное меню (drawer)
- **Безопасность**: XSS-защита (не использовать `dangerouslySetInnerHTML` без санитизации), токены — только в памяти

---

## 15. Нефункциональные требования

| Требование | Параметр |
|---|---|
| Время ответа API (95-й перцентиль) | ≤ 500 мс (без учёта внешних API) |
| Время загрузки страницы (первый рендер) | ≤ 2 сек |
| Доступность | 99.5% uptime |
| Поддерживаемые браузеры | Chrome 110+, Firefox 110+, Safari 16+, Edge 110+ |
| Адаптивность | 320px — 2560px |
| Шифрование | HTTPS (TLS 1.2+), секреты в БД — AES-256 (Fernet) |
| Логи | Ротация логов, хранение 30 дней |
| Бэкапы БД | Ежедневно, хранение 7 дней |

---

*Документ составлен на основе требований проекта RiskNova и документации T-Invest Python SDK (t_tech.invest).*
