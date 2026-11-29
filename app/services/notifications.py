from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.models import Notificacion
from app.schemas.notification import NotificationPublic


def serialize_notification(item: Notificacion) -> dict:
    return {
        "id": item.id,
        "type": item.tipo,
        "title": item.titulo,
        "message": item.mensaje,
        "link": item.link,
        "read": item.leida,
        "created_at": item.created_at,
    }


class NotificationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list(
        self,
        *,
        socio_id: str,
        page: int,
        limit: int,
        unread_only: bool = False,
    ) -> tuple[list[NotificationPublic], int]:
        filters = [Notificacion.socio_id == socio_id]
        if unread_only:
            filters.append(Notificacion.leida.is_(False))

        total = await self.session.scalar(
            select(func.count()).select_from(Notificacion).where(*filters)
        )
        result = await self.session.scalars(
            select(Notificacion)
            .where(*filters)
            .order_by(Notificacion.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        return [
            NotificationPublic(**serialize_notification(item)) for item in result
        ], int(total or 0)

    async def unread_count(self, socio_id: str) -> int:
        total = await self.session.scalar(
            select(func.count())
            .select_from(Notificacion)
            .where(Notificacion.socio_id == socio_id, Notificacion.leida.is_(False))
        )
        return int(total or 0)

    async def mark_read(self, *, socio_id: str, notification_id: str) -> NotificationPublic:
        item = await self.session.get(Notificacion, notification_id)
        if item is None or item.socio_id != socio_id:
            raise AppError(404, "NOTIFICATION_NOT_FOUND", "La notificación no existe")
        item.leida = True
        await self.session.commit()
        return NotificationPublic(**serialize_notification(item))

    async def mark_all_read(self, socio_id: str) -> int:
        result = await self.session.execute(
            select(Notificacion).where(
                Notificacion.socio_id == socio_id,
                Notificacion.leida.is_(False),
            )
        )
        items = list(result.scalars())
        for item in items:
            item.leida = True
        await self.session.commit()
        return len(items)

    async def create(
        self,
        *,
        socio_id: str,
        tipo: str,
        titulo: str,
        mensaje: str,
        link: str | None = None,
        commit: bool = False,
    ) -> Notificacion:
        item = Notificacion(
            id=str(uuid4()),
            socio_id=socio_id,
            tipo=tipo,
            titulo=titulo,
            mensaje=mensaje,
            link=link,
            leida=False,
            created_at=datetime.now(UTC),
        )
        self.session.add(item)
        if commit:
            await self.session.commit()
        return item
