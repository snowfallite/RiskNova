from fastapi import APIRouter

from backend.app.api.v1.endpoints import (
    auth,
    users,
    issuers,
    instruments,
    clients,
    portfolios,
    reports,
    ai,
    admin,
    market,
)

api_v1_router = APIRouter()

api_v1_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_v1_router.include_router(users.router, prefix="/users", tags=["Users"])
api_v1_router.include_router(issuers.router, prefix="/issuers", tags=["Issuers"])
api_v1_router.include_router(instruments.router, prefix="/instruments", tags=["Instruments"])
api_v1_router.include_router(clients.router, prefix="/clients", tags=["Clients"])
api_v1_router.include_router(portfolios.router, prefix="/portfolios", tags=["Portfolios"])
api_v1_router.include_router(reports.router, prefix="/reports", tags=["Reports"])
api_v1_router.include_router(ai.router, prefix="/ai", tags=["AI Agent"])
api_v1_router.include_router(admin.router, prefix="/admin", tags=["Admin"])
api_v1_router.include_router(market.router, prefix="/market", tags=["Market"])
