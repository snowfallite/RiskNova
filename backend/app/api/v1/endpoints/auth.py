from uuid import UUID

from fastapi import APIRouter, Cookie, Depends, Response, Request
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.exceptions import UnauthorizedException
from backend.app.core.security import security_service
from backend.app.db.repositories.user_repo import UserRepository
from backend.app.db.session import get_db
from backend.app.schemas.auth import LoginRequest, TokenResponse, UserMe
from backend.app.schemas.common import SingleResponse
from backend.app.api.v1.dependencies.auth import get_current_user
from backend.app.db.models.user import User

router = APIRouter()


@router.post("/login", response_model=SingleResponse[TokenResponse])
async def login(data: LoginRequest, response: Response, db: AsyncSession = Depends(get_db)):
    repo = UserRepository(db)
    user = await repo.get_by_email(data.email)

    if not user or not security_service.verify_password(data.password, user.password_hash):
        raise UnauthorizedException("Invalid email or password")

    if not user.is_active:
        raise UnauthorizedException("Account is deactivated")

    access_token = security_service.create_access_token(user.id, user.role)
    refresh_token = security_service.create_refresh_token(user.id)

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=7 * 24 * 60 * 60,
    )

    return SingleResponse(data=TokenResponse(access_token=access_token))


@router.post("/refresh", response_model=SingleResponse[TokenResponse])
async def refresh(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    token = request.cookies.get("refresh_token")
    if not token:
        raise UnauthorizedException("Refresh token missing")

    payload = security_service.decode_token(token)
    if not payload or payload.get("type") != "refresh":
        raise UnauthorizedException("Invalid refresh token")

    user = await db.get(User, UUID(payload["sub"]))
    if not user or not user.is_active:
        raise UnauthorizedException("User not found or deactivated")

    access_token = security_service.create_access_token(user.id, user.role)
    new_refresh = security_service.create_refresh_token(user.id)

    response.set_cookie(
        key="refresh_token",
        value=new_refresh,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=7 * 24 * 60 * 60,
    )

    return SingleResponse(data=TokenResponse(access_token=access_token))


@router.post("/logout")
async def logout(response: Response, user: User = Depends(get_current_user)):
    response.delete_cookie("refresh_token")
    return SingleResponse(data={"message": "Logged out"})


@router.get("/me", response_model=SingleResponse[UserMe])
async def me(user: User = Depends(get_current_user)):
    return SingleResponse(
        data=UserMe(
            id=str(user.id),
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            role=user.role,
            is_active=user.is_active,
        )
    )
