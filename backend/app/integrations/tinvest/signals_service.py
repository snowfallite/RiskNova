from t_tech.invest import AsyncClient

from backend.app.integrations.tinvest.exceptions import with_retry


class SignalsService:
    def __init__(self, client: AsyncClient):
        self._client = client

    async def get_signals(self, uid: str) -> list[dict]:
        try:
            response = await with_retry(
                self._client.signals.get_signals,
                instrument_id=uid,
            )
            return [
                {
                    "signal_type": str(s.signal_type),
                    "target_price": float(s.target_price) if s.target_price else None,
                    "stop_price": float(s.stop_price) if s.stop_price else None,
                    "probability": float(s.probability) if s.probability else None,
                }
                for s in response.signals
            ]
        except Exception:
            return []
