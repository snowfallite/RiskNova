from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.dependencies.auth import require_admin
from backend.app.core.exceptions import ConflictException, NotFoundException
from backend.app.core.security import security_service
from backend.app.db.models.user import User
from backend.app.db.repositories.user_repo import UserRepository
from backend.app.db.session import get_db
from backend.app.schemas.common import PaginatedResponse, PaginationMeta, SingleResponse
from backend.app.schemas.user import UserCreate, UserResponse, UserUpdate

router = APIRouter()


def _map_user(user: User) -> UserResponse:
    return UserResponse(
        id=str(user.id),
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.get("/", response_model=PaginatedResponse[UserResponse])
async def list_users(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: str | None = None,
    sort_by: str | None = None,
    sort_order: str = Query("asc", pattern="^(asc|desc)$"),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    repo = UserRepository(db)
    users, total = await repo.get_all(
        page=page, per_page=per_page, search=search,
        sort_by=sort_by, sort_order=sort_order,
    )
    return PaginatedResponse(
        data=[_map_user(u) for u in users],
        meta=PaginationMeta(page=page, per_page=per_page, total=total),
    )


@router.post("/", response_model=SingleResponse[UserResponse], status_code=201)
async def create_user(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    repo = UserRepository(db)
    existing = await repo.get_by_email(data.email)
    if existing:
        raise ConflictException("User with this email already exists")

    user = await repo.create(
        email=data.email,
        password_hash=security_service.hash_password(data.password),
        first_name=data.first_name,
        last_name=data.last_name,
        role=data.role,
    )
    return SingleResponse(data=_map_user(user))


@router.get("/{user_id}", response_model=SingleResponse[UserResponse])
async def get_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user:
        raise NotFoundException("User", user_id)
    return SingleResponse(data=_map_user(user))


@router.put("/{user_id}", response_model=SingleResponse[UserResponse])
async def update_user(
    user_id: UUID,
    data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user:
        raise NotFoundException("User", user_id)

    update_data = data.model_dump(exclude_unset=True)
    user = await repo.update(user, **update_data)
    return SingleResponse(data=_map_user(user))


@router.delete("/{user_id}")
async def delete_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user:
        raise NotFoundException("User", user_id)
    await repo.delete(user)
    return SingleResponse(data={"message": "User deleted"})
