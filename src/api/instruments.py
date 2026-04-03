from typing import List
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import Response
import httpx
from t_tech.invest import RequestError, InstrumentIdType
from t_tech.invest.async_services import AsyncServices
from t_tech.invest.schemas import GetAssetFundamentalsRequest

from src.api.deps import get_invest_client

instruments_router = APIRouter(prefix="/api/v1/instruments", tags=["Instruments"])

class InstrumentSearchResponse(BaseModel):
    """
    Pydantic схема для нормализации ответа поиска инструментов.
    Обеспечивает контракт данных между бэкендом и фронтендом.
    """
    uid: str = Field(..., description="Уникальный идентификатор инструмента")
    figi: str = Field(..., description="FIGI идентификатор")
    ticker: str = Field(..., description="Торговый тикер")
    isin: str = Field(..., description="Международный код ISIN")
    name: str = Field(..., description="Название финансового инструмента")
    instrument_type: str = Field(..., description="Тип инструмента (акция, фонд и т.д.)")
    api_trade_available: bool = Field(..., description="Флаг доступности для алготорговли")

@instruments_router.get("/search", response_model=List[InstrumentSearchResponse])
async def search_instrument(
    query: str = Query(..., min_length=1, description="ISIN, тикер или название"),
    only_tradeable: bool = Query(True, description="Вернуть только торгуемые через API"),
    client: AsyncServices = Depends(get_invest_client)
):
    """
    Осуществляет поиск финансовых инструментов в базе данных Tinkoff Invest.
    Поддерживает поиск по ISIN кодам, обеспечивая точное сопоставление.
    """
    try:
        # Асинхронный вызов gRPC метода find_instrument
        response = await client.instruments.find_instrument(
            query=query,
            api_trade_available_flag=only_tradeable
        )

        normalized_results = []
        for inst in response.instruments:
            # Преобразование gRPC объектов в валидированные Pydantic структуры
            normalized_results.append(
                InstrumentSearchResponse(
                    uid=inst.uid,
                    figi=inst.figi,
                    ticker=inst.ticker,
                    isin=inst.isin,
                    name=inst.name,
                    instrument_type=inst.instrument_type,
                    api_trade_available=inst.api_trade_available_flag
                )
            )
            
        return normalized_results
        
    except RequestError as e:
        # Инкапсуляция специфичных исключений SDK в стандартные HTTP ошибки
        raise HTTPException(
            status_code=500, 
            detail=f"Ошибка взаимодействия с шлюзом биржи: {str(e)}"
        )


@instruments_router.get("/brand/{isin}", responses={
    200: {"content": {"image/png": {}}},
    404: {"description": "Логотип не найден"}
})
async def get_brand_image(isin: str):
    """
    Возвращает логотип компании по её ISIN из публичного CDN Tinkoff.
    """
    # Tinkoff CDN URL format: https://invest-brands.cdn-tinkoff.ru/{ISIN}x640.png
    # Other common size is x160.png
    url = f"https://invest-brands.cdn-tinkoff.ru/{isin}x640.png"
    
    async with httpx.AsyncClient() as client:
        try:
            # We use follow_redirects=True just in case
            # Add headers because CDN might block empty User-Agents or Python default Agents
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "image/webp,image/apng,image/*,*/*;q=0.8"
            }
            response = await client.get(url, headers=headers, follow_redirects=True, timeout=5.0)
            
            # If the logo doesn't exist, tinkoff CDN usually returns 404 or a fallback image
            if response.status_code != 200:
                # Also try the smaller 160.png variant as a fallback
                fallback_url = f"https://invest-brands.cdn-tinkoff.ru/{isin}x160.png"
                response = await client.get(fallback_url, headers=headers, follow_redirects=True, timeout=5.0)
                
                if response.status_code != 200:
                    raise HTTPException(
                        status_code=404, 
                        detail=f"Логотип для ISIN {isin} не найден."
                    )
                
            # Return the raw image bytes with the correct media type
            content_type = response.headers.get("Content-Type", "image/png")
            return Response(content=response.content, media_type=content_type)
            
        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=502, 
                detail=f"Не удалось загрузить изображение из CDN: {exc}"
            )



class AssetFundamentalResponseModel(BaseModel):
    """Модель ответа с фундаментальными показателями актива"""
    asset_uid: str
    currency: str | None = None
    domicile_indicator_code: str | None = None
    market_capitalization: float | None = None
    price_to_sales_ttm: float | None = None
    free_float: float | None = None
    adr_to_common_share_ratio: float | None = None
    dividend_yield_daily_ttm: float | None = None
    dividend_rate_ttm: float | None = None
    revenue_change_five_years: float | None = None
    high_price_last_52_weeks: float | None = None
    low_price_last_52_weeks: float | None = None
    average_daily_volume_last_10_days: float | None = None
    average_daily_volume_last_4_weeks: float | None = None
    beta: float | None = None

@instruments_router.get("/fundamentals", summary="Получение фундаментальных данных", response_model=AssetFundamentalResponseModel)
async def get_fundamentals(
    uid: str = Query(..., description="Уникальный идентификатор актива (UID)"),
    client: AsyncServices = Depends(get_invest_client)
):
    """
    Получение расширенного списка фундаментальных показателей (Tinkoff API v2)
    по конкретному UID актива.
    """
    try:
        # Tinkoff API для fundamentals требует именно asset_uid (базового актива), а не инструмента.
        # Поэтому мы сначала пробуем запросить инструмент по UID и вытащить его asset_uid.
        asset_uid = uid
        try:
            instrument_response = await client.instruments.get_instrument_by(
                id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID, 
                id=uid, 
                class_code=""
            )
            if instrument_response.instrument and instrument_response.instrument.asset_uid:
                asset_uid = instrument_response.instrument.asset_uid
        except Exception:
            pass # Если не удалось достать инструмент, возможно юзер сразу передал asset_uid

        # Формирование запроса для получения фундаментальных данных
        request = GetAssetFundamentalsRequest(assets=[asset_uid])
        response = await client.instruments.get_asset_fundamentals(request=request)
        
        if not response.fundamentals:
            raise HTTPException(status_code=404, detail="Фундаментальные данные не найдены")
            
        fund = response.fundamentals[0]
        
        # Хелпер для конвертации Quotation в float (в случае, если API возвращает составной тип)
        def _get_val(val):
            if val is None:
                return None
            if hasattr(val, "units") and hasattr(val, "nano"):
                return float(val.units) + (val.nano / 10**9)
            return float(val) if isinstance(val, (int, float)) else val

        # Возвращаем нужные мультипликаторы и показатели
        return {
            "asset_uid": fund.asset_uid,
            "currency": getattr(fund, "currency", None),
            "domicile_indicator_code": getattr(fund, "domicile_indicator_code", None),
            "market_capitalization": _get_val(getattr(fund, "market_capitalization", None)),
            "price_to_sales_ttm": _get_val(getattr(fund, "price_to_sales_ttm", None)),
            "free_float": _get_val(getattr(fund, "free_float", None)),
            "adr_to_common_share_ratio": _get_val(getattr(fund, "adr_to_common_share_ratio", None)),
            "dividend_yield_daily_ttm": _get_val(getattr(fund, "dividend_yield_daily_ttm", None)),
            "dividend_rate_ttm": _get_val(getattr(fund, "dividend_rate_ttm", None)),
            "revenue_change_five_years": _get_val(getattr(fund, "revenue_change_five_years", None)),
            "high_price_last_52_weeks": _get_val(getattr(fund, "high_price_last_52_weeks", getattr(fund, "high_price_last52_weeks", None))),
            "low_price_last_52_weeks": _get_val(getattr(fund, "low_price_last_52_weeks", getattr(fund, "low_price_last52_weeks", None))),
            "average_daily_volume_last_10_days": _get_val(getattr(fund, "average_daily_volume_last_10_days", None)),
            "average_daily_volume_last_4_weeks": _get_val(getattr(fund, "average_daily_volume_last_4_weeks", None)),
            "beta": _get_val(getattr(fund, "beta", None))
        }

    except RequestError as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Ошибка взаимодействия с шлюзом биржи: {str(e)}"
        )
