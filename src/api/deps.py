from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from jose import JWTError

from src.core.database import get_db
from src.core.security import decode_token
from src.core.exceptions import UnauthorizedException, ForbiddenException
from src.core.redis_client import get_redis
from src.models.user import Employee
from src.repositories.user import UserRepository
from src.services.cache_service import CacheService
from src.services.broker_api_service import BrokerApiService
from src.services.analytics_service import AnalyticsService
from src.services.risk_service import RiskService
from src.services.ai_service import AiService
from src.core.config import settings

# tokenUrl points to the OAuth2 password flow endpoint used by Swagger UI
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="api/v1/auth/token",  # relative — works regardless of host/port
    auto_error=False,
)


async def get_invest_client(request: Request):
    """Returns the shared AsyncServices client from app state (legacy support)."""
    client = getattr(request.app.state, "invest_client", None)
    if client is None:
        raise HTTPException(status_code=503, detail="Invest client not initialized")
    return client


async def get_cache(db: AsyncSession = Depends(get_db)) -> CacheService:
    redis = await get_redis()
    return CacheService(redis)


async def get_broker(cache: CacheService = Depends(get_cache)) -> BrokerApiService:
    return BrokerApiService(token=settings.tinkoff_api_token, cache=cache)


async def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> Employee:
    if token is None:
        raise UnauthorizedException(detail="Authorization header missing")
    try:
        payload = decode_token(token)
    except JWTError:
        raise UnauthorizedException(detail="Invalid or expired token")

    if payload.get("type") != "access":
        raise UnauthorizedException(detail="Token is not an access token")

    login = payload.get("sub")
    repo = UserRepository(db)
    user = await repo.get_by_login(login)
    if not user or not user.is_active:
        raise UnauthorizedException(detail="User not found or deactivated")
    return user


async def require_admin(current_user: Employee = Depends(get_current_user)) -> Employee:
    if current_user.role != "admin":
        raise ForbiddenException(detail="Admin access required")
    return current_user


async def get_analytics_service(
    db: AsyncSession = Depends(get_db),
    broker: BrokerApiService = Depends(get_broker),
    cache: CacheService = Depends(get_cache),
) -> AnalyticsService:
    return AnalyticsService(session=db, broker=broker, cache=cache)


async def get_risk_service(
    broker: BrokerApiService = Depends(get_broker),
    analytics: AnalyticsService = Depends(get_analytics_service),
    cache: CacheService = Depends(get_cache),
) -> RiskService:
    return RiskService(broker=broker, analytics=analytics, cache=cache)


async def get_ai_service(
    db: AsyncSession = Depends(get_db),
    broker: BrokerApiService = Depends(get_broker),
    analytics: AnalyticsService = Depends(get_analytics_service),
    cache: CacheService = Depends(get_cache),
) -> AiService:
    return AiService(session=db, broker=broker, analytics=analytics, cache=cache)
