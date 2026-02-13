from typing import Generic, TypeVar, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeMeta

from db.repositories.base_repository import BaseRepository

ModelType = TypeVar("ModelType", bound=DeclarativeMeta)
TRepo = TypeVar("TRepo", bound=BaseRepository)


class BaseService(Generic[TRepo, ModelType]):
    repo_cls: type[TRepo]

    def __init__(self, session: AsyncSession):
        self.repo = self.repo_cls(session)

    async def get(self, id: int, lazy_attributes: List[str] | None = None) -> ModelType:
        obj = await self.repo.get(id)
        if not obj:
            raise ValueError
        if obj and lazy_attributes:
            await self.repo.lazy_load(obj, lazy_attributes)
        return obj

    async def update(self, id: int, obj_data) -> Optional[ModelType]:
        return await self.repo.update(id, obj_data)

    async def create(self, obj_data: dict) -> ModelType:
        return await self.repo.create(obj_data)

    async def delete(self, id: int):
        return await self.repo.delete(id)
