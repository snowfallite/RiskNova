from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.dependencies.auth import get_current_user, require_admin
from backend.app.core.exceptions import NotFoundException
from backend.app.db.models.issuer import Issuer
from backend.app.db.models.user import User
from backend.app.db.repositories.issuer_repo import IssuerRepository
from backend.app.db.session import get_db
from backend.app.schemas.common import PaginatedResponse, PaginationMeta, SingleResponse
from backend.app.schemas.issuer import IssuerCreate, IssuerResponse, IssuerUpdate

router = APIRouter()


async def _map_issuer(issuer: Issuer, repo: IssuerRepository) -> IssuerResponse:
    count = await repo.get_instrument_count(issuer.id)
    return IssuerResponse(
        id=str(issuer.id),
        full_name=issuer.full_name,
        short_name=issuer.short_name,
        ticker=issuer.ticker,
        isin=issuer.isin,
        sector_id=issuer.sector_id,
        sector_name=issuer.sector.name if issuer.sector else None,
        country=issuer.country,
        description=issuer.description,
        website=issuer.website,
        instrument_count=count,
        created_at=issuer.created_at,
        updated_at=issuer.updated_at,
    )


@router.get("/", response_model=PaginatedResponse[IssuerResponse])
async def list_issuers(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: str | None = None,
    sector_id: int | None = None,
    country: str | None = None,
    sort_by: str | None = None,
    sort_order: str = Query("asc", pattern="^(asc|desc)$"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = IssuerRepository(db)
    filters = {}
    if sector_id is not None:
        filters["sector_id"] = sector_id
    if country:
        filters["country"] = country

    issuers, total = await repo.get_all(
        page=page, per_page=per_page, search=search,
        sort_by=sort_by, sort_order=sort_order, filters=filters,
    )
    data = [await _map_issuer(i, repo) for i in issuers]
    return PaginatedResponse(
        data=data,
        meta=PaginationMeta(page=page, per_page=per_page, total=total),
    )


@router.post("/", response_model=SingleResponse[IssuerResponse], status_code=201)
async def create_issuer(
    data: IssuerCreate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    repo = IssuerRepository(db)
    issuer = await repo.create(**data.model_dump())
    return SingleResponse(data=await _map_issuer(issuer, repo))


@router.get("/{issuer_id}", response_model=SingleResponse[IssuerResponse])
async def get_issuer(
    issuer_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = IssuerRepository(db)
    issuer = await repo.get_by_id(issuer_id)
    if not issuer:
        raise NotFoundException("Issuer", issuer_id)
    return SingleResponse(data=await _map_issuer(issuer, repo))


@router.put("/{issuer_id}", response_model=SingleResponse[IssuerResponse])
async def update_issuer(
    issuer_id: UUID,
    data: IssuerUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    repo = IssuerRepository(db)
    issuer = await repo.get_by_id(issuer_id)
    if not issuer:
        raise NotFoundException("Issuer", issuer_id)
    issuer = await repo.update(issuer, **data.model_dump(exclude_unset=True))
    return SingleResponse(data=await _map_issuer(issuer, repo))


@router.delete("/{issuer_id}")
async def delete_issuer(
    issuer_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    repo = IssuerRepository(db)
    issuer = await repo.get_by_id(issuer_id)
    if not issuer:
        raise NotFoundException("Issuer", issuer_id)
    await repo.delete(issuer)
    return SingleResponse(data={"message": "Issuer deleted"})
