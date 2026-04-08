from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.exceptions import NotFoundException, ForbiddenException
from src.models.user import Employee
from src.repositories.ai_chat import AiSessionRepository, AiMessageRepository
from src.schemas.ai import (
    AiSessionCreate, AiSessionUpdate, AiSessionResponse,
    AiMessageCreate, AiMessageResponse,
    QuickAnalyzeRequest, QuickAnalyzeResponse,
)
from src.api.deps import get_current_user, get_ai_service
from src.services.ai_service import AiService

router = APIRouter(prefix="/ai", tags=["AI Assistant"])


@router.get("/sessions", response_model=list[AiSessionResponse])
async def list_sessions(
    db: AsyncSession = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
):
    repo = AiSessionRepository(db)
    sessions = await repo.get_by_employee(current_user.id)
    return [AiSessionResponse.model_validate(s) for s in sessions]


@router.post("/sessions", response_model=AiSessionResponse, status_code=201)
async def create_session(
    data: AiSessionCreate,
    ai_service: AiService = Depends(get_ai_service),
    current_user: Employee = Depends(get_current_user),
):
    session = await ai_service.create_session(
        employee_id=current_user.id,
        context_type=data.context_type or "general",
        context_id=data.context_id,
        title=data.title,
    )
    return AiSessionResponse.model_validate(session)


@router.get("/sessions/{session_id}", response_model=AiSessionResponse)
async def get_session(
    session_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
):
    repo = AiSessionRepository(db)
    session = await repo.get_by_id(session_id)
    if not session:
        raise NotFoundException(detail=f"Session {session_id} not found")
    if session.employee_id != current_user.id:
        raise ForbiddenException()
    return AiSessionResponse.model_validate(session)


@router.patch("/sessions/{session_id}", response_model=AiSessionResponse)
async def update_session(
    session_id: int,
    data: AiSessionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
):
    repo = AiSessionRepository(db)
    session = await repo.get_by_id(session_id)
    if not session:
        raise NotFoundException(detail=f"Session {session_id} not found")
    if session.employee_id != current_user.id:
        raise ForbiddenException()
    updated = await repo.update(session, {"title": data.title.strip()})
    return AiSessionResponse.model_validate(updated)


@router.delete("/sessions/{session_id}", status_code=204)
async def delete_session(
    session_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
):
    repo = AiSessionRepository(db)
    session = await repo.get_by_id(session_id)
    if not session:
        raise NotFoundException(detail=f"Session {session_id} not found")
    if session.employee_id != current_user.id:
        raise ForbiddenException()
    # MSSQL: explicitly delete child messages first (lazy="noload" prevents cascade)
    msg_repo = AiMessageRepository(db)
    messages = await msg_repo.get_by_session(session_id)
    for msg in messages:
        await db.delete(msg)
    await db.flush()
    await repo.delete(session)


@router.get("/sessions/{session_id}/messages", response_model=list[AiMessageResponse])
async def get_messages(
    session_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
):
    session_repo = AiSessionRepository(db)
    session = await session_repo.get_by_id(session_id)
    if not session or session.employee_id != current_user.id:
        raise NotFoundException(detail=f"Session {session_id} not found")

    msg_repo = AiMessageRepository(db)
    messages = await msg_repo.get_by_session(session_id)
    return [AiMessageResponse.model_validate(m) for m in messages]


@router.post("/sessions/{session_id}/stream")
async def stream_message(
    session_id: int,
    data: AiMessageCreate,
    ai_service: AiService = Depends(get_ai_service),
    current_user: Employee = Depends(get_current_user),
):
    """SSE endpoint — streams tool status events then the final assistant message."""
    async def generate():
        async for chunk in ai_service.stream_message(
            session_id=session_id,
            user_message=data.content,
            employee_id=current_user.id,
        ):
            yield chunk

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # disable nginx response buffering
        },
    )


@router.post("/sessions/{session_id}/messages", response_model=AiMessageResponse)
async def send_message(
    session_id: int,
    data: AiMessageCreate,
    ai_service: AiService = Depends(get_ai_service),
    current_user: Employee = Depends(get_current_user),
):
    return await ai_service.send_message(
        session_id=session_id,
        user_message=data.content,
        employee_id=current_user.id,
    )


@router.post("/quick/analyze-instrument", response_model=QuickAnalyzeResponse)
async def quick_analyze_instrument(
    data: QuickAnalyzeRequest,
    ai_service: AiService = Depends(get_ai_service),
    _: Employee = Depends(get_current_user),
):
    if not data.uid:
        from src.core.exceptions import ValidationException
        raise ValidationException(detail="uid is required for instrument analysis")
    prompt = f"Проведи детальный анализ финансового инструмента с UID: {data.uid}. Включи текущую цену, фундаментальные показатели и рекомендацию."
    if data.include_web_search:
        prompt += " Также поищи последние новости об этом инструменте."
    content, tokens = await ai_service.quick_analyze(
        prompt=prompt, context_type="instrument"
    )
    return QuickAnalyzeResponse(content=content, tokens_used=tokens)


@router.post("/quick/analyze-portfolio", response_model=QuickAnalyzeResponse)
async def quick_analyze_portfolio(
    data: QuickAnalyzeRequest,
    ai_service: AiService = Depends(get_ai_service),
    _: Employee = Depends(get_current_user),
):
    if not data.portfolio_id:
        from src.core.exceptions import ValidationException
        raise ValidationException(detail="portfolio_id is required for portfolio analysis")
    prompt = f"Проведи комплексный анализ портфеля #{data.portfolio_id}. Оцени диверсификацию, риски и дай конкретные рекомендации по ребалансировке."
    content, tokens = await ai_service.quick_analyze(
        prompt=prompt, context_type="portfolio", context_id=data.portfolio_id
    )
    return QuickAnalyzeResponse(content=content, tokens_used=tokens)
