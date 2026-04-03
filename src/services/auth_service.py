from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from jose import JWTError

from src.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from src.core.exceptions import UnauthorizedException, NotFoundException, ConflictException
from src.models.user import Employee
from src.repositories.user import UserRepository
from src.schemas.auth import TokenResponse
from src.schemas.user import EmployeeCreate


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self._repo = UserRepository(session)

    async def authenticate(self, login: str, password: str) -> TokenResponse:
        user = await self._repo.get_by_login(login)
        if not user:
            raise UnauthorizedException(detail="Invalid credentials")
        if not user.is_active:
            raise UnauthorizedException(detail="Account is deactivated")
        if not verify_password(password, user.password_hash):
            raise UnauthorizedException(detail="Invalid credentials")

        # Update last login
        await self._repo.update(user, {"last_login": datetime.now(timezone.utc)})

        access_token = create_access_token(subject=user.login, role=user.role)
        refresh_token = create_refresh_token(subject=user.login, role=user.role)

        from src.core.config import settings
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.access_token_expire_minutes * 60,
        )

    async def refresh(self, refresh_token: str) -> TokenResponse:
        try:
            payload = decode_token(refresh_token)
        except JWTError:
            raise UnauthorizedException(detail="Invalid or expired refresh token")

        if payload.get("type") != "refresh":
            raise UnauthorizedException(detail="Token is not a refresh token")

        login = payload.get("sub")
        role = payload.get("role", "analyst")
        user = await self._repo.get_by_login(login)
        if not user or not user.is_active:
            raise UnauthorizedException(detail="User not found or deactivated")

        access_token = create_access_token(subject=login, role=role)
        new_refresh = create_refresh_token(subject=login, role=role)

        from src.core.config import settings
        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh,
            expires_in=settings.access_token_expire_minutes * 60,
        )

    async def get_current_user(self, token: str) -> Employee:
        try:
            payload = decode_token(token)
        except JWTError:
            raise UnauthorizedException(detail="Invalid or expired token")

        if payload.get("type") != "access":
            raise UnauthorizedException(detail="Token is not an access token")

        login = payload.get("sub")
        user = await self._repo.get_by_login(login)
        if not user:
            raise UnauthorizedException(detail="User not found")
        if not user.is_active:
            raise UnauthorizedException(detail="Account is deactivated")
        return user

    async def create_user(self, data: EmployeeCreate) -> Employee:
        existing = await self._repo.get_by_login(data.login)
        if existing:
            raise ConflictException(detail=f"Login '{data.login}' already exists")
        user = Employee(
            login=data.login,
            password_hash=hash_password(data.password),
            full_name=data.full_name,
            email=data.email,
            role=data.role,
            is_active=data.is_active,
        )
        return await self._repo.create(user)
