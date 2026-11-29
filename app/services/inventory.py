from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from pymongo.asynchronous.database import AsyncDatabase
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.models import Ejemplar, Prestamo
from app.repositories.contents import ContentRepository
from app.schemas.inventory import InventoryCreate, InventoryItemPublic, InventoryUpdate

STATUS_TO_DB = {
    "available": "disponible",
    "loaned": "prestado",
    "reserved": "reservado",
    "retired": "baja",
}
STATUS_TO_API = {value: key for key, value in STATUS_TO_DB.items()}


class InventoryService:
    def __init__(self, session: AsyncSession, mongo_db: AsyncDatabase) -> None:
        self.session = session
        self.contents = ContentRepository(mongo_db)

    async def list(
        self,
        *,
        page: int,
        limit: int,
        content_id: str | None = None,
    ) -> tuple[list[InventoryItemPublic], int]:
        filters = []
        if content_id:
            filters.append(Ejemplar.contenido_id == content_id)

        total = await self.session.scalar(
            select(func.count()).select_from(Ejemplar).where(*filters)
        )
        result = await self.session.scalars(
            select(Ejemplar)
            .where(*filters)
            .order_by(Ejemplar.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        items = list(result)
        titles = await self._titles({item.contenido_id for item in items})
        return [self._public(item, titles.get(item.contenido_id)) for item in items], int(
            total or 0
        )

    async def create(self, data: InventoryCreate) -> InventoryItemPublic:
        content = await self.contents.find_by_id(data.content_id)
        if content is None:
            raise AppError(404, "CONTENT_NOT_FOUND", "El contenido no existe en MongoDB")

        item = Ejemplar(
            id=str(uuid4()),
            contenido_id=data.content_id,
            codigo=data.codigo.strip(),
            ubicacion=data.ubicacion.strip() if data.ubicacion else None,
            estado="disponible",
            created_at=datetime.now(UTC),
        )
        self.session.add(item)
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise AppError(409, "COPY_CODE_EXISTS", "El código del ejemplar ya existe") from exc
        return self._public(item, content.get("title"))

    async def update(self, item_id: str, data: InventoryUpdate) -> InventoryItemPublic:
        item = await self.session.scalar(
            select(Ejemplar).where(Ejemplar.id == item_id).with_for_update()
        )
        if item is None:
            raise AppError(404, "COPY_NOT_FOUND", "El ejemplar no existe")

        payload = data.model_dump(exclude_unset=True)
        if payload.get("codigo"):
            item.codigo = payload["codigo"].strip()
        if "ubicacion" in payload:
            item.ubicacion = payload["ubicacion"].strip() if payload["ubicacion"] else None
        if payload.get("status"):
            if payload["status"] in {"loaned", "reserved"}:
                raise AppError(
                    409, "INVALID_COPY_STATUS", "El estado se gestiona mediante préstamos"
                )
            if item.estado in {"prestado", "reservado"}:
                raise AppError(409, "COPY_IN_USE", "Primero debes cerrar el préstamo del ejemplar")
            item.estado = STATUS_TO_DB[payload["status"]]

        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise AppError(409, "COPY_CODE_EXISTS", "El código del ejemplar ya existe") from exc

        content = await self.contents.find_by_id(item.contenido_id)
        return self._public(item, content.get("title") if content else None)

    async def retire(self, item_id: str) -> None:
        item = await self.session.scalar(
            select(Ejemplar).where(Ejemplar.id == item_id).with_for_update()
        )
        if item is None:
            raise AppError(404, "COPY_NOT_FOUND", "El ejemplar no existe")
        active = await self.session.scalar(
            select(Prestamo).where(
                Prestamo.ejemplar_id == item_id,
                Prestamo.estado.in_(["activo", "vencido"]),
            )
        )
        if active is not None:
            raise AppError(
                409,
                "COPY_HAS_ACTIVE_LOAN",
                "No se puede dar de baja un ejemplar con préstamo activo",
            )
        item.estado = "baja"
        await self.session.commit()

    async def available_copy(self, content_id: str) -> Ejemplar | None:
        return await self.session.scalar(
            select(Ejemplar)
            .where(
                Ejemplar.contenido_id == content_id,
                Ejemplar.estado == "disponible",
            )
            .order_by(Ejemplar.created_at.asc())
            .with_for_update(skip_locked=True)
            .limit(1)
        )

    async def counts(self, content_id: str) -> tuple[int, int]:
        total = await self.session.scalar(
            select(func.count())
            .select_from(Ejemplar)
            .where(Ejemplar.contenido_id == content_id, Ejemplar.estado != "baja")
        )
        available = await self.session.scalar(
            select(func.count())
            .select_from(Ejemplar)
            .where(Ejemplar.contenido_id == content_id, Ejemplar.estado == "disponible")
        )
        return int(total or 0), int(available or 0)

    async def _titles(self, content_ids: set[str]) -> dict[str, str]:
        titles: dict[str, str] = {}
        for content_id in content_ids:
            content = await self.contents.find_by_id(content_id)
            if content is not None:
                titles[content_id] = str(content.get("title", content_id))
        return titles

    @staticmethod
    def _public(item: Ejemplar, title: str | None) -> InventoryItemPublic:
        return InventoryItemPublic(
            id=item.id,
            content_id=item.contenido_id,
            content_title=title or item.contenido_id,
            code=item.codigo,
            location=item.ubicacion,
            status=STATUS_TO_API.get(item.estado, item.estado),
            created_at=item.created_at,
        )
