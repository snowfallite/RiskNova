"""
BrokerApiService — wraps t_tech.invest SDK for async market data access.
All public methods use cache-aside via CacheService when provided.
"""
import json
import time
from decimal import Decimal
from datetime import datetime, timezone, timedelta
from typing import Optional

from t_tech.invest import AsyncClient, InstrumentIdType, CandleInterval, RequestError
from t_tech.invest.schemas import GetAssetFundamentalsRequest

from src.core.config import settings
from src.core.exceptions import BrokerApiException
from src.services.cache_service import CacheService


_INTERVAL_MAP: dict[str, CandleInterval] = {
    "1m": CandleInterval.CANDLE_INTERVAL_1_MIN,
    "5m": CandleInterval.CANDLE_INTERVAL_5_MIN,
    "15m": CandleInterval.CANDLE_INTERVAL_15_MIN,
    "1h": CandleInterval.CANDLE_INTERVAL_HOUR,
    "1d": CandleInterval.CANDLE_INTERVAL_DAY,
    "1w": CandleInterval.CANDLE_INTERVAL_WEEK,
    "month": CandleInterval.CANDLE_INTERVAL_MONTH,
}


class BrokerApiService:
    """
    Wraps TBank Invest SDK. Uses AsyncClient as context manager per call.
    Pass a CacheService to enable caching; without it calls always hit the API.
    """

    def __init__(self, token: str, cache: Optional[CacheService] = None) -> None:
        self._token = token
        self._cache = cache

    def _client(self) -> AsyncClient:
        return AsyncClient(self._token)

    # ------------------------------------------------------------------ #
    # Converters
    # ------------------------------------------------------------------ #

    @staticmethod
    def _q2f(q) -> Optional[float]:
        """Quotation/MoneyValue → float. Returns None if input is None."""
        if q is None:
            return None
        if hasattr(q, "units") and hasattr(q, "nano"):
            return float(q.units) + float(q.nano) / 1_000_000_000
        try:
            return float(q)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _q2d(q) -> Optional[Decimal]:
        if q is None:
            return None
        if hasattr(q, "units") and hasattr(q, "nano"):
            return Decimal(q.units) + Decimal(q.nano) / Decimal(1_000_000_000)
        try:
            return Decimal(str(q))
        except Exception:
            return None

    # ------------------------------------------------------------------ #
    # Search
    # ------------------------------------------------------------------ #

    async def search_instruments(
        self, query: str, limit: int = 20, only_tradeable: bool = True
    ) -> list[dict]:
        """Search instruments by ticker/name. Cached TTL from config."""
        key = f"search:instruments:{hash(query.lower())}"
        if self._cache:
            cached = await self._cache.get_json(key)
            if cached is not None:
                return cached

        try:
            async with self._client() as client:
                resp = await client.instruments.find_instrument(
                    query=query,
                    api_trade_available_flag=only_tradeable,
                )
        except RequestError as exc:
            raise BrokerApiException(detail=f"Broker search error: {exc}") from exc

        results = [
            {
                "uid": inst.uid,
                "figi": inst.figi,
                "ticker": inst.ticker,
                "isin": inst.isin,
                "name": inst.name,
                "instrument_type": str(inst.instrument_type),
                "api_trade_available": bool(inst.api_trade_available_flag),
            }
            for inst in resp.instruments[:limit]
        ]

        if self._cache:
            await self._cache.set_json(key, results, settings.cache_ttl_search)

        return results

    # ------------------------------------------------------------------ #
    # Price
    # ------------------------------------------------------------------ #

    async def get_price(
        self, uid: str, force_refresh: bool = False
    ) -> dict:
        """Get last price for instrument by UID."""
        key = f"instrument:{uid}:price"
        if self._cache and not force_refresh:
            cached = await self._cache.get_json(key)
            if cached is not None:
                cached["cached"] = True
                return cached

        try:
            async with self._client() as client:
                t0 = time.monotonic()
                instr_resp = await client.instruments.get_instrument_by(
                    id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID,
                    id=uid,
                    class_code="",
                )
                instr = instr_resp.instrument
                prices_resp = await client.market_data.get_last_prices(figi=[instr.figi])
                elapsed_ms = int((time.monotonic() - t0) * 1000)
        except RequestError as exc:
            raise BrokerApiException(detail=f"Broker price error: {exc}") from exc

        price_obj = prices_resp.last_prices[0] if prices_resp.last_prices else None
        price_val = self._q2f(price_obj.price) if price_obj else None

        # Bonds are quoted as % of face value — convert to absolute RUB price
        instrument_type_str = str(getattr(instr, "instrument_type", "")).lower()
        if "bond" in instrument_type_str and price_val is not None:
            nominal = self._q2f(getattr(instr, "nominal", None))
            if nominal is None or nominal == 0:
                nominal = 1000.0  # default for Russian bonds
            price_val = round(price_val / 100.0 * nominal, 2)

        # Use the exchange quote timestamp when available (avoids server clock drift)
        try:
            pt = price_obj.time if price_obj else None
            if pt is not None and hasattr(pt, "ToDatetime"):
                quote_time = pt.ToDatetime(tzinfo=timezone.utc).isoformat()
            elif isinstance(pt, datetime):
                quote_time = (pt if pt.tzinfo else pt.replace(tzinfo=timezone.utc)).isoformat()
            else:
                quote_time = datetime.now(timezone.utc).isoformat()
        except Exception:
            quote_time = datetime.now(timezone.utc).isoformat()

        result = {
            "uid": uid,
            "figi": instr.figi,
            "price": price_val or 0.0,
            "currency": instr.currency,
            "change_percent": None,
            "cached": False,
            "updated_at": quote_time,
        }

        if self._cache and price_val is not None:
            await self._cache.set_json(key, result, settings.cache_ttl_price)

        return result

    # ------------------------------------------------------------------ #
    # Brand logo
    # ------------------------------------------------------------------ #

    _CDN_BASE = "https://invest-brands.cdn-tinkoff.ru/"

    async def get_logo_url(self, uid: str, size: int = 160) -> str | None:
        """
        Return the CDN logo URL for an instrument, using the same approach as
        test.py: resolve uid → typed instrument (share_by / bond_by / …) →
        brand.logo_name → construct CDN URL.

        Result is cached for 24 hours because logos change rarely.
        """
        cache_key = f"instrument:{uid}:logo"
        if self._cache:
            cached = await self._cache.get_json(cache_key)
            if cached is not None:
                return cached.get("url")  # may be None (stored as {"url": null})

        url: str | None = None
        try:
            async with self._client() as client:
                # Step 1 — get base instrument to determine instrument_type
                base_resp = await client.instruments.get_instrument_by(
                    id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID,
                    id=uid,
                    class_code="",
                )
                raw_type = str(getattr(base_resp.instrument, "instrument_type", "")).lower()

                # Step 2 — pick the typed method that carries brand info
                # (mirrors test.py method_map; "future" catches both "future" and "futures")
                typed_method = None
                if "share" in raw_type or "stock" in raw_type:
                    typed_method = client.instruments.share_by
                elif "bond" in raw_type:
                    typed_method = client.instruments.bond_by
                elif "etf" in raw_type or "fund" in raw_type:
                    typed_method = client.instruments.etf_by
                elif "future" in raw_type:
                    typed_method = client.instruments.future_by
                elif "currency" in raw_type:
                    typed_method = client.instruments.currency_by

                if typed_method is None:
                    return None

                typed_resp = await typed_method(
                    id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID,
                    id=uid,
                    class_code="",
                )
                brand = getattr(typed_resp.instrument, "brand", None)

                if brand and getattr(brand, "logo_name", None):
                    name_base = brand.logo_name.rsplit(".", 1)[0]
                    url = f"{self._CDN_BASE}{name_base}x{size}.png"

        except RequestError:
            pass  # return None silently — logo is cosmetic

        # Cache even when url is None so we don't hammer the API repeatedly
        if self._cache:
            await self._cache.set_json(cache_key, {"url": url}, 86_400)

        return url

    # ------------------------------------------------------------------ #
    # Bond details
    # ------------------------------------------------------------------ #

    @staticmethod
    def _coupon_type_label(coupon_type) -> str:
        s = str(coupon_type).lower()
        if "fix" in s:
            return "Фиксированный"
        if "float" in s:
            return "Плавающий"
        if "variable" in s:
            return "Переменный"
        return "Иной"

    async def get_bond_details(self, uid: str) -> dict:
        """
        Return full bond parameters: nominal, НКД, coupon schedule, yield metrics.
        Mirrors the approach in test2.py but uses the async SDK.
        """
        cache_key = f"instrument:{uid}:bond_details"
        if self._cache:
            cached = await self._cache.get_json(cache_key)
            if cached is not None:
                cached["cached"] = True
                return cached

        try:
            async with self._client() as client:
                now = datetime.now(timezone.utc)

                # ── Bond metadata ──────────────────────────────────────────
                bond_resp = await client.instruments.bond_by(
                    id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID,
                    id=uid,
                    class_code="",
                )
                bond = bond_resp.instrument

                nominal = self._q2f(bond.nominal) or 1000.0
                coupon_qty = int(getattr(bond, "coupon_quantity_per_year", 0) or 0)
                amortization = bool(getattr(bond, "amortization_flag", False))
                floating = bool(getattr(bond, "floating_coupon_flag", False))

                raw_maturity = getattr(bond, "maturity_date", None)
                # Perpetual bonds have epoch date or None
                if raw_maturity and raw_maturity.year > 2000:
                    maturity_date = raw_maturity
                else:
                    maturity_date = None

                # ── НКД (accrued coupon interest) ──────────────────────────
                aci_val = 0.0
                aci_pct = 0.0
                try:
                    aci_resp = await client.instruments.get_accrued_interests(
                        instrument_id=uid,
                        from_=now,
                        to=now,
                    )
                    if aci_resp.accrued_interests:
                        a = aci_resp.accrued_interests[0]
                        aci_val = float(self._q2d(a.value) or 0)
                        aci_pct = float(self._q2d(a.value_percent) or 0)
                except Exception:
                    pass

                # ── Coupon schedule ────────────────────────────────────────
                coupons: list[dict] = []
                try:
                    placement = getattr(bond, "placement_date", None)
                    from_dt = placement if (placement and placement.year > 2000) \
                        else datetime(2020, 1, 1, tzinfo=timezone.utc)
                    to_dt = maturity_date or (now + timedelta(days=3650))

                    coup_resp = await client.instruments.get_bond_coupons(
                        instrument_id=uid,
                        from_=from_dt,
                        to=to_dt,
                    )
                    now_ts = now.timestamp()
                    for c in coup_resp.events:
                        coupons.append({
                            "coupon_number": c.coupon_number,
                            "coupon_date": c.coupon_date.isoformat(),
                            "pay_one_bond": float(self._q2d(c.pay_one_bond) or 0),
                            "coupon_type": self._coupon_type_label(c.coupon_type),
                            "is_paid": c.coupon_date.timestamp() < now_ts,
                        })
                except Exception:
                    pass

                # Sort ascending by date
                coupons.sort(key=lambda x: x["coupon_date"])

                paid_count = sum(1 for c in coupons if c["is_paid"])

                # Reference coupon = next upcoming (or last paid if all paid)
                ref = next((c for c in coupons if not c["is_paid"]), None) \
                    or (coupons[-1] if coupons else None)
                pay_one = ref["pay_one_bond"] if ref else 0.0
                coupon_type_str = ref["coupon_type"] if ref else ("Плавающий" if floating else "Фиксированный")

                # Annual coupon income
                annual_coupon = pay_one * coupon_qty
                coupon_rate = round(annual_coupon / nominal * 100, 2) if nominal else 0.0

                # Yield metrics (need current price)
                current_yield_val = None
                simple_ytm = None
                try:
                    price_data = await self.get_price(uid)
                    curr_price = price_data.get("price", 0.0)
                    if curr_price > 0 and annual_coupon > 0:
                        current_yield_val = round(annual_coupon / curr_price * 100, 2)
                        if maturity_date and maturity_date > now:
                            years = (maturity_date - now).days / 365.0
                            if years > 0:
                                simple_ytm = round(
                                    (annual_coupon + (nominal - curr_price) / years)
                                    / ((nominal + curr_price) / 2)
                                    * 100, 2
                                )
                except Exception:
                    pass

        except RequestError as exc:
            raise BrokerApiException(detail=f"Bond details error: {exc}") from exc

        result = {
            "uid": uid,
            "nominal": nominal,
            "aci": aci_val,
            "aci_percent": aci_pct,
            "amortization": amortization,
            "coupon_qty_per_year": coupon_qty,
            "coupon_rate": coupon_rate,
            "pay_one_bond": pay_one,
            "current_yield": current_yield_val,
            "simple_ytm": simple_ytm,
            "maturity_date": maturity_date.isoformat() if maturity_date else None,
            "coupon_type": coupon_type_str,
            "floating_coupon": floating,
            "paid_coupons_count": paid_count,
            "total_coupons": len(coupons),
            "coupons": coupons,
            "cached": False,
        }

        if self._cache:
            await self._cache.set_json(cache_key, result, 3_600)

        return result

    # ------------------------------------------------------------------ #
    # Share dividends
    # ------------------------------------------------------------------ #

    async def get_share_dividends(self, uid: str) -> dict:
        """
        Return dividend history for a share (up to 10 years back + announced future).
        Mirrors the get_dividends call in test2.py.
        """
        cache_key = f"instrument:{uid}:dividends"
        if self._cache:
            cached = await self._cache.get_json(cache_key)
            if cached is not None:
                cached["cached"] = True
                return cached

        try:
            async with self._client() as client:
                now = datetime.now(timezone.utc)
                divs_resp = await client.instruments.get_dividends(
                    instrument_id=uid,
                    from_=now - timedelta(days=365 * 10),
                    to=now + timedelta(days=365),      # include announced future
                )

                dividends = []
                for d in divs_resp.dividends:
                    dividends.append({
                        "record_date": d.record_date.isoformat() if getattr(d, "record_date", None) else None,
                        "payment_date": d.payment_date.isoformat() if getattr(d, "payment_date", None) else None,
                        "declared_date": d.declared_date.isoformat() if getattr(d, "declared_date", None) else None,
                        "last_buy_date": d.last_buy_date.isoformat() if getattr(d, "last_buy_date", None) else None,
                        "dividend_net": float(self._q2d(d.dividend_net) or 0),
                        "yield_value": float(self._q2d(d.yield_value) or 0),
                    })

        except RequestError as exc:
            raise BrokerApiException(detail=f"Dividends error: {exc}") from exc

        result = {"uid": uid, "dividends": dividends, "cached": False}

        if self._cache:
            await self._cache.set_json(cache_key, result, 3_600 * 6)

        return result

    # ------------------------------------------------------------------ #
    # Fundamentals
    # ------------------------------------------------------------------ #

    async def get_fundamentals(
        self, uid: str, force_refresh: bool = False
    ) -> dict:
        """
        Get fundamental data using TBank get_asset_fundamentals API.
        First resolves instrument UID → asset_uid, then fetches fundamentals.
        """
        key = f"instrument:{uid}:fundamentals"
        if self._cache and not force_refresh:
            cached = await self._cache.get_json(key)
            if cached is not None:
                cached["cached"] = True
                return cached

        try:
            async with self._client() as client:
                # Resolve asset_uid
                asset_uid = uid
                try:
                    instr_resp = await client.instruments.get_instrument_by(
                        id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID,
                        id=uid,
                        class_code="",
                    )
                    if instr_resp.instrument and instr_resp.instrument.asset_uid:
                        asset_uid = instr_resp.instrument.asset_uid
                except Exception:
                    pass

                req = GetAssetFundamentalsRequest(assets=[asset_uid])
                fund_resp = await client.instruments.get_asset_fundamentals(request=req)
        except RequestError as exc:
            raise BrokerApiException(detail=f"Broker fundamentals error: {exc}") from exc

        if not fund_resp.fundamentals:
            return {"uid": uid, "cached": False}

        f = fund_resp.fundamentals[0]
        result = {
            "uid": uid,
            "asset_uid": getattr(f, "asset_uid", None),
            "currency": getattr(f, "currency", None),
            "market_capitalization": self._q2f(getattr(f, "market_capitalization", None)),
            "price_to_sales_ttm": self._q2f(getattr(f, "price_to_sales_ttm", None)),
            "dividend_yield_daily_ttm": self._q2f(getattr(f, "dividend_yield_daily_ttm", None)),
            "dividend_rate_ttm": self._q2f(getattr(f, "dividend_rate_ttm", None)),
            "beta": self._q2f(getattr(f, "beta", None)),
            "high_price_last_52_weeks": self._q2f(
                getattr(f, "high_price_last_52_weeks",
                        getattr(f, "high_price_last52_weeks", None))
            ),
            "low_price_last_52_weeks": self._q2f(
                getattr(f, "low_price_last_52_weeks",
                        getattr(f, "low_price_last52_weeks", None))
            ),
            "free_float": self._q2f(getattr(f, "free_float", None)),
            "average_daily_volume_last_10_days": self._q2f(
                getattr(f, "average_daily_volume_last_10_days", None)
            ),
            "cached": False,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        if self._cache:
            await self._cache.set_json(key, result, settings.cache_ttl_fundamentals)

        return result

    # ------------------------------------------------------------------ #
    # Candles
    # ------------------------------------------------------------------ #

    async def get_candles(
        self,
        figi: str,
        from_date: datetime,
        to_date: datetime,
        interval: str = "1d",
    ) -> list[dict]:
        """Get OHLCV candles. Uses streaming get_all_candles."""
        sdk_interval = _INTERVAL_MAP.get(interval, CandleInterval.CANDLE_INTERVAL_DAY)
        candles = []
        try:
            async with self._client() as client:
                async for candle in client.get_all_candles(
                    figi=figi,
                    from_=from_date,
                    to=to_date,
                    interval=sdk_interval,
                ):
                    candles.append({
                        "time": candle.time.isoformat(),
                        "open": self._q2f(candle.open) or 0.0,
                        "high": self._q2f(candle.high) or 0.0,
                        "low": self._q2f(candle.low) or 0.0,
                        "close": self._q2f(candle.close) or 0.0,
                        "volume": candle.volume,
                        "is_complete": bool(candle.is_complete),
                    })
        except RequestError as exc:
            raise BrokerApiException(detail=f"Broker candles error: {exc}") from exc
        return candles

    async def get_candles_by_uid(
        self,
        uid: str,
        from_date: datetime,
        to_date: datetime,
        interval: str = "1d",
    ) -> list[dict]:
        """Get OHLCV candles by instrument UID (resolves uid → figi internally)."""
        key = f"instrument:{uid}:candles:{interval}:{from_date.strftime('%Y%m%d')}:{to_date.strftime('%Y%m%d')}"
        if self._cache:
            cached = await self._cache.get_json(key)
            if cached is not None:
                return cached

        try:
            async with self._client() as client:
                instr_resp = await client.instruments.get_instrument_by(
                    id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID,
                    id=uid,
                    class_code="",
                )
                figi = instr_resp.instrument.figi
        except RequestError as exc:
            raise BrokerApiException(detail=f"Broker uid→figi error: {exc}") from exc

        candles = await self.get_candles(figi, from_date, to_date, interval)

        if self._cache and candles:
            # Short intervals — cache for less time
            ttl = 300 if interval in ("1m", "5m", "15m", "1h") else 3_600
            await self._cache.set_json(key, candles, ttl)

        return candles

    # ------------------------------------------------------------------ #
    # Instrument info
    # ------------------------------------------------------------------ #

    async def get_instrument_info(self, uid: str) -> dict:
        """Get instrument metadata by UID."""
        try:
            async with self._client() as client:
                resp = await client.instruments.get_instrument_by(
                    id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_UID,
                    id=uid,
                    class_code="",
                )
                instr = resp.instrument
                return {
                    "uid": instr.uid,
                    "figi": instr.figi,
                    "isin": instr.isin,
                    "ticker": instr.ticker,
                    "name": instr.name,
                    "currency": instr.currency,
                    "lot": instr.lot,
                    "instrument_type": str(instr.instrument_type),
                    "sector": getattr(instr, "sector", None) or None,
                    "country": getattr(instr, "country_of_risk_name", None) or None,
                }
        except RequestError as exc:
            raise BrokerApiException(detail=f"Broker instrument info error: {exc}") from exc
