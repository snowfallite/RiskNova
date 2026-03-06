from datetime import datetime, timedelta

from t_tech.invest import AsyncClient
from t_tech.invest.schemas import GetDividendsRequest

from backend.app.integrations.tinvest.exceptions import with_retry
from backend.app.integrations.tinvest.mappers import map_quotation


class TInvestInstrumentsService:
    def __init__(self, client: AsyncClient):
        self._client = client

    async def find_instrument(self, query: str) -> list[dict]:
        response = await with_retry(self._client.instruments.find_instrument, query=query)
        return [
            {
                "figi": i.figi,
                "ticker": i.ticker,
                "isin": i.isin,
                "name": i.name,
                "instrument_type": i.instrument_type,
                "class_code": i.class_code,
            }
            for i in response.instruments
        ]

    async def build_uid_map(self, instrument_type: str = "shares") -> dict[str, str]:
        if instrument_type == "shares":
            response = await with_retry(self._client.instruments.shares)
        elif instrument_type == "bonds":
            response = await with_retry(self._client.instruments.bonds)
        elif instrument_type == "etfs":
            response = await with_retry(self._client.instruments.etfs)
        else:
            return {}
        return {i.ticker: i.uid for i in response.instruments}

    async def get_all_instruments(self, instrument_type: str = "shares") -> list[dict]:
        if instrument_type == "shares":
            response = await with_retry(self._client.instruments.shares)
        elif instrument_type == "bonds":
            response = await with_retry(self._client.instruments.bonds)
        elif instrument_type == "etfs":
            response = await with_retry(self._client.instruments.etfs)
        else:
            return []
        return [
            {
                "figi": i.figi,
                "ticker": i.ticker,
                "isin": i.isin,
                "uid": i.uid,
                "name": i.name,
                "currency": i.currency,
                "lot": i.lot,
                "exchange": i.exchange,
                "class_code": i.class_code,
            }
            for i in response.instruments
        ]

    async def get_dividends(self, uid: str, months_back: int = 12, months_forward: int = 12) -> list[dict]:
        request = GetDividendsRequest(
            instrument_id=uid,
            from_=datetime.utcnow() - timedelta(days=months_back * 30),
            to=datetime.utcnow() + timedelta(days=months_forward * 30),
        )
        response = await with_retry(self._client.instruments.get_dividends, request=request)
        return [
            {
                "record_date": div.record_date,
                "amount": float(map_quotation(div.dividend_net)),
                "currency": div.dividend_net.currency if div.dividend_net else "RUB",
            }
            for div in response.dividends
        ]

    async def get_fundamentals(self, uids: list[str]) -> list[dict]:
        try:
            response = await with_retry(
                self._client.instruments.get_asset_fundamentals,
                assets=uids,
            )
            return [
                {
                    "uid": f.asset_uid,
                    "pe": float(f.pe) if f.pe else None,
                    "pb": float(f.pb) if f.pb else None,
                    "ps": float(f.ps) if f.ps else None,
                    "ev_ebitda": float(f.ev_to_ebitda) if f.ev_to_ebitda else None,
                    "beta": float(f.beta) if f.beta else None,
                    "market_cap": float(f.market_capitalization) if f.market_capitalization else None,
                    "roe": float(f.roe) if f.roe else None,
                    "roa": float(f.roa) if f.roa else None,
                }
                for f in response.fundamentals
            ]
        except Exception:
            return []
