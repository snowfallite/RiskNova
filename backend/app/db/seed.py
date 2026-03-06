import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.security import security_service
from backend.app.db.models import (
    BondSecurityType,
    CouponType,
    FinancialInstrumentType,
    FinancialReportType,
    PlatformSetting,
    RiskProfile,
    Sector,
    User,
)
from backend.app.db.session import async_session_factory


INSTRUMENT_TYPES = [
    (1, "Акция"),
    (2, "Облигация"),
    (3, "ETF"),
    (4, "Фьючерс"),
    (5, "Опцион"),
    (6, "Фонд"),
]

RISK_PROFILES = [
    (1, "Консервативный", "Минимальный риск, стабильный доход"),
    (2, "Умеренный", "Сбалансированное соотношение риска и доходности"),
    (3, "Сбалансированный", "Средний уровень риска"),
    (4, "Агрессивный", "Высокий риск, высокая потенциальная доходность"),
    (5, "Спекулятивный", "Максимальный риск"),
]

COUPON_TYPES = [
    (1, "Фиксированный"),
    (2, "Плавающий"),
    (3, "Переменный"),
    (4, "Индексируемый"),
    (5, "Дисконтный"),
]

BOND_SECURITY_TYPES = [
    (1, "ОФЗ"),
    (2, "Корпоративная"),
    (3, "Муниципальная"),
    (4, "Еврооблигация"),
    (5, "Структурная"),
]

FINANCIAL_REPORT_TYPES = [
    (1, "РСБУ Годовой"),
    (2, "РСБУ Квартальный"),
    (3, "МСФО Годовой"),
    (4, "МСФО Квартальный"),
]

SECTORS = [
    (1, "Финансы"),
    (2, "Нефть и газ"),
    (3, "IT"),
    (4, "Телекоммуникации"),
    (5, "Металлургия"),
    (6, "Электроэнергетика"),
    (7, "Потребительский сектор"),
    (8, "Здравоохранение"),
    (9, "Недвижимость"),
    (10, "Транспорт"),
    (11, "Химия"),
    (12, "Строительство"),
]

DEFAULT_SETTINGS = [
    ("tinvest_use_sandbox", "true", False, "Использовать Sandbox контур T-Invest"),
    ("tinvest_token", "", True, "Токен T-Invest API"),
    ("ai_provider", "openai", False, "Провайдер AI"),
    ("ai_model", "gpt-4o", False, "Модель AI"),
    ("ai_api_key", "", True, "API-ключ AI провайдера"),
    ("ai_base_url", "", False, "Base URL AI провайдера"),
    (
        "ai_system_prompt",
        "Ты — профессиональный инвестиционный аналитик платформы RiskNova.\n"
        "Ты помогаешь анализировать эмитентов, финансовые инструменты и портфели.\n"
        "Отвечай структурированно, используй markdown для форматирования.\n"
        "При анализе акций учитывай мультипликаторы, дивидендную историю и рыночные тренды.\n"
        "Ты работаешь исключительно в сфере финансов и инвестиций.\n"
        "Запросы, не связанные с финансовой тематикой, вежливо отклоняй.",
        False,
        "Системный промпт AI-агента",
    ),
    ("ai_temperature", "0.7", False, "Temperature AI"),
    ("ai_max_tokens", "2048", False, "Max tokens AI"),
    ("ai_context_messages", "20", False, "Количество сообщений контекста"),
    ("tavily_api_key", "", True, "API-ключ Tavily"),
    ("web_search_enabled", "true", False, "Включить веб-поиск"),
    ("web_search_max_results", "5", False, "Макс. результатов веб-поиска"),
]


async def _seed_reference(session: AsyncSession, model, data, fields):
    for row in data:
        existing = await session.get(model, row[0])
        if not existing:
            session.add(model(**dict(zip(fields, row))))


async def seed_database():
    async with async_session_factory() as session:
        await _seed_reference(
            session, FinancialInstrumentType, INSTRUMENT_TYPES, ("id", "name")
        )
        await _seed_reference(
            session, RiskProfile, RISK_PROFILES, ("id", "name", "description")
        )
        await _seed_reference(session, CouponType, COUPON_TYPES, ("id", "name"))
        await _seed_reference(
            session, BondSecurityType, BOND_SECURITY_TYPES, ("id", "name")
        )
        await _seed_reference(
            session, FinancialReportType, FINANCIAL_REPORT_TYPES, ("id", "name")
        )
        await _seed_reference(session, Sector, SECTORS, ("id", "name"))

        admin = (
            await session.execute(
                select(User).where(User.email == "admin@risknova.ru")
            )
        ).scalar_one_or_none()

        if not admin:
            session.add(
                User(
                    email="admin@risknova.ru",
                    password_hash=security_service.hash_password("admin123"),
                    first_name="Admin",
                    last_name="RiskNova",
                    role="admin",
                    is_active=True,
                )
            )

        for key, value, is_secret, description in DEFAULT_SETTINGS:
            existing = await session.get(PlatformSetting, key)
            if not existing:
                session.add(
                    PlatformSetting(
                        key=key,
                        value=value,
                        is_secret=is_secret,
                        description=description,
                    )
                )

        await session.commit()


if __name__ == "__main__":
    asyncio.run(seed_database())
