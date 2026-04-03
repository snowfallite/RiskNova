from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.services.auth_service import AuthService
from src.schemas.auth import LoginRequest, TokenResponse, RefreshRequest
from src.schemas.user import CurrentUserResponse
from src.api.deps import get_current_user
from src.models.user import Employee

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/login", response_model=TokenResponse)
async def login(
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)
    return await service.authenticate(data.login, data.password)


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="OAuth2 login (Swagger UI)",
    include_in_schema=True,
)
async def oauth2_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    """OAuth2 Password Flow endpoint for Swagger UI authorization."""
    service = AuthService(db)
    return await service.authenticate(form_data.username, form_data.password)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)
    return await service.refresh(data.refresh_token)


@router.get("/me", response_model=CurrentUserResponse)
async def get_me(current_user: Employee = Depends(get_current_user)):
    return CurrentUserResponse.model_validate(current_user)
