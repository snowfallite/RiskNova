from typing import List
from datetime import datetime
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, Query, HTTPException
from t_tech.invest import CandleInterval, RequestError
from t_tech.invest.async_services import AsyncServices
from t_tech.invest.utils import quotation_to_decimal

from src.api.deps import get_invest_client

charts_router = APIRouter(prefix="/api/v1/charts", tags=["Charts"])

# Маппинг строковых параметров запроса в строгие перечисления Tinkoff SDK
INTERVAL_MAPPING = {
    "1m": CandleInterval.CANDLE_INTERVAL_1_MIN,
    "5m": CandleInterval.CANDLE_INTERVAL_5_MIN,
    "15m": CandleInterval.CANDLE_INTERVAL_15_MIN,
    "1h": CandleInterval.CANDLE_INTERVAL_HOUR,
    "1d": CandleInterval.CANDLE_INTERVAL_DAY,
}

class CandleDataResponse(BaseModel):
    """Модель отдельной японской свечи для отображения на графике."""
    time: datetime = Field(..., description="Время свечи в UTC")
    open: float = Field(..., description="Цена открытия")
    high: float = Field(..., description="Максимальная цена")
    low: float = Field(..., description="Минимальная цена")
    close: float = Field(..., description="Цена закрытия")
    volume: int = Field(..., description="Объем торгов в лотах")
    is_complete: bool = Field(..., description="Признак завершенности временного интервала")

class ChartDataResponse(BaseModel):
    """Агрегированная модель ответа, содержащая массив временных рядов."""
    figi: str
    interval: str
    candles: List[CandleDataResponse]

@charts_router.get("/candles", response_model=ChartDataResponse)
async def get_chart_candles(
    figi: str = Query(..., description="FIGI идентификатор инструмента"),
    start_date: datetime = Query(..., description="Начало периода в формате ISO 8601"),
    end_date: datetime = Query(..., description="Окончание периода в формате ISO 8601"),
    interval: str = Query("1h", description="Разрешение свечи (1m, 5m, 15m, 1h, 1d)"),
    client: AsyncServices = Depends(get_invest_client)
):
    """
    Извлечение исторических котировок в формате OHLCV.
    Метод автоматически обходит лимиты на максимальный период запроса
    благодаря встроенному механизму агрегации SDK.
    """
    if interval not in INTERVAL_MAPPING:
        raise HTTPException(
            status_code=400, 
            detail=f"Недопустимый интервал. Разрешено: {list(INTERVAL_MAPPING.keys())}"
        )
        
    api_interval = INTERVAL_MAPPING[interval]
    candles_timeseries = []

    try:
        # Использование асинхронного генератора для потоковой загрузки
        async for candle in client.get_all_candles(
            figi=figi,
            from_=start_date,
            to=end_date,
            interval=api_interval
        ):
            # Конвертация составного типа Quotation в стандартный float.
            # quotation_to_decimal возвращает объект Decimal, который 
            # безопасно кастуется к float для JSON-сериализации.
            candles_timeseries.append(
                CandleDataResponse(
                    time=candle.time,
                    open=float(quotation_to_decimal(candle.open)),
                    high=float(quotation_to_decimal(candle.high)),
                    low=float(quotation_to_decimal(candle.low)),
                    close=float(quotation_to_decimal(candle.close)),
                    volume=candle.volume,
                    is_complete=candle.is_complete
                )
            )
            
        return ChartDataResponse(
            figi=figi,
            interval=interval,
            candles=candles_timeseries
        )
        
    except RequestError as e:
        # Обработка ситуаций, таких как неверный FIGI или ошибки на стороне брокера
        raise HTTPException(
            status_code=502, 
            detail=f"Сбой при загрузке исторических данных с биржи: {e}"
        )
