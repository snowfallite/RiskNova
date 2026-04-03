from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.security import hash_password
from src.core.exceptions import NotFoundException
from src.models.user import Employee
from src.repositories.user import UserRepository
from src.schemas.user import EmployeeCreate, EmployeeUpdate, EmployeeResponse
from src.api.deps import require_admin

router = APIRouter(prefix="/admin/users", tags=["Admin - Users"])


@router.get("", response_model=list[EmployeeResponse])
async def list_users(
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    repo = UserRepository(db)
    users = await repo.get_all()
    return [EmployeeResponse.model_validate(u) for u in users]


@router.post("", response_model=EmployeeResponse, status_code=201)
async def create_user(
    data: EmployeeCreate,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    from src.services.auth_service import AuthService
    svc = AuthService(db)
    user = await svc.create_user(data)
    return EmployeeResponse.model_validate(user)


@router.get("/{user_id}", response_model=EmployeeResponse)
async def get_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user:
        raise NotFoundException(detail=f"User {user_id} not found")
    return EmployeeResponse.model_validate(user)


@router.put("/{user_id}", response_model=EmployeeResponse)
async def update_user(
    user_id: int,
    data: EmployeeUpdate,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user:
        raise NotFoundException(detail=f"User {user_id} not found")

    update_dict = data.model_dump(exclude_none=True)
    if "password" in update_dict:
        update_dict["password_hash"] = hash_password(update_dict.pop("password"))
    await repo.update(user, update_dict)
    return EmployeeResponse.model_validate(user)


@router.delete("/{user_id}", status_code=204)
async def delete_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current: Employee = Depends(require_admin),
):
    if user_id == current.id:
        from src.core.exceptions import ValidationException
        raise ValidationException(detail="Cannot delete yourself")
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user:
        raise NotFoundException(detail=f"User {user_id} not found")
    await repo.delete(user)
