import math
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.exceptions import NotFoundException
from src.models.user import Employee
from src.repositories.client import ClientRepository
from src.schemas.client import ClientResponse
from src.schemas.common import PaginatedResponse
from src.api.deps import get_current_user

router = APIRouter(prefix="/clients", tags=["Clients"])


@router.get("", response_model=PaginatedResponse[ClientResponse])
async def list_clients(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    repo = ClientRepository(db)
    skip = (page - 1) * page_size
    items = await repo.get_all(skip=skip, limit=page_size)
    total = await repo.count()
    return PaginatedResponse(
        items=[ClientResponse.model_validate(c) for c in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=max(1, math.ceil(total / page_size)),
    )


@router.get("/{client_id}", response_model=ClientResponse)
async def get_client(
    client_id: int,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    repo = ClientRepository(db)
    client = await repo.get_by_id(client_id)
    if not client:
        raise NotFoundException(detail=f"Client {client_id} not found")
    return ClientResponse.model_validate(client)
