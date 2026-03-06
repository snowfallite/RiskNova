from typing import Any, Generic, Type, TypeVar
from uuid import UUID

from sqlalchemy import Select, func, select, or_, String, cast
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    def __init__(self, model: Type[ModelType], session: AsyncSession):
        self._model = model
        self._session = session

    async def get_by_id(self, id: UUID) -> ModelType | None:
        return await self._session.get(self._model, id)

    async def get_all(
        self,
        page: int = 1,
        per_page: int = 20,
        sort_by: str | None = None,
        sort_order: str = "asc",
        search: str | None = None,
        search_fields: list[str] | None = None,
        filters: dict[str, Any] | None = None,
    ) -> tuple[list[ModelType], int]:
        query = select(self._model)
        count_query = select(func.count()).select_from(self._model)

        if filters:
            for field, value in filters.items():
                if hasattr(self._model, field) and value is not None:
                    query = query.where(getattr(self._model, field) == value)
                    count_query = count_query.where(getattr(self._model, field) == value)

        if search and search_fields:
            conditions = []
            for field_name in search_fields:
                if hasattr(self._model, field_name):
                    col = getattr(self._model, field_name)
                    conditions.append(cast(col, String).ilike(f"%{search}%"))
            if conditions:
                query = query.where(or_(*conditions))
                count_query = count_query.where(or_(*conditions))

        total = (await self._session.execute(count_query)).scalar() or 0

        if sort_by and hasattr(self._model, sort_by):
            col = getattr(self._model, sort_by)
            query = query.order_by(col.desc() if sort_order == "desc" else col.asc())

        offset = (page - 1) * per_page
        query = query.offset(offset).limit(per_page)

        result = await self._session.execute(query)
        return list(result.scalars().all()), total

    async def create(self, **kwargs) -> ModelType:
        instance = self._model(**kwargs)
        self._session.add(instance)
        await self._session.flush()
        await self._session.refresh(instance)
        return instance

    async def update(self, instance: ModelType, **kwargs) -> ModelType:
        for key, value in kwargs.items():
            if value is not None and hasattr(instance, key):
                setattr(instance, key, value)
        await self._session.flush()
        await self._session.refresh(instance)
        return instance

    async def delete(self, instance: ModelType) -> None:
        await self._session.delete(instance)
        await self._session.flush()
