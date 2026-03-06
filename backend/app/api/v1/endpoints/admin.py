from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.dependencies.auth import require_admin
from backend.app.core.exceptions import AppException
from backend.app.db.models.user import User
from backend.app.db.repositories.settings_repo import SettingsRepository
from backend.app.db.session import get_db
from backend.app.schemas.admin import (
    AISettingsResponse,
    AISettingsUpdate,
    AITestRequest,
    AITestResponse,
    PlatformSettingsResponse,
    PlatformSettingsUpdate,
    TInvestTestResponse,
)
from backend.app.schemas.common import SingleResponse

router = APIRouter()


@router.get("/settings", response_model=SingleResponse[PlatformSettingsResponse])
async def get_settings(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    repo = SettingsRepository(db)
    sandbox = await repo.get_bool("tinvest_use_sandbox", True)
    token = await repo.get("tinvest_token")
    return SingleResponse(
        data=PlatformSettingsResponse(
            tinvest_use_sandbox=sandbox,
            tinvest_token_set=bool(token),
        )
    )


@router.put("/settings", response_model=SingleResponse[PlatformSettingsResponse])
async def update_settings(
    data: PlatformSettingsUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    repo = SettingsRepository(db)

    if data.tinvest_use_sandbox is not None:
        await repo.set("tinvest_use_sandbox", str(data.tinvest_use_sandbox).lower(), admin.id)

    if data.tinvest_token is not None:
        await repo.set("tinvest_token", data.tinvest_token, admin.id, is_secret=True)

    await db.commit()

    sandbox = await repo.get_bool("tinvest_use_sandbox", True)
    token = await repo.get("tinvest_token")
    return SingleResponse(
        data=PlatformSettingsResponse(
            tinvest_use_sandbox=sandbox,
            tinvest_token_set=bool(token),
        )
    )


@router.post("/settings/test-tinvest", response_model=SingleResponse[TInvestTestResponse])
async def test_tinvest(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    repo = SettingsRepository(db)
    token = await repo.get("tinvest_token")
    if not token:
        return SingleResponse(
            data=TInvestTestResponse(success=False, message="T-Invest token not set")
        )

    try:
        from backend.app.integrations.tinvest.client_factory import TInvestClientFactory
        sandbox = await repo.get_bool("tinvest_use_sandbox", True)
        factory = TInvestClientFactory(token=token, use_sandbox=sandbox)
        async with factory.create_client() as client:
            response = await client.users.get_accounts()
            accounts = [{"id": a.id, "name": a.name, "type": str(a.type)} for a in response.accounts]
        return SingleResponse(
            data=TInvestTestResponse(success=True, message="Connection successful", accounts=accounts)
        )
    except Exception as e:
        return SingleResponse(
            data=TInvestTestResponse(success=False, message=str(e))
        )


@router.get("/settings/ai", response_model=SingleResponse[AISettingsResponse])
async def get_ai_settings(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    repo = SettingsRepository(db)
    return SingleResponse(
        data=AISettingsResponse(
            ai_provider=await repo.get("ai_provider") or "openai",
            ai_model=await repo.get("ai_model") or "gpt-4o",
            ai_api_key_set=bool(await repo.get("ai_api_key")),
            ai_base_url=await repo.get("ai_base_url") or "",
            ai_system_prompt=await repo.get("ai_system_prompt") or "",
            ai_temperature=await repo.get_float("ai_temperature", 0.7),
            ai_max_tokens=await repo.get_int("ai_max_tokens", 2048),
            ai_context_messages=await repo.get_int("ai_context_messages", 20),
            tavily_api_key_set=bool(await repo.get("tavily_api_key")),
            web_search_enabled=await repo.get_bool("web_search_enabled", True),
            web_search_max_results=await repo.get_int("web_search_max_results", 5),
        )
    )


@router.put("/settings/ai", response_model=SingleResponse[AISettingsResponse])
async def update_ai_settings(
    data: AISettingsUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    repo = SettingsRepository(db)
    update_map = data.model_dump(exclude_unset=True)

    secret_keys = {"ai_api_key", "tavily_api_key"}
    for key, value in update_map.items():
        is_secret = key in secret_keys
        await repo.set(key, str(value) if not isinstance(value, str) else value, admin.id, is_secret=is_secret)

    if data.ai_system_prompt is not None:
        from backend.app.db.models.ai import AIPromptHistory
        db.add(AIPromptHistory(prompt=data.ai_system_prompt, changed_by=admin.id))

    await db.commit()

    return SingleResponse(
        data=AISettingsResponse(
            ai_provider=await repo.get("ai_provider") or "openai",
            ai_model=await repo.get("ai_model") or "gpt-4o",
            ai_api_key_set=bool(await repo.get("ai_api_key")),
            ai_base_url=await repo.get("ai_base_url") or "",
            ai_system_prompt=await repo.get("ai_system_prompt") or "",
            ai_temperature=await repo.get_float("ai_temperature", 0.7),
            ai_max_tokens=await repo.get_int("ai_max_tokens", 2048),
            ai_context_messages=await repo.get_int("ai_context_messages", 20),
            tavily_api_key_set=bool(await repo.get("tavily_api_key")),
            web_search_enabled=await repo.get_bool("web_search_enabled", True),
            web_search_max_results=await repo.get_int("web_search_max_results", 5),
        )
    )


@router.post("/settings/ai/test", response_model=SingleResponse[AITestResponse])
async def test_ai(
    data: AITestRequest,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    try:
        from backend.app.services.ai.agent import AIAgentService
        agent = AIAgentService(db)
        response = await agent.test_connection(data.message)
        return SingleResponse(
            data=AITestResponse(success=True, message="AI agent responded", response=response)
        )
    except Exception as e:
        return SingleResponse(
            data=AITestResponse(success=False, message=str(e))
        )
