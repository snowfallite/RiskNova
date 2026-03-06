from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.security import fernet
from backend.app.db.models.settings import PlatformSetting


class SettingsRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def get(self, key: str) -> str | None:
        setting = await self._session.get(PlatformSetting, key)
        if not setting or setting.value is None:
            return None
        if setting.is_secret and setting.value:
            return fernet.decrypt(setting.value)
        return setting.value

    async def get_raw(self, key: str) -> PlatformSetting | None:
        return await self._session.get(PlatformSetting, key)

    async def set(self, key: str, value: str, user_id=None, is_secret: bool = False) -> None:
        setting = await self._session.get(PlatformSetting, key)
        stored_value = fernet.encrypt(value) if is_secret and value else value
        if setting:
            setting.value = stored_value
            setting.updated_by = user_id
        else:
            self._session.add(
                PlatformSetting(
                    key=key,
                    value=stored_value,
                    is_secret=is_secret,
                    updated_by=user_id,
                )
            )
        await self._session.flush()

    async def get_all(self) -> dict[str, str]:
        result = await self._session.execute(select(PlatformSetting))
        settings = {}
        for s in result.scalars().all():
            if s.is_secret:
                settings[s.key] = fernet.decrypt(s.value) if s.value else ""
            else:
                settings[s.key] = s.value or ""
        return settings

    async def get_bool(self, key: str, default: bool = False) -> bool:
        val = await self.get(key)
        if val is None:
            return default
        return val.lower() in ("true", "1", "yes")

    async def get_int(self, key: str, default: int = 0) -> int:
        val = await self.get(key)
        if val is None:
            return default
        try:
            return int(val)
        except ValueError:
            return default

    async def get_float(self, key: str, default: float = 0.0) -> float:
        val = await self.get(key)
        if val is None:
            return default
        try:
            return float(val)
        except ValueError:
            return default
