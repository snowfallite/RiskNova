from datetime import datetime

from t_tech.invest import AsyncClient

from backend.app.integrations.tinvest.exceptions import with_retry
from backend.app.integrations.tinvest.mappers import map_quotation


class MarketDataService:
    def __init__(self, token: str, use_sandbox: bool = True):
        self._token = token
        self._use_sandbox = use_sandbox

    async def get_last_prices(self, figis: list[str]) -> list[dict]:
        from backend.app.integrations.tinvest.client_factory import TInvestClientFactory
        factory = TInvestClientFactory(token=self._token, use_sandbox=self._use_sandbox)
        async with factory.create_client() as client:
            response = await with_retry(client.market_data.get_last_prices, figi=figis)
            return [
                {
                    "figi": p.figi,
                    "price": float(map_quotation(p.price)) if p.price else None,
                    "time": str(p.time) if p.time else None,
                }
                for p in response.last_prices
            ]

    async def get_candles(
        self,
        figi: str,
        from_dt: datetime,
        to_dt: datetime,
        interval: int = 4,
    ) -> list[dict]:
        from backend.app.integrations.tinvest.client_factory import TInvestClientFactory
        from t_tech.invest.schemas import CandleInterval
        factory = TInvestClientFactory(token=self._token, use_sandbox=self._use_sandbox)
        async with factory.create_client() as client:
            response = await with_retry(
                client.market_data.get_candles,
                figi=figi,
                from_=from_dt,
                to=to_dt,
                interval=CandleInterval(interval),
            )
            return [
                {
                    "open": float(map_quotation(c.open)),
                    "high": float(map_quotation(c.high)),
                    "low": float(map_quotation(c.low)),
                    "close": float(map_quotation(c.close)),
                    "volume": c.volume,
                    "time": str(c.time),
                }
                for c in response.candles
            ]
