"""
Client report endpoints:
- POST   /clients/{client_id}/reports            — generate PDF or Excel
- GET    /clients/{client_id}/reports            — list reports for client
- GET    /reports/{report_id}/download           — download/view file
- DELETE /reports/{report_id}                    — delete report
"""
import os
import math
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.models.user import Employee
from src.models.report import ClientReport
from src.repositories.client import ClientRepository
from src.api.deps import get_current_user, require_admin
from src.services.report_service import generate_report

router = APIRouter(tags=["Reports"])

MIME = {
    "pdf": "application/pdf",
    "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


class GenerateReportRequest(BaseModel):
    format: str = "pdf"          # "pdf" | "excel"
    date_from: str | None = None  # YYYY-MM-DD
    date_to: str | None = None    # YYYY-MM-DD


class ReportResponse(BaseModel):
    id: int
    client_id: int
    generated_by: int | None
    format: str
    title: str
    filename: str
    created_date: str

    @classmethod
    def from_orm(cls, r: ClientReport) -> "ReportResponse":
        return cls(
            id=r.id,
            client_id=r.client_id,
            generated_by=r.generated_by,
            format=r.format,
            title=r.title,
            filename=r.filename,
            created_date=r.created_date.isoformat() if r.created_date else "",
        )


@router.post("/clients/{client_id}/reports", response_model=ReportResponse, status_code=201)
async def create_report(
    client_id: int,
    body: GenerateReportRequest,
    db: AsyncSession = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
):
    """Generate a PDF or Excel report for the given client."""
    if body.format not in ("pdf", "excel"):
        raise HTTPException(status_code=400, detail="format must be 'pdf' or 'excel'")

    # Check client exists
    client_repo = ClientRepository(db)
    client = await client_repo.get_by_id(client_id)
    if not client:
        raise HTTPException(status_code=404, detail=f"Client {client_id} not found")

    try:
        filename, title, file_path = await generate_report(
            client_id=client_id,
            fmt=body.format,
            db=db,
            generated_by=current_user.id,
            date_from=body.date_from,
            date_to=body.date_to,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Report generation failed: {e}")

    report = ClientReport(
        client_id=client_id,
        generated_by=current_user.id,
        format=body.format,
        title=title,
        filename=filename,
        file_path=file_path,
        created_date=datetime.now(timezone.utc),
    )
    db.add(report)
    await db.flush()
    await db.refresh(report)
    return ReportResponse.from_orm(report)


@router.get("/clients/{client_id}/reports", response_model=list[ReportResponse])
async def list_reports(
    client_id: int,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    """List all reports generated for a client, newest first."""
    res = await db.execute(
        select(ClientReport)
        .where(ClientReport.client_id == client_id)
        .order_by(ClientReport.created_date.desc())
    )
    reports = res.scalars().all()
    return [ReportResponse.from_orm(r) for r in reports]


@router.get("/reports/{report_id}/download")
async def download_report(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    """Download or inline-view a report file."""
    res = await db.execute(
        select(ClientReport).where(ClientReport.id == report_id)
    )
    report = res.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    file_path = _resolve_file_path(report)
    if not file_path:
        raise HTTPException(status_code=404, detail="Report file not found on disk")

    mime = MIME.get(report.format, "application/octet-stream")
    # For PDF: inline (browser renders it); for Excel: attachment (download)
    disposition = "inline" if report.format == "pdf" else "attachment"

    return FileResponse(
        path=file_path,
        media_type=mime,
        filename=report.filename,
        headers={
            "Content-Disposition": f'{disposition}; filename="{report.filename}"',
        },
    )


def _resolve_file_path(report: ClientReport) -> str | None:
    """
    Return a usable file path for the report.
    If the stored path is broken (VARCHAR corruption → '???'), fall back to
    scanning the client's report directory for a matching filename pattern.
    """
    if os.path.exists(report.file_path):
        return report.file_path

    # Fallback: scan directory for a file whose name matches the timestamp pattern
    ext = ".pdf" if report.format == "pdf" else ".xlsx"
    client_dir = os.path.join(os.environ.get("REPORTS_DIR", "/app/reports"), str(report.client_id))
    if not os.path.isdir(client_dir):
        return None

    # created_date encoded in filename as YYYYMMDD_HHMMSS
    date_str = report.created_date.strftime("%Y%m%d_%H%M%S") if report.created_date else ""
    for fname in os.listdir(client_dir):
        if fname.endswith(ext) and (not date_str or date_str in fname):
            return os.path.join(client_dir, fname)

    return None


@router.get("/reports/{report_id}/preview")
async def preview_report(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    """
    For PDF  → FileResponse (inline, browser renders).
    For Excel → JSON with sheets data for in-app rendering.
    """
    res = await db.execute(select(ClientReport).where(ClientReport.id == report_id))
    report = res.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    file_path = _resolve_file_path(report)
    if not file_path:
        raise HTTPException(status_code=404, detail="Report file not found on disk")

    if report.format == "pdf":
        return FileResponse(
            path=file_path,
            media_type="application/pdf",
            filename=report.filename,
            headers={"Content-Disposition": f'inline; filename="{report.filename}"'},
        )

    # Excel → parse with openpyxl and return structured JSON
    import openpyxl
    from fastapi.responses import JSONResponse

    wb = openpyxl.load_workbook(file_path, data_only=True)
    sheets = []
    for ws in wb.worksheets:
        rows = []
        for row in ws.iter_rows():
            cells = []
            for cell in row:
                val = cell.value
                is_bold = bool(cell.font and cell.font.bold)
                bg = None
                if cell.fill and cell.fill.fgColor:
                    color = cell.fill.fgColor.rgb if cell.fill.fgColor.type == "rgb" else None
                    if color and color not in ("00000000", "FFFFFFFF", "FF000000"):
                        bg = f"#{color[2:]}"  # strip alpha
                cells.append({"v": str(val) if val is not None else "", "bold": is_bold, "bg": bg})
            # Skip fully empty rows
            if any(c["v"] for c in cells):
                rows.append(cells)
        sheets.append({"name": ws.title, "rows": rows})

    return JSONResponse({"sheets": sheets, "title": report.title})


@router.delete("/reports/{report_id}", status_code=204)
async def delete_report(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    """Delete a report record and its file from disk."""
    res = await db.execute(
        select(ClientReport).where(ClientReport.id == report_id)
    )
    report = res.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    # Remove file
    try:
        if os.path.exists(report.file_path):
            os.remove(report.file_path)
    except OSError:
        pass

    await db.delete(report)
