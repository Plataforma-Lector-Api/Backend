from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from pymongo.asynchronous.database import AsyncDatabase
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AppError
from app.models import Ejemplar, Prestamo, Socio
from app.repositories.contents import ContentRepository
from app.schemas.loan import AdminLoanUpdate, Availability, LoanCreate, LoanPublic
from app.services.inventory import InventoryService
from app.services.notifications import NotificationService

DB_TO_API_STATUS = {
    "activo": "active",
    "devuelto": "returned",
    "vencido": "overdue",
}
API_TO_DB_STATUS = {value: key for key, value in DB_TO_API_STATUS.items()}


class LoanService:
    def __init__(self, session: AsyncSession, mongo_db: AsyncDatabase) -> None:
        self.session = session
        self.contents = ContentRepository(mongo_db)
        self.inventory = InventoryService(session, mongo_db)
        self.notifications = NotificationService(session)

    async def my_loans(
        self,
        *,
        socio_id: str,
        page: int,
        limit: int,
    ) -> tuple[list[LoanPublic], int]:
        total = await self.session.scalar(
            select(func.count()).select_from(Prestamo).where(Prestamo.socio_id == socio_id)
        )
        rows = await self.session.execute(
            select(Prestamo, Ejemplar)
            .join(Ejemplar, Ejemplar.id == Prestamo.ejemplar_id)
            .where(Prestamo.socio_id == socio_id)
            .order_by(Prestamo.fecha_prestamo.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        items = [(loan, copy) for loan, copy in rows.all()]
        titles = await self._titles({copy.contenido_id for _, copy in items})
        return [
            self._public(loan, copy, titles.get(copy.contenido_id)) for loan, copy in items
        ], int(total or 0)

    async def request(self, *, socio_id: str, data: LoanCreate) -> LoanPublic:
        # Serialize loan requests for this user, including requests for different titles.
        await self.session.scalar(select(Socio).where(Socio.id == socio_id).with_for_update())
        content = await self.contents.find_by_id(data.content_id)
        if content is None:
            raise AppError(404, "CONTENT_NOT_FOUND", "El contenido no existe")

        active_same = await self.session.scalar(
            select(Prestamo)
            .join(Ejemplar, Ejemplar.id == Prestamo.ejemplar_id)
            .where(
                Prestamo.socio_id == socio_id,
                Ejemplar.contenido_id == data.content_id,
                Prestamo.estado.in_(["activo", "vencido"]),
            )
        )
        if active_same is not None:
            raise AppError(
                409,
                "LOAN_ALREADY_ACTIVE",
                "Ya tienes un préstamo activo de este contenido",
            )

        active_count = await self.session.scalar(
            select(func.count())
            .select_from(Prestamo)
            .where(
                Prestamo.socio_id == socio_id,
                Prestamo.estado.in_(["activo", "vencido"]),
            )
        )
        if int(active_count or 0) >= settings.max_active_loans:
            raise AppError(
                403,
                "LOAN_LIMIT_REACHED",
                f"Ya tienes {settings.max_active_loans} préstamos activos",
            )

        copy = await self.inventory.available_copy(data.content_id)
        if copy is None:
            raise AppError(409, "LOAN_NOT_AVAILABLE", "No hay ejemplares disponibles")

        now = datetime.now(UTC)
        loan = Prestamo(
            id=str(uuid4()),
            socio_id=socio_id,
            ejemplar_id=copy.id,
            fecha_prestamo=now,
            fecha_vencimiento=now + timedelta(days=settings.loan_days),
            estado="activo",
        )
        copy.estado = "prestado"
        self.session.add(loan)
        await self.notifications.create(
            socio_id=socio_id,
            tipo="loan_created",
            titulo="Préstamo registrado",
            mensaje=f"Se registró el préstamo de «{content.get('title', 'contenido')}».",
            link="/mis-prestamos",
        )
        await self.session.commit()
        return self._public(loan, copy, content.get("title"))

    async def return_loan(self, *, socio_id: str, loan_id: str) -> LoanPublic:
        loan = await self.session.scalar(
            select(Prestamo).where(Prestamo.id == loan_id).with_for_update()
        )
        if loan is None or loan.socio_id != socio_id:
            raise AppError(404, "LOAN_NOT_FOUND", "El préstamo no existe")
        if loan.estado == "devuelto":
            raise AppError(409, "LOAN_ALREADY_RETURNED", "El préstamo ya fue devuelto")

        copy = await self.session.get(Ejemplar, loan.ejemplar_id)
        if copy is None:
            raise AppError(404, "COPY_NOT_FOUND", "El ejemplar no existe")

        loan.estado = "devuelto"
        loan.fecha_devolucion = datetime.now(UTC)
        copy.estado = "disponible"
        content = await self.contents.find_by_id(copy.contenido_id)
        title = content.get("title", "contenido") if content else "contenido"
        await self.notifications.create(
            socio_id=socio_id,
            tipo="loan_returned",
            titulo="Préstamo devuelto",
            mensaje=f"Devolviste «{title}».",
            link="/mis-prestamos",
        )
        await self.session.commit()
        return self._public(loan, copy, content.get("title") if content else None)

    async def availability(self, content_id: str) -> Availability:
        content = await self.contents.find_by_id(content_id)
        if content is None:
            raise AppError(404, "CONTENT_NOT_FOUND", "El contenido no existe")
        total, available = await self.inventory.counts(content_id)
        return Availability(total=total, available=available, reservable=available == 0)

    async def admin_list(
        self,
        *,
        page: int,
        limit: int,
    ) -> tuple[list[LoanPublic], int]:
        total = await self.session.scalar(select(func.count()).select_from(Prestamo))
        rows = await self.session.execute(
            select(Prestamo, Ejemplar)
            .join(Ejemplar, Ejemplar.id == Prestamo.ejemplar_id)
            .order_by(Prestamo.fecha_prestamo.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        items = [(loan, copy) for loan, copy in rows.all()]
        titles = await self._titles({copy.contenido_id for _, copy in items})
        return [
            self._public(loan, copy, titles.get(copy.contenido_id)) for loan, copy in items
        ], int(total or 0)

    async def admin_update(self, loan_id: str, data: AdminLoanUpdate) -> LoanPublic:
        loan = await self.session.scalar(
            select(Prestamo).where(Prestamo.id == loan_id).with_for_update()
        )
        if loan is None:
            raise AppError(404, "LOAN_NOT_FOUND", "El préstamo no existe")
        copy = await self.session.get(Ejemplar, loan.ejemplar_id)
        if copy is None:
            raise AppError(404, "COPY_NOT_FOUND", "El ejemplar no existe")

        if data.due_at is not None:
            loan.fecha_vencimiento = data.due_at
        if data.status is not None:
            if loan.estado == "devuelto" and data.status != "returned":
                raise AppError(
                    409, "LOAN_ALREADY_RETURNED", "No se puede reabrir un préstamo devuelto"
                )
            loan.estado = API_TO_DB_STATUS[data.status]
            if data.status == "returned":
                loan.fecha_devolucion = loan.fecha_devolucion or datetime.now(UTC)
                copy.estado = "disponible"
        await self.session.commit()
        content = await self.contents.find_by_id(copy.contenido_id)
        return self._public(loan, copy, content.get("title") if content else None)

    async def _titles(self, content_ids: set[str]) -> dict[str, str]:
        titles: dict[str, str] = {}
        for content_id in content_ids:
            content = await self.contents.find_by_id(content_id)
            if content is not None:
                titles[content_id] = str(content.get("title", content_id))
        return titles

    @staticmethod
    def _public(loan: Prestamo, copy: Ejemplar, title: str | None) -> LoanPublic:
        status = DB_TO_API_STATUS.get(loan.estado, "active")
        if status == "active":
            due = loan.fecha_vencimiento
            if due.tzinfo is None:
                due = due.replace(tzinfo=UTC)
            if due < datetime.now(UTC):
                status = "overdue"
        return LoanPublic(
            id=loan.id,
            content_id=copy.contenido_id,
            content_title=title or copy.contenido_id,
            copy_code=copy.codigo,
            status=status,  # type: ignore[arg-type]
            loaned_at=loan.fecha_prestamo,
            due_at=loan.fecha_vencimiento,
            returned_at=loan.fecha_devolucion,
        )
