from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.exceptions import NotFoundException
from src.models.user import Employee
from src.models.ai_chat import AiConfiguration
from src.repositories.ai_chat import AiConfigRepository
from src.schemas.ai import AiConfigUpdate, AiConfigResponse, QuickAnalyzeRequest, QuickAnalyzeResponse
from src.api.deps import require_admin, get_ai_service
from src.services.ai_service import AiService
from src.utils.encryption import encrypt

router = APIRouter(prefix="/admin/ai", tags=["Admin - AI Config"])


@router.get("/config", response_model=AiConfigResponse)
async def get_ai_config(
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    repo = AiConfigRepository(db)
    config = await repo.get_active()
    if not config:
        raise NotFoundException(detail="No active AI configuration found")
    # Mask API key
    resp = AiConfigResponse.model_validate(config)
    resp.api_key = "***" if config.api_key_encrypted else None
    return resp


@router.put("/config", response_model=AiConfigResponse)
async def update_ai_config(
    data: AiConfigUpdate,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    repo = AiConfigRepository(db)
    config = await repo.get_active()

    update_dict = data.model_dump(exclude_none=True)

    # Encrypt API key if provided
    if "api_key" in update_dict:
        raw_key = update_dict.pop("api_key")
        update_dict["api_key_encrypted"] = encrypt(raw_key) if raw_key else None

    if config:
        await repo.update(config, update_dict)
    else:
        # Create new config
        config = AiConfiguration(**update_dict)
        config = await repo.create(config)

    resp = AiConfigResponse.model_validate(config)
    resp.api_key = None
    return resp


@router.post("/test", response_model=QuickAnalyzeResponse)
async def test_ai(
    ai_service: AiService = Depends(get_ai_service),
    _: Employee = Depends(require_admin),
):
    content, tokens = await ai_service.quick_analyze(
        "Привет! Кратко представься и скажи что умеешь.", context_type="general"
    )
    return QuickAnalyzeResponse(content=content, tokens_used=tokens)
