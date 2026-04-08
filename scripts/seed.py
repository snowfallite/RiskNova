"""
Database seeder: creates default admin user, system settings,
and sample AI configuration with a default system prompt.

Run: uv run python scripts/seed.py
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from src.core.database import AsyncSessionLocal, create_all_tables
from src.core.security import hash_password
from src.models.user import Employee
from src.models.settings import SystemSettings
from src.models.ai_chat import AiConfiguration
from src.models.instrument import Issuer, FinancialInstrument
from src.models.client import Client
from src.models.portfolio import Portfolio, PortfolioPosition
from src.repositories.user import UserRepository
from src.repositories.ai_chat import AiConfigRepository

DEFAULT_SYSTEM_PROMPT = """Ты — профессиональный финансовый аналитик российского фондового рынка.

У тебя есть доступ к инструментам для получения актуальных данных:
1. get_instrument_fundamentals(uid) — фундаментальные показатели (капитализация, P/S, dividend yield, beta)
2. get_instrument_price(uid) — текущая цена и изменение за день
3. search_instruments(query) — поиск по тикеру или названию компании
4. get_portfolio_analytics(portfolio_id) — полная аналитика портфеля
5. search_web(query) — поиск новостей и аналитики в интернете
6. calculate_metrics(metric_type, returns, risk_free_rate) — расчёт Sharpe ratio, Sortino ratio, max drawdown

КРИТИЧЕСКИ ВАЖНО:
- ВСЕГДА используй инструменты для получения актуальных данных
- НЕ придумывай цифры и факты
- Сначала собери ВСЕ нужные данные, потом анализируй
- Если не уверен в актуальности данных — используй search_web

Ответы должны быть:
- Структурированы с заголовками и нумерацией
- Содержать конкретные рекомендации с обоснованием
- Включать оценку рисков
- Профессиональные, но доступные"""

SAMPLE_ISSUERS = [
    {"name": "Сбербанк России", "sector": "Финансовый", "country": "Россия",
     "description": "Крупнейший банк России и Восточной Европы, предоставляющий широкий спектр финансовых услуг."},
    {"name": "Газпром", "sector": "Нефть и газ", "country": "Россия",
     "description": "Мировой лидер по запасам и добыче природного газа, крупнейший экспортёр газа в Европу."},
    {"name": "Лукойл", "sector": "Нефть и газ", "country": "Россия",
     "description": "Одна из крупнейших международных вертикально интегрированных нефтегазовых компаний."},
    {"name": "Яндекс", "sector": "Технологии", "country": "Россия",
     "description": "Крупнейшая IT-компания России, развивающая поисковые и экосистемные сервисы."},
    {"name": "Норильский никель", "sector": "Металлургия", "country": "Россия",
     "description": "Мировой лидер по производству палладия и никеля."},
    {"name": "Роснефть", "sector": "Нефть и газ", "country": "Россия",
     "description": "Крупнейшая нефтяная компания России, вертикально интегрированный холдинг."},
    {"name": "Магнит", "sector": "Потребительский", "country": "Россия",
     "description": "Одна из крупнейших розничных торговых сетей России."},
    {"name": "Т-Банк", "sector": "Финансовый", "country": "Россия",
     "description": "Ведущий розничный банк, работающий преимущественно в онлайн-формате."},
]

SAMPLE_INSTRUMENTS = [
    {"uid": "e6123145-9665-43e0-8413-cd61b8aa9b13", "figi": "BBG004730N88", "isin": "RU0009029540",
     "ticker": "SBER", "name": "Сбербанк", "instrument_type": "INSTRUMENT_TYPE_SHARE",
     "currency": "RUB", "lot_size": 10, "sector": "Финансы"},
    {"uid": "20ae4d6a-0dfa-4b45-b1b6-f8cf48f3b2a1", "figi": "BBG0047315D0", "isin": "RU0009029557",
     "ticker": "SBERP", "name": "Сбербанк преф", "instrument_type": "INSTRUMENT_TYPE_SHARE",
     "currency": "RUB", "lot_size": 10, "sector": "Финансы"},
    {"uid": "962e2a95-02a9-4171-abd7-aa198dbe643a", "figi": "BBG004730RP0", "isin": "RU0007661625",
     "ticker": "GAZP", "name": "Газпром", "instrument_type": "INSTRUMENT_TYPE_SHARE",
     "currency": "RUB", "lot_size": 10, "sector": "Нефть и газ"},
    {"uid": "a92887d6-21f5-4a62-a364-a28daefa84c1", "figi": "BBG004731032", "isin": "RU0009024216",
     "ticker": "LKOH", "name": "Лукойл", "instrument_type": "INSTRUMENT_TYPE_SHARE",
     "currency": "RUB", "lot_size": 1, "sector": "Нефть и газ"},
    {"uid": "10e17a87-3bce-4a1f-9dfc-720396f98a6c", "figi": "BBG006L8G4H1", "isin": "RU0009108602",
     "ticker": "YNDX", "name": "Яндекс", "instrument_type": "INSTRUMENT_TYPE_SHARE",
     "currency": "RUB", "lot_size": 1, "sector": "Технологии"},
    {"uid": "7a7a8c65-4f3b-4b23-9c2a-1a3456789012", "figi": "BBG004731489", "isin": "RU0007288411",
     "ticker": "GMKN", "name": "Норильский никель", "instrument_type": "INSTRUMENT_TYPE_SHARE",
     "currency": "RUB", "lot_size": 1, "sector": "Металлы и добыча"},
    {"uid": "b1b2c3d4-e5f6-7890-abcd-ef1234567890", "figi": "BBG004731354", "isin": "RU000A0J2Q06",
     "ticker": "ROSN", "name": "Роснефть", "instrument_type": "INSTRUMENT_TYPE_SHARE",
     "currency": "RUB", "lot_size": 10, "sector": "Нефть и газ"},
    {"uid": "c2d3e4f5-0123-4567-89ab-cdef01234567", "figi": "BBG004RVFCY3", "isin": "RU000A0JKQU8",
     "ticker": "MGNT", "name": "Магнит", "instrument_type": "INSTRUMENT_TYPE_SHARE",
     "currency": "RUB", "lot_size": 10, "sector": "Потребительский"},
    {"uid": "d3e4f5a6-1234-5678-90ab-def012345678", "figi": "BBG00QPYJ5H0", "isin": "RU000A107T94",
     "ticker": "TCSG", "name": "Т-Банк", "instrument_type": "INSTRUMENT_TYPE_SHARE",
     "currency": "RUB", "lot_size": 1, "sector": "Финансы"},
    {"uid": "e4f5a6b7-2345-6789-01ab-ef0123456789", "figi": "BBG004S68598", "isin": "RU0009046510",
     "ticker": "NLMK", "name": "НЛМК", "instrument_type": "INSTRUMENT_TYPE_SHARE",
     "currency": "RUB", "lot_size": 10, "sector": "Металлы и добыча"},
]

SAMPLE_CLIENTS = [
    {"full_name": "Смирнов Алексей Владимирович", "email": "smirnov@example.com",
     "phone": "+7 (916) 123-45-67", "notes": "VIP-клиент. Предпочитает консервативные стратегии."},
    {"full_name": "Козлова Елена Игоревна", "email": "kozlova@example.com",
     "phone": "+7 (903) 234-56-78", "notes": "Интересует технологический сектор и дивидендные бумаги."},
    {"full_name": "Петров Дмитрий Николаевич", "email": "petrov@example.com",
     "phone": "+7 (926) 345-67-89", "notes": "Агрессивная стратегия. Готов к высокому риску."},
    {"full_name": "Новикова Анна Сергеевна", "email": "novikova@example.com",
     "phone": "+7 (965) 456-78-90", "notes": "Умеренный риск-профиль. Горизонт — 3 года."},
    {"full_name": "Морозов Сергей Александрович", "email": "morozov@example.com",
     "phone": "+7 (977) 567-89-01", "notes": None},
]

DEFAULT_SETTINGS = [
    ("cache_ttl_fundamentals", "300", "TTL кэша фундаментальных данных (сек)"),
    ("cache_ttl_price", "300", "TTL кэша цен (сек)"),
    ("cache_ttl_search", "1800", "TTL кэша поиска инструментов (сек)"),
    ("cache_ttl_analytics", "600", "TTL кэша аналитики портфеля (сек)"),
    ("max_positions_per_portfolio", "100", "Максимальное число позиций в портфеле"),
    ("broker_api_url", "https://invest-public-api.tinkoff.ru/rest", "URL API брокера"),
]


async def _migrate_disclosure_tables():
    """
    DDL migrations for disclosure tables — runs with AUTOCOMMIT so each
    statement is independent and a failure doesn't poison the connection.
    """
    from sqlalchemy import text
    from src.core.database import engine as _engine

    migrations = [
        ("drop uq_disclosure_doc",
         """IF EXISTS (
             SELECT 1 FROM sys.key_constraints
             WHERE name = 'uq_disclosure_doc'
         ) ALTER TABLE disclosure_documents DROP CONSTRAINT uq_disclosure_doc"""),
        ("add url unique",
         """IF NOT EXISTS (
             SELECT 1 FROM sys.indexes
             WHERE name = 'uq_disclosure_doc_url'
               AND object_id = OBJECT_ID('disclosure_documents')
         ) ALTER TABLE disclosure_documents
           ADD CONSTRAINT uq_disclosure_doc_url UNIQUE (url)"""),
        ("drop uq_disclosure_fin",
         """IF EXISTS (
             SELECT 1 FROM sys.key_constraints WHERE name = 'uq_disclosure_fin'
         ) ALTER TABLE disclosure_financials DROP CONSTRAINT uq_disclosure_fin"""),
        ("fix source nvarchar",
         """IF EXISTS (
             SELECT 1 FROM INFORMATION_SCHEMA.COLUMNS
             WHERE TABLE_NAME='disclosure_financials' AND COLUMN_NAME='source'
               AND DATA_TYPE='varchar'
         ) ALTER TABLE disclosure_financials ALTER COLUMN source NVARCHAR(20)"""),
        ("recreate uq_disclosure_fin",
         """IF NOT EXISTS (
             SELECT 1 FROM sys.key_constraints WHERE name = 'uq_disclosure_fin'
         ) ALTER TABLE disclosure_financials
           ADD CONSTRAINT uq_disclosure_fin UNIQUE (inn, year, metric, source)"""),
        ("purge bad source rows",
         """DELETE FROM disclosure_financials WHERE source IS NOT NULL
            AND source NOT IN (N'РСБУ', N'МСФО', N'Годовой')"""),
        ("add text_content column",
         """IF NOT EXISTS (
             SELECT 1 FROM INFORMATION_SCHEMA.COLUMNS
             WHERE TABLE_NAME='disclosure_documents' AND COLUMN_NAME='text_content'
         ) ALTER TABLE disclosure_documents ADD text_content NVARCHAR(MAX)"""),
        ("sync document inns with company inns",
         """UPDATE dd SET dd.inn = dc.inn
            FROM disclosure_documents dd
            JOIN disclosure_companies dc
              ON dc.company_id = TRY_CAST(SUBSTRING(dd.inn, 4, 20) AS INT)
            WHERE dd.inn LIKE 'eid%' AND dc.inn NOT LIKE 'eid%'"""),
        ("sync financial inns with company inns",
         """UPDATE df SET df.inn = dc.inn
            FROM disclosure_financials df
            JOIN disclosure_companies dc
              ON dc.company_id = TRY_CAST(SUBSTRING(df.inn, 4, 20) AS INT)
            WHERE df.inn LIKE 'eid%' AND dc.inn NOT LIKE 'eid%'"""),
    ]

    async with _engine.connect() as conn:
        await conn.execution_options(isolation_level="AUTOCOMMIT")
        for label, sql in migrations:
            try:
                await conn.execute(text(sql))
                print(f"  [migration ok] {label}")
            except Exception as e:
                print(f"  [migration skip] {label}: {e}")


async def seed():
    print("Creating tables...")
    await create_all_tables()

    print("  Applying disclosure table migrations...")
    await _migrate_disclosure_tables()

    async with AsyncSessionLocal() as session:
        # --- Admin user ---
        user_repo = UserRepository(session)
        admin = await user_repo.get_by_login("admin")
        if not admin:
            admin = Employee(
                login="admin",
                password_hash=hash_password("admin123"),
                full_name="Администратор",
                email="admin@risknova.local",
                role="admin",
                is_active=True,
            )
            session.add(admin)
            await session.flush()
            print(f"  Created admin user: login=admin, password=admin123")
        else:
            print("  Admin user already exists, skipping.")

        # --- Analyst user ---
        analyst = await user_repo.get_by_login("analyst")
        if not analyst:
            analyst = Employee(
                login="analyst",
                password_hash=hash_password("analyst123"),
                full_name="Иван Аналитик",
                email="analyst@risknova.local",
                role="analyst",
                is_active=True,
            )
            session.add(analyst)
            await session.flush()
            print(f"  Created analyst user: login=analyst, password=analyst123")

        # --- System settings ---
        for key, value, desc in DEFAULT_SETTINGS:
            result = await session.execute(
                select(SystemSettings).where(SystemSettings.setting_key == key)
            )
            existing = result.scalar_one_or_none()
            if not existing:
                setting = SystemSettings(
                    setting_key=key,
                    setting_value=value,
                    description=desc,
                )
                session.add(setting)
                print(f"  Added setting: {key}={value}")

        # --- AI Configuration (placeholder — no API key) ---
        config_repo = AiConfigRepository(session)
        config = await config_repo.get_active()
        if not config:
            config = AiConfiguration(
                provider="openai",
                model="gpt-4o-mini",
                api_key_encrypted=None,
                system_prompt=DEFAULT_SYSTEM_PROMPT,
                temperature=0.7,
                max_tokens=2000,
                is_active=True,
            )
            session.add(config)
            print("  Created default AI configuration (OpenAI gpt-4o-mini, no key set)")
        else:
            print("  AI configuration already exists, skipping.")

        # --- Sample issuers ---
        for issuer_data in SAMPLE_ISSUERS:
            result = await session.execute(
                select(Issuer).where(Issuer.name == issuer_data["name"])
            )
            if not result.scalar_one_or_none():
                issuer = Issuer(**issuer_data)
                session.add(issuer)
                print(f"  Added issuer: {issuer_data['name']}")

        # --- Financial instruments ---
        for instr_data in SAMPLE_INSTRUMENTS:
            result = await session.execute(
                select(FinancialInstrument).where(FinancialInstrument.uid == instr_data["uid"])
            )
            if not result.scalar_one_or_none():
                instrument = FinancialInstrument(**instr_data)
                session.add(instrument)
                print(f"  Added instrument: {instr_data['ticker']}")

        # --- Clients ---
        client_map: dict[str, int] = {}
        for client_data in SAMPLE_CLIENTS:
            result = await session.execute(
                select(Client).where(Client.email == client_data["email"])
            )
            existing = result.scalar_one_or_none()
            if not existing:
                client = Client(**client_data)
                session.add(client)
                await session.flush()
                client_map[client_data["email"]] = client.id
                print(f"  Added client: {client_data['full_name']}")
            else:
                client_map[client_data["email"]] = existing.id

        await session.flush()

        # --- Portfolios ---
        portfolio_specs = [
            {"email": "smirnov@example.com", "name": "Консервативный портфель",
             "risk_profile": "conservative", "currency": "RUB",
             "description": "Стратегия сохранения капитала. Упор на голубые фишки и дивидендные бумаги.",
             "positions": [
                 ("e6123145-9665-43e0-8413-cd61b8aa9b13", 100, 285.40),
                 ("962e2a95-02a9-4171-abd7-aa198dbe643a", 50, 162.50),
                 ("a92887d6-21f5-4a62-a364-a28daefa84c1", 10, 6820.00),
             ]},
            {"email": "kozlova@example.com", "name": "Технологический рост",
             "risk_profile": "moderate", "currency": "RUB",
             "description": "Фокус на IT-секторе и инновационных компаниях.",
             "positions": [
                 ("10e17a87-3bce-4a1f-9dfc-720396f98a6c", 30, 3750.00),
                 ("d3e4f5a6-1234-5678-90ab-def012345678", 50, 2410.00),
             ]},
            {"email": "kozlova@example.com", "name": "Дивидендный доход",
             "risk_profile": "conservative", "currency": "RUB",
             "description": "Дивидендные акции нефтегазового и финансового сектора.",
             "positions": [
                 ("a92887d6-21f5-4a62-a364-a28daefa84c1", 5, 7100.00),
                 ("e6123145-9665-43e0-8413-cd61b8aa9b13", 200, 270.00),
                 ("b1b2c3d4-e5f6-7890-abcd-ef1234567890", 20, 495.00),
             ]},
            {"email": "petrov@example.com", "name": "Агрессивный рост",
             "risk_profile": "aggressive", "currency": "RUB",
             "description": "Высокий риск, ставка на рост малой и средней капитализации.",
             "positions": [
                 ("7a7a8c65-4f3b-4b23-9c2a-1a3456789012", 3, 14200.00),
                 ("10e17a87-3bce-4a1f-9dfc-720396f98a6c", 20, 4100.00),
                 ("e4f5a6b7-2345-6789-01ab-ef0123456789", 100, 142.00),
             ]},
            {"email": "novikova@example.com", "name": "Сбалансированный",
             "risk_profile": "moderate", "currency": "RUB",
             "description": "Равномерное распределение по секторам экономики.",
             "positions": [
                 ("e6123145-9665-43e0-8413-cd61b8aa9b13", 80, 292.00),
                 ("962e2a95-02a9-4171-abd7-aa198dbe643a", 100, 158.00),
                 ("10e17a87-3bce-4a1f-9dfc-720396f98a6c", 10, 3900.00),
                 ("c2d3e4f5-0123-4567-89ab-cdef01234567", 5, 6400.00),
             ]},
        ]

        for spec in portfolio_specs:
            client_id = client_map.get(spec["email"])
            if not client_id:
                continue
            result = await session.execute(
                select(Portfolio).where(
                    Portfolio.client_id == client_id,
                    Portfolio.name == spec["name"],
                )
            )
            portfolio = result.scalar_one_or_none()
            if not portfolio:
                portfolio = Portfolio(
                    client_id=client_id,
                    name=spec["name"],
                    risk_profile=spec["risk_profile"],
                    currency=spec["currency"],
                    description=spec["description"],
                )
                session.add(portfolio)
                await session.flush()
                print(f"  Added portfolio: {spec['name']} (client_id={client_id})")

                for uid, qty, cost in spec["positions"]:
                    session.add(PortfolioPosition(
                        portfolio_id=portfolio.id,
                        instrument_uid=uid,
                        quantity=qty,
                        avg_cost=cost,
                    ))
                print(f"    Added {len(spec['positions'])} positions")

        await session.commit()

    print("\nSeed completed successfully!")
    print("  Admin:   login=admin    password=admin123")
    print("  Analyst: login=analyst  password=analyst123")
    print("\nIMPORTANT: Change default passwords in production!")
    print("Set AI API key via PUT /api/v1/admin/ai/config")


if __name__ == "__main__":
    asyncio.run(seed())
