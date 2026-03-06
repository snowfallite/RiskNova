from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.dependencies.auth import get_current_user
from backend.app.core.exceptions import ForbiddenException, NotFoundException
from backend.app.db.models.user import User
from backend.app.db.repositories.ai_repo import AIChatRepository, AIMessageRepository
from backend.app.db.session import get_db
from backend.app.schemas.ai import ChatCreate, ChatResponse, ChatUpdate, MessageCreate, MessageResponse
from backend.app.schemas.common import SingleResponse

router = APIRouter()


def _map_chat(chat) -> ChatResponse:
    return ChatResponse(
        id=str(chat.id),
        user_id=str(chat.user_id),
        title=chat.title,
        created_at=chat.created_at,
        updated_at=chat.updated_at,
    )


def _map_message(msg) -> MessageResponse:
    return MessageResponse(
        id=str(msg.id),
        chat_id=str(msg.chat_id),
        role=msg.role,
        content=msg.content,
        model=msg.model,
        tokens_used=msg.tokens_used,
        created_at=msg.created_at,
    )


@router.get("/chats", response_model=SingleResponse[list[ChatResponse]])
async def list_chats(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = AIChatRepository(db)
    chats = await repo.get_by_user(user.id)
    return SingleResponse(data=[_map_chat(c) for c in chats])


@router.post("/chats", response_model=SingleResponse[ChatResponse], status_code=201)
async def create_chat(
    data: ChatCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = AIChatRepository(db)
    chat = await repo.create(user_id=user.id, title=data.title)
    return SingleResponse(data=_map_chat(chat))


@router.get("/chats/{chat_id}", response_model=SingleResponse[dict])
async def get_chat(
    chat_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    chat_repo = AIChatRepository(db)
    chat = await chat_repo.get_by_id(chat_id)
    if not chat:
        raise NotFoundException("Chat", chat_id)
    if chat.user_id != user.id:
        raise ForbiddenException()

    msg_repo = AIMessageRepository(db)
    messages = await msg_repo.get_by_chat(chat_id)

    return SingleResponse(data={
        "chat": _map_chat(chat).model_dump(),
        "messages": [_map_message(m).model_dump() for m in messages],
    })


@router.put("/chats/{chat_id}", response_model=SingleResponse[ChatResponse])
async def update_chat(
    chat_id: UUID,
    data: ChatUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = AIChatRepository(db)
    chat = await repo.get_by_id(chat_id)
    if not chat:
        raise NotFoundException("Chat", chat_id)
    if chat.user_id != user.id:
        raise ForbiddenException()
    chat = await repo.update(chat, title=data.title)
    return SingleResponse(data=_map_chat(chat))


@router.delete("/chats/{chat_id}")
async def delete_chat(
    chat_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = AIChatRepository(db)
    chat = await repo.get_by_id(chat_id)
    if not chat:
        raise NotFoundException("Chat", chat_id)
    if chat.user_id != user.id:
        raise ForbiddenException()
    await repo.delete(chat)
    return SingleResponse(data={"message": "Chat deleted"})


@router.post("/chats/{chat_id}/messages")
async def send_message(
    chat_id: UUID,
    data: MessageCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    chat_repo = AIChatRepository(db)
    chat = await chat_repo.get_by_id(chat_id)
    if not chat:
        raise NotFoundException("Chat", chat_id)
    if chat.user_id != user.id:
        raise ForbiddenException()

    msg_repo = AIMessageRepository(db)
    await msg_repo.create(chat_id=chat_id, role="user", content=data.content)
    await db.commit()

    async def stream_response():
        try:
            from backend.app.services.ai.agent import AIAgentService
            agent = AIAgentService(db)
            async for chunk in agent.stream_response(chat_id, data.content, data.page_context):
                yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: {{\"error\": \"{str(e)}\"}}\n\n"

    return StreamingResponse(
        stream_response(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
