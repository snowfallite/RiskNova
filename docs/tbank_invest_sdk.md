# Исчерпывающее исследование T-Bank Invest SDK для разработчиков и систем ИИ

## Архитектурная парадигма и переход на пространство имён `t_tech`

Современная архитектура SDK построена вокруг протокола **gRPC** (Google Remote Procedure Call), что обеспечивает высокую производительность и строгую типизацию данных. Важнейшим изменением в последних версиях библиотеки стал полный ребрендинг и рефакторинг структуры пакетов.

Начиная с версии `0.3.x`, основным идентификатором для импорта всех компонентов является `t_tech`, что отражает институциональные изменения в структуре T-Bank. Это изменение критично не только для совместимости версий, но и для обеспечения корректной работы автодополнения в средах разработки (IDE) и правильного восприятия кода нейронными сетями.

---

## Структурная организация пакета

Пакет `t-tech-investments` (доступный в PyPI) организован таким образом, чтобы инкапсулировать сложность gRPC-запросов за удобными интерфейсами высокоуровневых клиентов.

| Компонент | Название в SDK | Функциональное назначение |
|---|---|---|
| Основной импорт | `t_tech.invest` | Корневой модуль для доступа к клиентам и типам данных |
| Сервис инструментов | `InstrumentsService` | Получение справочной информации, дивидендов, купонов |
| Сервис рыночных данных | `MarketDataService` | Свечи, стаканы, последние цены, торговые статусы |
| Сервис сигналов | `SignalsService` | Получение торговых рекомендаций и технических сигналов |
| Клиенты | `Client`, `AsyncClient` | Синхронная и асинхронная реализации взаимодействия |

---

## Фундаментальные типы данных и математическая точность

В финансовых вычислениях недопустимо использование стандартных типов с плавающей запятой (`float`) из-за накопления ошибок округления. SDK T-Bank решает эту проблему через специализированные структуры `Quotation` и `MoneyValue`.

### Структура `Quotation` и `MoneyValue`

Тип `Quotation` представляет дробное число, разделённое на целую часть (`units`) и нано-часть (`nano`):

$$Value = units + \frac{nano}{10^9}$$

Например, цена **123.45 рубля**: `units = 123`, `nano = 450 000 000`.

Тип `MoneyValue` расширяет эту структуру, добавляя поле `currency` (например, `"rub"` или `"usd"`).

Для конвертации в `decimal.Decimal` используйте утилиту `quotation_to_decimal`:

```python
from t_tech.invest.utils import quotation_to_decimal
price = quotation_to_decimal(candle.close)
```

---

## `InstrumentsService`: Финансовые инструменты и метаданные

### Классификация и поиск инструментов

| Тип идентификатора | Описание | Область применения |
|---|---|---|
| `FIGI` | Financial Instrument Global Identifier | Глобальный уникальный код листинга |
| `Ticker` | Краткое биржевое наименование (`SBER`, `GAZP`) | Пользовательские интерфейсы |
| `UID` | Уникальный идентификатор T-Bank | Внутренняя логика API, наиболее стабильный ID |
| `ISIN` | International Securities Identification Number | Международная классификация ценных бумаг |

Метод `get_instrument_by` позволяет искать по любому из этих параметров. Для массового извлечения данных предусмотрены методы: `shares()`, `bonds()`, `etfs()`, `currencies()`, `futures()`.

### Дивиденды, купоны и корпоративные действия

Метод `get_dividends` возвращает список объектов с:
- величиной выплаты,
- датой фиксации реестра,
- объявленной доходностью в процентах.

Метод `get_bond_coupons` предоставляет детальный график выплат, включая:
- тип купона (фиксированный, плавающий),
- величину выплаты в валюте номинала,
- дату выплаты и периодичность,
- накопленный купонный доход (НКД) на текущую дату.

### Фундаментальные показатели и мультипликаторы

Через методы `get_asset_fundamentals` и `get_asset_reports` доступны метрики:
- **P/E** — отношение цены к прибыли,
- **P/S** — отношение цены к выручке,
- **EBITDA** и долговая нагрузка,
- **ROE** — рентабельность собственного капитала.

---

## `MarketDataService`: Котировки и потоковая передача

### Исторические данные и свечи

| Константа интервала | Описание | Применение |
|---|---|---|
| `CANDLE_INTERVAL_1_MIN` | Минутные свечи | Интрадей-торговля, скальпинг |
| `CANDLE_INTERVAL_HOUR` | Часовые свечи | Среднесрочный анализ |
| `CANDLE_INTERVAL_DAY` | Дневные свечи | Инвестиционные стратегии |

Каждая свеча содержит поля `open`, `high`, `low`, `close` (тип `Quotation`), объём сделок и временну́ю метку UTC.

### Стакан котировок (Order Book)

Метод `get_order_book` позволяет настроить глубину стакана до **50 уровней**. Это позволяет вычислять дисбаланс спроса и предложения — сильный предиктор краткосрочных движений цены.

### Последние цены и торговые статусы

- `get_last_prices` — возвращает только цену последней сделки и время её совершения (минимальный трафик).
- `get_trading_status` — определяет доступность инструмента для торгов в данный момент.

---

## Обработка ошибок и обеспечение отказоустойчивости

SDK T-Bank использует иерархию ошибок на базе класса `InvestError`:

| Класс ошибки | Причина возникновения | Рекомендуемое действие |
|---|---|---|
| `RequestError` | Ошибка на стороне сервера (неверные параметры) | Исправить логику запроса, проверить ID инструмента |
| `UnauthenticatedError` | Проблемы с токеном доступа | Проверить срок действия и права токена |
| `RateLimitError` | Превышение лимитов запросов (429) | Внедрить экспоненциальную задержку (backoff) |
| `AioRequestError` | Сетевая ошибка в асинхронном клиенте | Повторить запрос через короткий промежуток времени |

### Пример надёжной реализации с обработкой исключений

```python
import os
from t_tech.invest import Client, RequestError
from t_tech.invest.schemas import InstrumentIdType

# Токен доступа должен храниться в переменных окружения
TOKEN = os.environ.get("INVEST_TOKEN")

def fetch_instrument_metadata(ticker: str):
    try:
        with Client(TOKEN) as client:
            # Получаем список всех акций для поиска нужной
            shares_resp = client.instruments.shares()
            target_share = next(
                (s for s in shares_resp.instruments if s.ticker == ticker),
                None
            )

            if not target_share:
                print(f"Инструмент {ticker} не найден в каталоге.")
                return None

            # Извлекаем фундаментальные данные
            fundamentals = client.instruments.get_asset_fundamentals(
                instrument_id=target_share.uid
            )

            return {
                "name": target_share.name,
                "uid": target_share.uid,
                "sector": target_share.sector,
                "lot": target_share.lot,
                "fundamentals": fundamentals
            }

    except RequestError as e:
        print(f"Ошибка API (код {e.code}): {e.metadata}")
    except Exception as e:
        print(f"Критическая ошибка: {type(e).__name__} - {str(e)}")
    return None
```

---

## Интеграция с системами ИИ (LLM и Агенты)

### Рекомендации для обучения и промптинга нейросетей

При создании инструкций для LLM необходимо акцентировать внимание на следующих правилах:

- **Импорты:** всегда использовать префикс `t_tech.invest`.
- **Типы данных:** конвертировать `Quotation` → `Decimal` через `quotation_to_decimal`.
- **Идентификаторы:** приоритет `uid` или `figi` над тикерами для устранения неоднозначности.
- **Асинхронность:** при множественных потоках данных использовать `AsyncClient`.

### Использование `SignalsService` для обучения моделей

Сервис сигналов предоставляет готовые технические идеи, которые могут служить **метками (labels)** для обучения или дополнительными фичами для предиктивной аналитики. Запрос сигналов возвращает:
- тип сигнала (покупка/продажа),
- целевую цену и уровень стоп-лосса,
- вероятность или силу сигнала, рассчитанную алгоритмами Т-Банка.

---

## Расширенный пример: Асинхронный сбор дивидендного календаря

```python
import asyncio
from datetime import datetime, timedelta
from t_tech.invest import AsyncClient
from t_tech.invest.schemas import GetDividendsRequest
from t_tech.invest.utils import quotation_to_decimal

TOKEN = "YOUR_TOKEN_HERE"

async def get_dividend_calendar(tickers: list):
    async with AsyncClient(TOKEN) as client:
        # 1. Получаем справочник акций
        shares = await client.instruments.shares()
        ticker_map = {
            s.ticker: s.uid
            for s in shares.instruments
            if s.ticker in tickers
        }

        results = {}
        for ticker, uid in ticker_map.items():
            try:
                # Запрашиваем дивиденды за последний год и на год вперёд
                request = GetDividendsRequest(
                    instrument_id=uid,
                    from_=datetime.now() - timedelta(days=365),
                    to=datetime.now() + timedelta(days=365)
                )
                response = await client.instruments.get_dividends(request=request)

                div_list = []
                for div in response.dividends:
                    div_list.append({
                        "date": div.record_date,
                        "value": float(quotation_to_decimal(div.dividend_net)),
                        "currency": div.dividend_net.currency
                    })
                results[ticker] = div_list

            except Exception as e:
                print(f"Ошибка при обработке {ticker}: {e}")

        return results

if __name__ == "__main__":
    # Пример вызова для Сбербанка и Газпрома
    data = asyncio.run(get_dividend_calendar(["SBER", "GAZP"]))
    print(data)
```

---

## Сравнительный анализ сервисов данных

| Задача | Сервис | Метод | Примечание |
|---|---|---|---|
| Поиск FIGI по тикеру | Instruments | `shares()` / `find_instrument()` | Требуется фильтрация по `class_code` |
| Получение P/E, P/S | Instruments | `get_asset_fundamentals()` | Данные обновляются раз в квартал |
| Построение графика цен | MarketData | `get_candles()` | Ограничение на период в одном запросе |
| Мониторинг спреда | MarketData | `get_order_book()` | Требует высокой частоты опроса или стриминга |
| Расчёт доходности облигации | Instruments | `get_bond_coupons()` | Учитывать НКД и налоги |
