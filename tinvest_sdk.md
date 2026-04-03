# TINKOFF INVEST SDK - ПРИМЕРЫ ИСПОЛЬЗОВАНИЯ
## Дополнение к техническому заданию

**Версия**: 1.0  
**Дата**: 26.03.2024

---

## 1. ОБЗОР TINKOFF INVEST SDK

**Официальное название**: `tinkoff-investments`  
**GitHub**: https://github.com/Tinkoff/invest-python  
**Документация API**: https://developer.tbank.ru/invest/api

**Ключевые особенности**:
- ⚡ gRPC based (быстрее REST)
- 🔄 Синхронный и асинхронный клиент
- 📊 Полный доступ к рыночным данным
- 🔐 Поддержка Production и Sandbox
- 🎯 Типизированные модели данных

---

## 2. УСТАНОВКА ЧЕРЕЗ UV

```bash
# В директории backend/
uv add tinkoff-investments
```

Добавится в `pyproject.toml`:
```toml
[project]
dependencies = [
    "tinkoff-investments>=0.2.0",
    # ... другие зависимости
]
```

---

## 3. БАЗОВАЯ СТРУКТУРА КЛИЕНТА

### 3.1 Инициализация

```python
from tinkoff.invest import AsyncClient
from tinkoff.invest.constants import INVEST_GRPC_API, INVEST_GRPC_API_SANDBOX

class TinkoffClient:
    def __init__(self, token: str, use_sandbox: bool = False):
        self.token = token
        self.target = INVEST_GRPC_API_SANDBOX if use_sandbox else INVEST_GRPC_API
    
    def get_client(self):
        return AsyncClient(token=self.token, target=self.target)
```

### 3.2 Использование контекстного менеджера

```python
async def some_method(self):
    async with self.get_client() as client:
        # Все операции внутри контекста
        accounts = await client.users.get_accounts()
        return accounts
```

---

## 4. ОСНОВНЫЕ СЕРВИСЫ SDK

### 4.1 InstrumentsService

**Назначение**: Поиск инструментов, получение справочников

#### Поиск инструментов

```python
from tinkoff.invest import AsyncClient

async def search_instruments(token: str, query: str):
    async with AsyncClient(token=token) as client:
        response = await client.instruments.find_instrument(query=query)
        
        for instrument in response.instruments:
            print(f"{instrument.ticker} - {instrument.name}")
            print(f"  UID: {instrument.uid}")
            print(f"  FIGI: {instrument.figi}")
            print(f"  Type: {instrument.instrument_type}")
            print(f"  Tradable: {instrument.api_trade_available_flag}")
```

#### Получение информации об акции по UID

```python
from tinkoff.invest import InstrumentIdType

async def get_share_info(token: str, uid: str):
    async with AsyncClient(token=token) as client:
        response = await client.instruments.share_by(
            id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID,
            id=uid
        )
        
        share = response.instrument
        print(f"Ticker: {share.ticker}")
        print(f"Name: {share.name}")
        print(f"Currency: {share.currency}")
        print(f"Lot size: {share.lot}")
        print(f"Sector: {share.sector}")
```

#### Получение дивидендов

```python
from datetime import datetime, timedelta

async def get_dividends(token: str, figi: str):
    async with AsyncClient(token=token) as client:
        response = await client.instruments.get_dividends(
            figi=figi,
            from_=datetime.now() - timedelta(days=365),
            to_=datetime.now()
        )
        
        for dividend in response.dividends:
            print(f"Дата: {dividend.record_date}")
            print(f"Сумма: {dividend.dividend_net}")
            print(f"Валюта: {dividend.currency}")
```

---

### 4.2 MarketDataService

**Назначение**: Котировки, свечи, стаканы

#### Получение последних цен

```python
async def get_last_prices(token: str, figis: list[str]):
    async with AsyncClient(token=token) as client:
        response = await client.market_data.get_last_prices(figi=figis)
        
        for price in response.last_prices:
            print(f"FIGI: {price.figi}")
            print(f"Цена: {price.price.units}.{price.price.nano}")
            print(f"Время: {price.time}")
```

#### Получение свечей (исторические данные)

```python
from tinkoff.invest import CandleInterval

async def get_candles(token: str, figi: str):
    async with AsyncClient(token=token) as client:
        response = await client.market_data.get_candles(
            figi=figi,
            from_=datetime(2024, 1, 1),
            to_=datetime.now(),
            interval=CandleInterval.CANDLE_INTERVAL_DAY
        )
        
        for candle in response.candles:
            print(f"{candle.time}: O={candle.open} H={candle.high} L={candle.low} C={candle.close}")
```

**Доступные интервалы**:
- `CANDLE_INTERVAL_1_MIN`
- `CANDLE_INTERVAL_5_MIN`
- `CANDLE_INTERVAL_15_MIN`
- `CANDLE_INTERVAL_HOUR`
- `CANDLE_INTERVAL_DAY`
- `CANDLE_INTERVAL_WEEK`
- `CANDLE_INTERVAL_MONTH`

---

### 4.3 UsersService

**Назначение**: Информация о пользователе и счетах

```python
async def get_user_accounts(token: str):
    async with AsyncClient(token=token) as client:
        accounts = await client.users.get_accounts()
        
        for account in accounts.accounts:
            print(f"ID: {account.id}")
            print(f"Type: {account.type}")
            print(f"Name: {account.name}")
```

---

## 5. РАБОТА С ТИПАМИ ДАННЫХ

### 5.1 Quotation (цены)

Tinkoff использует специальный формат `Quotation`:
```python
message Quotation {
    int64 units = 1;  // Целая часть
    int32 nano = 2;   // Дробная часть (9 знаков)
}
```

**Пример**: Цена 310.25 руб представлена как `Quotation(units=310, nano=250000000)`

**Конвертация в Decimal**:

```python
from decimal import Decimal

def quotation_to_decimal(quotation) -> Decimal:
    """
    Конвертирует Quotation в Decimal
    
    Args:
        quotation: объект Quotation из SDK
    
    Returns:
        Decimal: точное число
    """
    return Decimal(quotation.units) + Decimal(quotation.nano) / Decimal(1_000_000_000)

# Использование
price = quotation_to_decimal(last_price.price)
print(f"Цена: {price}")  # Цена: 310.25
```

**Конвертация в float** (для JSON):

```python
def quotation_to_float(quotation) -> float:
    return float(quotation.units) + float(quotation.nano) / 1_000_000_000
```

---

### 5.2 MoneyValue (денежные суммы)

```python
message MoneyValue {
    string currency = 1;  // Валюта (RUB, USD, EUR)
    int64 units = 2;
    int32 nano = 3;
}
```

**Конвертация**:

```python
def money_value_to_decimal(money) -> tuple[Decimal, str]:
    value = Decimal(money.units) + Decimal(money.nano) / Decimal(1_000_000_000)
    return value, money.currency

# Использование
amount, currency = money_value_to_decimal(dividend.dividend_net)
print(f"{amount} {currency}")  # 25.50 RUB
```

---

### 5.3 InstrumentType (тип инструмента)

```python
from tinkoff.invest import InstrumentType

def map_instrument_type(type_enum: int) -> str:
    mapping = {
        InstrumentType.INSTRUMENT_TYPE_SHARE: "share",
        InstrumentType.INSTRUMENT_TYPE_BOND: "bond",
        InstrumentType.INSTRUMENT_TYPE_ETF: "etf",
        InstrumentType.INSTRUMENT_TYPE_CURRENCY: "currency",
        InstrumentType.INSTRUMENT_TYPE_FUTURES: "futures",
        InstrumentType.INSTRUMENT_TYPE_OPTION: "option"
    }
    return mapping.get(type_enum, "unknown")
```

---

## 6. РЕАЛИЗАЦИЯ BrokerApiService

### 6.1 Полный класс

```python
from tinkoff.invest import AsyncClient, InstrumentIdType, CandleInterval
from tinkoff.invest.constants import INVEST_GRPC_API
from decimal import Decimal
from datetime import datetime, timedelta
import json

class BrokerApiService:
    def __init__(self, token: str):
        self.token = token
        self.target = INVEST_GRPC_API
    
    def get_client(self):
        return AsyncClient(token=self.token, target=self.target)
    
    # ========== Утилиты ==========
    
    @staticmethod
    def quotation_to_decimal(quotation) -> Decimal:
        return Decimal(quotation.units) + Decimal(quotation.nano) / Decimal(1_000_000_000)
    
    @staticmethod
    def quotation_to_float(quotation) -> float:
        return float(quotation.units) + float(quotation.nano) / 1_000_000_000
    
    @staticmethod
    def map_instrument_type(type_enum: int) -> str:
        from tinkoff.invest import InstrumentType
        mapping = {
            InstrumentType.INSTRUMENT_TYPE_SHARE: "share",
            InstrumentType.INSTRUMENT_TYPE_BOND: "bond",
            InstrumentType.INSTRUMENT_TYPE_ETF: "etf",
            InstrumentType.INSTRUMENT_TYPE_CURRENCY: "currency",
            InstrumentType.INSTRUMENT_TYPE_FUTURES: "futures"
        }
        return mapping.get(type_enum, "unknown")
    
    # ========== Методы API ==========
    
    async def search_instruments(self, query: str, limit: int = 10) -> list[dict]:
        """
        Поиск инструментов по тикеру или названию
        """
        async with self.get_client() as client:
            response = await client.instruments.find_instrument(query=query)
            
            results = []
            for instrument in response.instruments[:limit]:
                results.append({
                    "uid": instrument.uid,
                    "figi": instrument.figi,
                    "ticker": instrument.ticker,
                    "isin": instrument.isin,
                    "name": instrument.name,
                    "instrument_type": self.map_instrument_type(instrument.instrument_type),
                    "api_trade_available": instrument.api_trade_available_flag
                })
            
            return results
    
    async def get_instrument_by_uid(self, uid: str) -> dict:
        """
        Получить информацию об инструменте по UID
        """
        async with self.get_client() as client:
            response = await client.instruments.get_instrument_by(
                id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID,
                id=uid
            )
            
            instrument = response.instrument
            return {
                "uid": instrument.uid,
                "figi": instrument.figi,
                "ticker": instrument.ticker,
                "name": instrument.name,
                "instrument_type": self.map_instrument_type(instrument.instrument_type),
                "currency": instrument.currency,
                "lot": instrument.lot
            }
    
    async def get_current_price(self, uid: str) -> dict:
        """
        Получить текущую цену инструмента
        """
        async with self.get_client() as client:
            # Сначала получить FIGI по UID
            instrument_info = await client.instruments.get_instrument_by(
                id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID,
                id=uid
            )
            figi = instrument_info.instrument.figi
            
            # Получить последнюю цену
            last_prices = await client.market_data.get_last_prices(figi=[figi])
            price = last_prices.last_prices[0]
            
            return {
                "uid": uid,
                "figi": figi,
                "price": self.quotation_to_float(price.price),
                "time": price.time.isoformat(),
                "currency": instrument_info.instrument.currency
            }
    
    async def get_fundamentals(self, uid: str) -> dict:
        """
        Получить "фундаментальные" данные (что доступно через SDK)
        
        ВАЖНО: Tinkoff SDK НЕ предоставляет P/E, P/S, beta напрямую.
        Возвращаем то, что есть: дивиденды, текущую цену, лот.
        """
        async with self.get_client() as client:
            # Получить информацию об акции
            share_response = await client.instruments.share_by(
                id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID,
                id=uid
            )
            share = share_response.instrument
            
            # Получить дивиденды за последний год
            dividends_response = await client.instruments.get_dividends(
                figi=share.figi,
                from_=datetime.now() - timedelta(days=365),
                to_=datetime.now()
            )
            
            # Рассчитать годовые дивиденды
            total_dividends = sum(
                self.quotation_to_decimal(div.dividend_net)
                for div in dividends_response.dividends
            )
            
            # Получить текущую цену для расчёта доходности
            last_prices = await client.market_data.get_last_prices(figi=[share.figi])
            current_price = self.quotation_to_decimal(last_prices.last_prices[0].price)
            
            # Дивидендная доходность
            dividend_yield = (total_dividends / current_price * 100) if current_price > 0 else 0
            
            return {
                "uid": uid,
                "currency": share.currency,
                "lot_size": share.lot,
                "sector": share.sector,
                "current_price": float(current_price),
                "dividend_yield_annual": float(dividend_yield),
                "total_dividends_year": float(total_dividends),
                
                # Эти поля НЕ доступны в Tinkoff SDK
                # Нужно получать из других источников или вычислять
                "market_capitalization": None,
                "price_to_earnings": None,
                "price_to_sales": None,
                "beta": None
            }
    
    async def get_candles(
        self,
        uid: str,
        from_date: datetime,
        to_date: datetime,
        interval: str = "day"
    ) -> list[dict]:
        """
        Получить исторические данные (свечи)
        """
        async with self.get_client() as client:
            # Получить FIGI
            instrument = await client.instruments.get_instrument_by(
                id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID,
                id=uid
            )
            
            # Маппинг интервалов
            interval_mapping = {
                "minute": CandleInterval.CANDLE_INTERVAL_1_MIN,
                "5min": CandleInterval.CANDLE_INTERVAL_5_MIN,
                "15min": CandleInterval.CANDLE_INTERVAL_15_MIN,
                "hour": CandleInterval.CANDLE_INTERVAL_HOUR,
                "day": CandleInterval.CANDLE_INTERVAL_DAY,
                "week": CandleInterval.CANDLE_INTERVAL_WEEK,
                "month": CandleInterval.CANDLE_INTERVAL_MONTH
            }
            
            # Получить свечи
            candles_response = await client.market_data.get_candles(
                figi=instrument.instrument.figi,
                from_=from_date,
                to=to_date,
                interval=interval_mapping.get(interval, CandleInterval.CANDLE_INTERVAL_DAY)
            )
            
            return [
                {
                    "time": candle.time.isoformat(),
                    "open": self.quotation_to_float(candle.open),
                    "high": self.quotation_to_float(candle.high),
                    "low": self.quotation_to_float(candle.low),
                    "close": self.quotation_to_float(candle.close),
                    "volume": candle.volume
                }
                for candle in candles_response.candles
            ]
```

---

## 7. ИНТЕГРАЦИЯ С КЭШИРОВАНИЕМ

```python
class BrokerApiService:
    def __init__(self, token: str, cache_service):
        self.token = token
        self.cache_service = cache_service
    
    async def search_instruments_cached(self, query: str) -> list[dict]:
        cache_key = f"search:instruments:{hash(query)}"
        
        # Проверить кэш
        cached = await self.cache_service.get(cache_key)
        if cached:
            return json.loads(cached)
        
        # Запрос к SDK
        results = await self.search_instruments(query)
        
        # Закэшировать
        await self.cache_service.set(
            cache_key,
            json.dumps(results),
            ttl=1800  # 30 минут
        )
        
        return results
    
    async def get_current_price_cached(self, uid: str, force_refresh: bool = False) -> dict:
        cache_key = f"instrument:{uid}:price"
        
        if not force_refresh:
            cached = await self.cache_service.get(cache_key)
            if cached:
                return json.loads(cached)
        
        # Запрос к SDK
        price_data = await self.get_current_price(uid)
        
        # Закэшировать
        await self.cache_service.set(
            cache_key,
            json.dumps(price_data),
            ttl=300  # 5 минут
        )
        
        return price_data
```

---

## 8. ОБРАБОТКА ОШИБОК

```python
from tinkoff.invest.exceptions import RequestError, InvestError

async def safe_get_price(self, uid: str) -> dict | None:
    try:
        return await self.get_current_price(uid)
    except RequestError as e:
        # Ошибка запроса (неверный UID, нет доступа и т.д.)
        print(f"RequestError: {e}")
        return None
    except InvestError as e:
        # Общая ошибка SDK
        print(f"InvestError: {e}")
        return None
    except Exception as e:
        # Прочие ошибки
        print(f"Unexpected error: {e}")
        return None
```

---

## 9. ТЕСТИРОВАНИЕ

### 9.1 Использование Sandbox

Для тестирования БЕЗ реальных данных используйте Sandbox:

```python
from tinkoff.invest.constants import INVEST_GRPC_API_SANDBOX

class BrokerApiService:
    def __init__(self, token: str, use_sandbox: bool = True):
        self.token = token
        self.target = INVEST_GRPC_API_SANDBOX if use_sandbox else INVEST_GRPC_API
```

**Получение токена Sandbox**:
1. Зайти в https://www.tbank.ru/invest/
2. Настройки → API → Токен для Sandbox
3. Скопировать токен

### 9.2 Пример теста

```python
import pytest
from datetime import datetime

@pytest.mark.asyncio
async def test_search_sber():
    service = BrokerApiService(token="YOUR_SANDBOX_TOKEN", use_sandbox=True)
    results = await service.search_instruments("SBER")
    
    assert len(results) > 0
    assert results[0]["ticker"] == "SBER"
    assert results[0]["name"] == "Сбербанк"

@pytest.mark.asyncio
async def test_get_price():
    service = BrokerApiService(token="YOUR_SANDBOX_TOKEN", use_sandbox=True)
    
    # Сначала найти инструмент
    instruments = await service.search_instruments("SBER")
    uid = instruments[0]["uid"]
    
    # Получить цену
    price_data = await service.get_current_price(uid)
    
    assert price_data["price"] > 0
    assert price_data["currency"] == "RUB"
```

---

## 10. ОГРАНИЧЕНИЯ И ОСОБЕННОСТИ

### 10.1 Что НЕ доступно в Tinkoff SDK

❌ **Фундаментальные мультипликаторы**:
- P/E (Price to Earnings)
- P/S (Price to Sales)
- P/B (Price to Book)
- Beta коэффициент
- ROE, ROA, debt/equity ratio

**Решение**: Использовать дополнительные API (MOEX ISS, финансовые сайты) или рассчитывать вручную на основе отчётности.

❌ **Капитализация**:
- Нет в SDK напрямую
- Можно рассчитать: `капитализация = цена × количество акций в обращении`
- Количество акций нужно получать из других источников

### 10.2 Rate Limits

Tinkoff API имеет ограничения на количество запросов:
- **Unauthenticated**: ~60 запросов в минуту
- **Authenticated**: уточнить в документации

**Рекомендация**: Агрессивно кэшировать в Redis (5-30 минут).

### 10.3 Доступность данных

- **Production**: Реальные рыночные данные (только чтение)
- **Sandbox**: Эмулятор для тестирования

**ВАЖНО**: В Production нельзя совершать сделки без дополнительных разрешений. Для нашей платформы используем только чтение данных.

---

## 11. ДОПОЛНИТЕЛЬНЫЕ ИСТОЧНИКИ ДАННЫХ

### 11.1 MOEX ISS API

Для получения фундаментальных показателей, которых нет в Tinkoff SDK:

```python
import httpx

async def get_moex_fundamentals(ticker: str) -> dict:
    url = f"https://iss.moex.com/iss/securities/{ticker}.json"
    
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        data = response.json()
        
        # Парсинг данных MOEX
        # ...
        
        return {
            "market_cap": ...,
            "pe_ratio": ...,
            # и т.д.
        }
```

**Документация MOEX ISS**: https://iss.moex.com/iss/reference/

### 11.2 Комбинированный подход

```python
async def get_full_fundamentals(self, uid: str) -> dict:
    # 1. Данные из Tinkoff SDK
    tinkoff_data = await self.get_fundamentals(uid)
    
    # 2. Данные из MOEX (если нужны мультипликаторы)
    ticker = tinkoff_data.get("ticker")
    if ticker:
        moex_data = await get_moex_fundamentals(ticker)
        tinkoff_data.update(moex_data)
    
    return tinkoff_data
```

---

## ЗАКЛЮЧЕНИЕ

Tinkoff Invest SDK предоставляет надёжный и производительный способ получения рыночных данных через gRPC. Основные возможности:

✅ Поиск инструментов  
✅ Получение котировок  
✅ Исторические данные (свечи)  
✅ Информация о дивидендах  
✅ Информация о счетах  

Для полноценной фундаментальной аналитики рекомендуется комбинировать Tinkoff SDK с дополнительными источниками данных (MOEX ISS API).

**Критически важно**:
- Использовать асинхронный клиент (AsyncClient)
- Кэшировать все запросы в Redis
- Обрабатывать ошибки SDK
- Правильно конвертировать Quotation в Decimal/float
