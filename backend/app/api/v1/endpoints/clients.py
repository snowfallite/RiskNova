from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.dependencies.auth import get_current_user
from backend.app.core.exceptions import NotFoundException
from backend.app.db.models.client import Client
from backend.app.db.models.user import User
from backend.app.db.repositories.client_repo import ClientRepository
from backend.app.db.session import get_db
from backend.app.schemas.client import ClientCreate, ClientResponse, ClientUpdate
from backend.app.schemas.common import PaginatedResponse, PaginationMeta, SingleResponse

router = APIRouter()


async def _map_client(client: Client, repo: ClientRepository) -> ClientResponse:
    count = await repo.get_portfolio_count(client.id)
    return ClientResponse(
        id=str(client.id),
        first_name=client.first_name,
        last_name=client.last_name,
        middle_name=client.middle_name,
        email=client.email,
        phone=client.phone,
        birth_date=client.birth_date,
        risk_profile_id=client.risk_profile_id,
        risk_profile_name=client.risk_profile.name if client.risk_profile else None,
        notes=client.notes,
        portfolio_count=count,
        created_at=client.created_at,
        updated_at=client.updated_at,
    )


@router.get("/", response_model=PaginatedResponse[ClientResponse])
async def list_clients(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: str | None = None,
    sort_by: str | None = None,
    sort_order: str = Query("asc", pattern="^(asc|desc)$"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = ClientRepository(db)
    clients, total = await repo.get_all(
        page=page, per_page=per_page, search=search,
        sort_by=sort_by, sort_order=sort_order,
    )
    data = [await _map_client(c, repo) for c in clients]
    return PaginatedResponse(
        data=data,
        meta=PaginationMeta(page=page, per_page=per_page, total=total),
    )


@router.post("/", response_model=SingleResponse[ClientResponse], status_code=201)
async def create_client(
    data: ClientCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = ClientRepository(db)
    client = await repo.create(**data.model_dump())
    return SingleResponse(data=await _map_client(client, repo))


@router.get("/{client_id}", response_model=SingleResponse[ClientResponse])
async def get_client(
    client_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = ClientRepository(db)
    client = await repo.get_by_id(client_id)
    if not client:
        raise NotFoundException("Client", client_id)
    return SingleResponse(data=await _map_client(client, repo))


@router.put("/{client_id}", response_model=SingleResponse[ClientResponse])
async def update_client(
    client_id: UUID,
    data: ClientUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = ClientRepository(db)
    client = await repo.get_by_id(client_id)
    if not client:
        raise NotFoundException("Client", client_id)
    client = await repo.update(client, **data.model_dump(exclude_unset=True))
    return SingleResponse(data=await _map_client(client, repo))


@router.delete("/{client_id}")
async def delete_client(
    client_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = ClientRepository(db)
    client = await repo.get_by_id(client_id)
    if not client:
        raise NotFoundException("Client", client_id)
    await repo.delete(client)
    return SingleResponse(data={"message": "Client deleted"})
