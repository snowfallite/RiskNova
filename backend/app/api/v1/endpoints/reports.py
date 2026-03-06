from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.dependencies.auth import get_current_user
from backend.app.core.exceptions import NotFoundException, ValidationException
from backend.app.db.models.user import User
from backend.app.db.repositories.report_repo import ReportRepository
from backend.app.db.session import get_db
from backend.app.schemas.common import PaginatedResponse, PaginationMeta, SingleResponse
from backend.app.schemas.report import ReportGenerate, ReportResponse

router = APIRouter()


def _map_report(r) -> ReportResponse:
    return ReportResponse(
        id=str(r.id),
        portfolio_id=str(r.portfolio_id),
        created_by=str(r.created_by) if r.created_by else None,
        title=r.title,
        report_type=r.report_type,
        period_from=r.period_from,
        period_to=r.period_to,
        format=r.format,
        status=r.status,
        error_message=r.error_message,
        file_path=r.file_path,
        total_value=r.total_value,
        total_income=r.total_income,
        income_percent=r.income_percent,
        created_at=r.created_at,
    )


async def _generate_report_task(report_id: UUID):
    from backend.app.services.report_generator import ReportGenerator
    from backend.app.db.session import async_session_factory

    async with async_session_factory() as session:
        repo = ReportRepository(session)
        report = await repo.get_by_id(report_id)
        if not report:
            return

        report.status = "processing"
        await session.commit()

        try:
            generator = ReportGenerator(session)
            await generator.generate(report)
            report.status = "done"
        except Exception as e:
            report.status = "error"
            report.error_message = str(e)

        await session.commit()


@router.get("/", response_model=PaginatedResponse[ReportResponse])
async def list_reports(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: str | None = None,
    sort_by: str | None = None,
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = ReportRepository(db)
    reports, total = await repo.get_all(
        page=page, per_page=per_page, search=search,
        sort_by=sort_by or "created_at", sort_order=sort_order,
    )
    return PaginatedResponse(
        data=[_map_report(r) for r in reports],
        meta=PaginationMeta(page=page, per_page=per_page, total=total),
    )


@router.post("/generate", response_model=SingleResponse[ReportResponse], status_code=201)
async def generate_report(
    data: ReportGenerate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = ReportRepository(db)
    report = await repo.create(
        portfolio_id=UUID(data.portfolio_id),
        created_by=user.id,
        title=data.title,
        report_type=data.report_type,
        period_from=data.period_from,
        period_to=data.period_to,
        format=data.format,
        status="pending",
    )
    await db.commit()

    background_tasks.add_task(_generate_report_task, report.id)

    return SingleResponse(data=_map_report(report))


@router.get("/{report_id}", response_model=SingleResponse[ReportResponse])
async def get_report(
    report_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = ReportRepository(db)
    report = await repo.get_by_id(report_id)
    if not report:
        raise NotFoundException("Report", report_id)
    return SingleResponse(data=_map_report(report))


@router.get("/{report_id}/download")
async def download_report(
    report_id: UUID,
    format: str = Query("pdf", pattern="^(pdf|xlsx)$"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = ReportRepository(db)
    report = await repo.get_by_id(report_id)
    if not report:
        raise NotFoundException("Report", report_id)
    if report.status != "done" or not report.file_path:
        raise ValidationException("Report is not ready for download")

    media_type = "application/pdf" if format == "pdf" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return FileResponse(
        path=report.file_path,
        media_type=media_type,
        filename=f"{report.title}.{format}",
    )


@router.delete("/{report_id}")
async def delete_report(
    report_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = ReportRepository(db)
    report = await repo.get_by_id(report_id)
    if not report:
        raise NotFoundException("Report", report_id)
    await repo.delete(report)
    return SingleResponse(data={"message": "Report deleted"})
