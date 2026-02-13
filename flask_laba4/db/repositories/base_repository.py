from __future__ import annotations

from typing import Any, Optional, Sequence, Iterable, Mapping, Generic, TypeVar, List

from sqlalchemy import select, update, delete, func, asc, desc
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, DeclarativeMeta, selectinload
from sqlalchemy.sql import Select

ModelType = TypeVar("ModelType", bound=DeclarativeMeta)


class Page(Generic[ModelType]):
    def __init__(self, items: Sequence[ModelType], total: int, page: int, limit: int):
        self.items = items
        self.total = total
        self.page = page
        self.limit = limit

    @property
    def pages(self) -> int:
        return (self.total + self.limit - 1) // self.limit

    @property
    def has_next(self) -> bool:
        return self.page < self.pages

    @property
    def has_prev(self) -> bool:
        return self.page > 1


class BaseRepository(Generic[ModelType]):
    model: type[ModelType]

    def __init__(self, session: AsyncSession):
        self.session = session

    def _col(self, name: str) -> InstrumentedAttribute:
        col = getattr(self.model, name, None)
        if col is None:
            raise AttributeError(f"{self.model.__name__} has no column '{name}'")
        return col

    def _apply_filters(self, stmt: Select, filters: Mapping[str, Any] | None) -> Select:
        if not filters:
            return stmt
        for k, v in filters.items():
            col = self._col(k)
            if isinstance(v, tuple) and len(v) == 2 and v[0] in {"lt", "le", "gt", "ge", "ne", "in", "notin", "like",
                                                                 "ilike", "is", "isnot"}:
                op, val = v
                match op:
                    case "lt":
                        stmt = stmt.where(col < val)
                    case "le":
                        stmt = stmt.where(col <= val)
                    case "gt":
                        stmt = stmt.where(col > val)
                    case "ge":
                        stmt = stmt.where(col >= val)
                    case "ne":
                        stmt = stmt.where(col != val)
                    case "in":
                        stmt = stmt.where(col.in_(val))
                    case "notin":
                        stmt = stmt.where(~col.in_(val))
                    case "like":
                        stmt = stmt.where(col.like(val))
                    case "ilike":
                        stmt = stmt.where(col.ilike(val))
                    case "is":
                        stmt = stmt.where(col.is_(val))
                    case "isnot":
                        stmt = stmt.where(col.is_not(val))
            else:
                stmt = stmt.where(col == v)
        return stmt

    def _apply_ordering(self, stmt: Select, order_by: Iterable[str] | None) -> Select:
        if not order_by:
            return stmt
        clauses = []
        for item in order_by:
            direction = asc
            name = item
            if item.startswith("-"):
                direction = desc
                name = item[1:]
            clauses.append(direction(self._col(name)))
        return stmt.order_by(*clauses)

    async def get(self, id: Any) -> Optional[ModelType]:
        stmt = select(self.model).where(self.model.id == id)
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def get_many(self, ids: Iterable[Any]) -> Sequence[ModelType]:
        if not ids:
            return []
        stmt = select(self.model).where(self.model.id.in_(list(ids)))
        res = await self.session.execute(stmt)
        return res.scalars().all()

    async def get_one_by(self, **filters) -> Optional[ModelType]:
        stmt = select(self.model)
        stmt = self._apply_filters(stmt, filters)
        res = await self.session.execute(stmt.limit(1))
        return res.scalars().first()

    async def list(
            self,
            filters: Mapping[str, Any] | None = None,
            order_by: Iterable[str] | None = None,
            limit: int | None = 100,
            offset: int = 0,
            lazy_attributes: List[str] = None
    ) -> Sequence[ModelType]:
        if lazy_attributes is None:
            lazy_attributes = []
        options = [selectinload(getattr(self.model, field)) for field in lazy_attributes]
        stmt = select(self.model).options(*options)
        stmt = self._apply_filters(stmt, filters)
        stmt = self._apply_ordering(stmt, order_by)
        if limit is not None:
            stmt = stmt.limit(limit).offset(offset)
        res = await self.session.execute(stmt)
        return res.scalars().all()

    async def count(self, filters: Mapping[str, Any] | None = None) -> int:
        stmt = select(func.count()).select_from(self.model)
        stmt = self._apply_filters(stmt, filters)
        res = await self.session.execute(stmt)
        return int(res.scalar_one())

    async def exists(self, **filters) -> bool:
        stmt = select(func.exists(select(self.model).where(True))).where(True)
        inner = select(self.model)
        inner = self._apply_filters(inner, filters)
        stmt = select(func.exists(inner))
        res = await self.session.execute(stmt)
        return bool(res.scalar_one())

    async def create(self, obj_in: dict) -> ModelType:
        obj = self.model(**obj_in)
        self.session.add(obj)
        await self.session.commit()
        await self.session.refresh(obj)
        return obj

    async def bulk_create(self, objs: Iterable[dict]) -> Sequence[ModelType]:
        items = [self.model(**o) for o in objs]
        self.session.add_all(items)
        await self.session.commit()
        for it in items:
            await self.session.refresh(it)
        return items

    async def update(self, id: Any, obj_in: dict) -> Optional[ModelType]:
        if not obj_in:
            return await self.get(id)
        stmt = (
            update(self.model)
            .where(self.model.id == id)
            .values(**obj_in)
            .returning(self.model)
        )
        res = await self.session.execute(stmt)
        await self.session.commit()
        return res.scalar_one_or_none()

    async def update_fields(self, id: Any, **fields) -> Optional[ModelType]:
        obj = await self.get(id)
        if not obj:
            return None
        for k, v in fields.items():
            setattr(obj, k, v)
        await self.session.commit()
        await self.session.refresh(obj)
        return obj

    async def upsert(
            self,
            match_by: Mapping[str, Any],
            values: Mapping[str, Any],
    ) -> ModelType:
        stmt = select(self.model)
        stmt = self._apply_filters(stmt, match_by)
        res = await self.session.execute(stmt.limit(1))
        obj = res.scalars().first()
        if obj:
            for k, v in values.items():
                setattr(obj, k, v)
        else:
            data = {**match_by, **values}
            obj = self.model(**data)
            self.session.add(obj)
        await self.session.commit()
        await self.session.refresh(obj)
        return obj

    async def delete(self, id: Any) -> Optional[ModelType]:
        stmt = delete(self.model).where(self.model.id == id).returning(self.model)
        res = await self.session.execute(stmt)
        await self.session.commit()
        return res.scalar_one_or_none()

    async def delete_where(self, **filters) -> int:
        stmt = delete(self.model)
        stmt = self._apply_filters(stmt, filters)
        res = await self.session.execute(stmt)
        await self.session.commit()
        return res.rowcount or 0

    async def paginate(
            self,
            page: int = 1,
            limit: int = 20,
            filters: Mapping[str, Any] | None = None,
            order_by: Iterable[str] | None = None,
            lazy_attributes: List[str] = None
    ):
        if lazy_attributes is None:
            lazy_attributes = []

        offset = (page - 1) * limit
        total = await self.count(filters)

        options = [selectinload(getattr(self.model, field)) for field in lazy_attributes]
        stmt = select(self.model).options(*options)
        stmt = self._apply_filters(stmt, filters)
        stmt = self._apply_ordering(stmt, order_by)
        stmt = stmt.limit(limit).offset(offset)
        res = await self.session.execute(stmt)
        items = res.scalars().all()

        return Page(items, total, page, limit)

    async def search_ilike(
            self,
            field: str,
            query: str,
            extra_filters: Mapping[str, Any] | None = None,
            limit: int = 50,
            offset: int = 0,
    ) -> Sequence[ModelType]:
        stmt = select(self.model).where(self._col(field).ilike(f"%{query}%"))
        stmt = self._apply_filters(stmt, extra_filters)
        stmt = stmt.limit(limit).offset(offset)
        res = await self.session.execute(stmt)
        return res.scalars().all()

    async def lock_for_update(self, id: Any) -> Optional[ModelType]:
        stmt = select(self.model).where(self.model.id == id).with_for_update()
        res = await self.session.execute(stmt)
        return res.scalars().first()

    async def lock_first(
            self,
            filters: Mapping[str, Any] | None = None,
            skip_locked: bool = False,
            nowait: bool = False,
    ) -> Optional[ModelType]:
        stmt = select(self.model)
        stmt = self._apply_filters(stmt, filters)
        stmt = stmt.limit(1).with_for_update(skip_locked=skip_locked, nowait=nowait)
        res = await self.session.execute(stmt)
        return res.scalars().first()

    async def safe_commit(self) -> None:
        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise

    async def refresh(self, obj: ModelType) -> ModelType:
        await self.session.refresh(obj)
        return obj

    async def touch(self, id: Any, field: str = "updated_at") -> Optional[ModelType]:
        stmt = (
            update(self.model)
            .where(self.model.id == id)
            .values({field: func.now()})
            .returning(self.model)
        )
        res = await self.session.execute(stmt)
        await self.session.commit()
        return res.scalar_one_or_none()

    async def lazy_load(self, obj: ModelType, attribute_names: List[str]) -> None:
        await self.session.refresh(obj, attribute_names=attribute_names)
