import json
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.exceptions import NotFoundException
from src.api.deps import get_current_user, require_admin
from src.models.user import Employee
from src.schemas.disclosure import (
    DisclosureCompanyResponse,
    DisclosureDocumentResponse,
    DisclosureFinancialResponse,
    CrawlRequest,
    CrawlResult,
    SearchCandidate,
)
from src.services.disclosure_crawler_service import DisclosureCrawlerService

router = APIRouter(prefix="/disclosure", tags=["Disclosure"])


@router.get("/companies", response_model=list[DisclosureCompanyResponse])
async def list_companies(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, le=500),
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    svc = DisclosureCrawlerService(db)
    return await svc.get_companies(skip=skip, limit=limit)


@router.get("/companies/{inn}", response_model=DisclosureCompanyResponse)
async def get_company(
    inn: str,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    svc = DisclosureCrawlerService(db)
    company = await svc.get_company_by_inn(inn)
    if not company:
        raise NotFoundException(detail=f"Company INN={inn} not found in DB")
    return company


@router.get("/companies/{inn}/documents", response_model=list[DisclosureDocumentResponse])
async def get_documents(
    inn: str,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    svc = DisclosureCrawlerService(db)
    return await svc.get_documents(inn)


@router.get("/companies/{inn}/financials", response_model=list[DisclosureFinancialResponse])
async def get_financials(
    inn: str,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    svc = DisclosureCrawlerService(db)
    return await svc.get_financials(inn)


@router.get("/search", response_model=list[SearchCandidate])
async def search_on_edisclosure(
    q: str = Query(..., min_length=1),
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    svc = DisclosureCrawlerService(db)
    results = await svc.search_edisclosure(q)
    return [SearchCandidate(**r) for r in results]


@router.post("/crawl", response_model=CrawlResult)
async def crawl_company(
    body: CrawlRequest,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    svc = DisclosureCrawlerService(db)
    result = await svc.crawl_company(
        query=body.query,
        doc_types=body.doc_types,
        years=body.years,
        annual_only=body.annual_only,
        max_docs_per_type=body.max_docs_per_type,
    )
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return CrawlResult(**result)


@router.post("/crawl/stream")
async def crawl_company_stream(
    body: CrawlRequest,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    """SSE stream: yields JSON events with crawl progress."""
    svc = DisclosureCrawlerService(db)

    async def generate():
        try:
            async for event in svc.crawl_company_stream(
                query=body.query,
                doc_types=body.doc_types,
                years=body.years,
                annual_only=body.annual_only,
                max_docs_per_type=body.max_docs_per_type,
            ):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as exc:
            err = {"type": "error", "step": "unknown", "message": str(exc)}
            yield f"data: {json.dumps(err, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/documents/{doc_id}/reformat")
async def reformat_document(
    doc_id: int,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_user),
):
    """SSE stream: uses AI to reformat document text and saves it back."""
    svc = DisclosureCrawlerService(db)

    async def generate():
        try:
            async for event in svc.reformat_document_stream(doc_id):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as exc:
            err = {"type": "error", "message": str(exc)}
            yield f"data: {json.dumps(err, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.delete("/all")
async def clear_all(
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    """Delete all crawled disclosure data."""
    svc = DisclosureCrawlerService(db)
    count = await svc.clear_all()
    return {"deleted_companies": count}
