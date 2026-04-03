from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from src.core.database import get_db
from src.core.exceptions import NotFoundException
from src.models.user import Employee
from src.models.instrument import Issuer, FinancialInstrument
from src.schemas.issuer import IssuerCreate, IssuerUpdate, IssuerResponse, IssuerDetailResponse
from src.schemas.instrument import InstrumentResponse
from src.repositories.instrument import IssuerRepository
from src.api.deps import get_current_user, require_admin

router = APIRouter(prefix="/issuers", tags=["Issuers"])


async def _instrument_count(db: AsyncSession, issuer_id: int) -> int:
    result = await db.execute(
        select(func.count()).select_from(FinancialInstrument)
        .where(FinancialInstrument.issuer_id == issuer_id)
    )
    return result.scalar_one()


@router.get("", response_model=list[IssuerResponse])
async def list_issuers(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, le=500),
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    repo = IssuerRepository(db)
    issuers = await repo.get_all(skip=skip, limit=limit)
    result = []
    for iss in issuers:
        count = await _instrument_count(db, iss.id)
        result.append(IssuerResponse(
            id=iss.id, name=iss.name, sector=iss.sector,
            country=iss.country, description=iss.description,
            instrument_count=count,
        ))
    return result


@router.post("", response_model=IssuerResponse, status_code=201)
async def create_issuer(
    data: IssuerCreate,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    repo = IssuerRepository(db)
    issuer = Issuer(**data.model_dump())
    created = await repo.create(issuer)
    return IssuerResponse(
        id=created.id, name=created.name, sector=created.sector,
        country=created.country, description=created.description,
        instrument_count=0,
    )


@router.get("/{issuer_id}", response_model=IssuerDetailResponse)
async def get_issuer(
    issuer_id: int,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    repo = IssuerRepository(db)
    issuer = await repo.get_by_id(issuer_id)
    if not issuer:
        raise NotFoundException(detail=f"Issuer {issuer_id} not found")

    instr_result = await db.execute(
        select(FinancialInstrument)
        .where(FinancialInstrument.issuer_id == issuer_id)
        .order_by(FinancialInstrument.instrument_type, FinancialInstrument.ticker)
        .limit(5)
    )
    instruments = instr_result.scalars().all()
    count = await _instrument_count(db, issuer_id)

    return IssuerDetailResponse(
        id=issuer.id, name=issuer.name, sector=issuer.sector,
        country=issuer.country, description=issuer.description,
        instrument_count=count,
        instruments=[InstrumentResponse.model_validate(i) for i in instruments],
    )


@router.put("/{issuer_id}", response_model=IssuerResponse)
async def update_issuer(
    issuer_id: int,
    data: IssuerUpdate,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    repo = IssuerRepository(db)
    issuer = await repo.get_by_id(issuer_id)
    if not issuer:
        raise NotFoundException(detail=f"Issuer {issuer_id} not found")
    updated = await repo.update(issuer, data.model_dump(exclude_none=True))
    count = await _instrument_count(db, issuer_id)
    return IssuerResponse(
        id=updated.id, name=updated.name, sector=updated.sector,
        country=updated.country, description=updated.description,
        instrument_count=count,
    )


@router.delete("/{issuer_id}", status_code=204)
async def delete_issuer(
    issuer_id: int,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    repo = IssuerRepository(db)
    issuer = await repo.get_by_id(issuer_id)
    if not issuer:
        raise NotFoundException(detail=f"Issuer {issuer_id} not found")
    await repo.delete(issuer)
