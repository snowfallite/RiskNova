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
from src.core.database import AsyncSessionLocal, create_all_tables
from src.core.security import hash_password
from src.models.user import Employee
from src.models.settings import SystemSettings
from src.models.ai_chat import AiConfiguration
from src.models.instrument import Issuer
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
]

DEFAULT_SETTINGS = [
    ("cache_ttl_fundamentals", "300", "TTL кэша фундаментальных данных (сек)"),
    ("cache_ttl_price", "300", "TTL кэша цен (сек)"),
    ("cache_ttl_search", "1800", "TTL кэша поиска инструментов (сек)"),
    ("cache_ttl_analytics", "600", "TTL кэша аналитики портфеля (сек)"),
    ("max_positions_per_portfolio", "100", "Максимальное число позиций в портфеле"),
    ("broker_api_url", "https://invest-public-api.tinkoff.ru/rest", "URL API брокера"),
]


async def seed():
    print("Creating tables...")
    await create_all_tables()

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
        from sqlalchemy import select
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
            from sqlalchemy import select as sa_select
            result = await session.execute(
                sa_select(Issuer).where(Issuer.name == issuer_data["name"])
            )
            if not result.scalar_one_or_none():
                issuer = Issuer(**issuer_data)
                session.add(issuer)
                print(f"  Added issuer: {issuer_data['name']}")

        await session.commit()

    print("\nSeed completed successfully!")
    print("  Admin:   login=admin    password=admin123")
    print("  Analyst: login=analyst  password=analyst123")
    print("\nIMPORTANT: Change default passwords in production!")
    print("Set AI API key via PUT /api/v1/admin/ai/config")


if __name__ == "__main__":
    asyncio.run(seed())
