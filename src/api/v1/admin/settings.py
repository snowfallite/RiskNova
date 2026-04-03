from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.core.database import get_db
from src.core.exceptions import NotFoundException
from src.models.user import Employee
from src.models.settings import SystemSettings
from src.schemas.settings import SettingUpdate, SettingResponse
from src.api.deps import require_admin

router = APIRouter(prefix="/admin/settings", tags=["Admin - Settings"])


@router.get("", response_model=list[SettingResponse])
async def list_settings(
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_admin),
):
    result = await db.execute(select(SystemSettings))
    settings_list = result.scalars().all()
    return [SettingResponse.model_validate(s) for s in settings_list]


@router.put("/{key}", response_model=SettingResponse)
async def update_setting(
    key: str,
    data: SettingUpdate,
    db: AsyncSession = Depends(get_db),
    current: Employee = Depends(require_admin),
):
    result = await db.execute(
        select(SystemSettings).where(SystemSettings.setting_key == key)
    )
    setting = result.scalar_one_or_none()
    if not setting:
        raise NotFoundException(detail=f"Setting '{key}' not found")

    setting.setting_value = data.value
    if data.description:
        setting.description = data.description
    setting.updated_by_employee_id = current.id
    await db.flush()
    return SettingResponse.model_validate(setting)
