from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.exceptions import NotFoundException
from src.models.user import Employee
from src.models.client import Client
from src.repositories.client import ClientRepository
from src.schemas.client import ClientCreate, ClientUpdate, ClientResponse
from src.schemas.common import PaginatedResponse
from src.api.deps import require_admin

router = APIRouter(prefix="/admin/clients", tags=["Admin - Clients"])


@router.get("", response_model=PaginatedResponse[ClientResponse])
async def list_clients(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    repo = ClientRepository(db)
    skip = (page - 1) * page_size
    items = await repo.get_all(skip=skip, limit=page_size)
    total = await repo.count()
    import math
    return PaginatedResponse(
        items=[ClientResponse.model_validate(c) for c in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=max(1, math.ceil(total / page_size)),
    )


@router.post("", response_model=ClientResponse, status_code=201)
async def create_client(
    data: ClientCreate,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    repo = ClientRepository(db)
    client = Client(**data.model_dump())
    created = await repo.create(client)
    return ClientResponse.model_validate(created)


@router.get("/{client_id}", response_model=ClientResponse)
async def get_client(
    client_id: int,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    repo = ClientRepository(db)
    client = await repo.get_by_id(client_id)
    if not client:
        raise NotFoundException(detail=f"Client {client_id} not found")
    return ClientResponse.model_validate(client)


@router.put("/{client_id}", response_model=ClientResponse)
async def update_client(
    client_id: int,
    data: ClientUpdate,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    repo = ClientRepository(db)
    client = await repo.get_by_id(client_id)
    if not client:
        raise NotFoundException(detail=f"Client {client_id} not found")
    await repo.update(client, data.model_dump(exclude_none=True))
    return ClientResponse.model_validate(client)


@router.delete("/{client_id}", status_code=204)
async def delete_client(
    client_id: int,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    repo = ClientRepository(db)
    client = await repo.get_by_id(client_id)
    if not client:
        raise NotFoundException(detail=f"Client {client_id} not found")
    await repo.delete(client)
