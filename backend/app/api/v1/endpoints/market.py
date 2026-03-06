from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.dependencies.auth import get_current_user
from backend.app.db.models.user import User
from backend.app.db.repositories.settings_repo import SettingsRepository
from backend.app.db.session import get_db
from backend.app.schemas.common import SingleResponse

router = APIRouter()


@router.get("/last-prices")
async def get_last_prices(
    figi: list[str] = Query(...),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        from backend.app.integrations.tinvest.market_data_service import MarketDataService
        settings_repo = SettingsRepository(db)
        token = await settings_repo.get("tinvest_token")
        sandbox = await settings_repo.get_bool("tinvest_use_sandbox", True)

        if not token:
            return SingleResponse(data={"prices": [], "cached": True, "message": "T-Invest token not configured"})

        service = MarketDataService(token=token, use_sandbox=sandbox)
        prices = await service.get_last_prices(figi)
        return SingleResponse(data={"prices": prices})
    except Exception as e:
        return SingleResponse(data={"prices": [], "error": str(e)})


@router.get("/status")
async def get_market_status(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        settings_repo = SettingsRepository(db)
        token = await settings_repo.get("tinvest_token")
        sandbox = await settings_repo.get_bool("tinvest_use_sandbox", True)

        if not token:
            return SingleResponse(data={
                "available": False,
                "mode": "sandbox" if sandbox else "production",
                "message": "T-Invest token not configured",
            })

        from backend.app.integrations.tinvest.client_factory import TInvestClientFactory
        factory = TInvestClientFactory(token=token, use_sandbox=sandbox)
        async with factory.create_client() as client:
            await client.users.get_accounts()

        return SingleResponse(data={
            "available": True,
            "mode": "sandbox" if sandbox else "production",
            "message": "API available",
        })
    except Exception as e:
        return SingleResponse(data={
            "available": False,
            "mode": "unknown",
            "message": str(e),
        })
