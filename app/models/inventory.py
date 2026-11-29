from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class Ejemplar(Base):
    """Copia física o unidad de stock de un contenido del catálogo Mongo."""

    __tablename__ = "ejemplares"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    contenido_id: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    codigo: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    ubicacion: Mapped[str | None] = mapped_column(String(100), nullable=True)
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="disponible")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
    )

    prestamos: Mapped[list[Prestamo]] = relationship(back_populates="ejemplar")


class Prestamo(Base):
    __tablename__ = "prestamos"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    socio_id: Mapped[str] = mapped_column(
        String(24),
        ForeignKey("socios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ejemplar_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("ejemplares.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    fecha_prestamo: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
    )
    fecha_vencimiento: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    fecha_devolucion: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="activo")

    ejemplar: Mapped[Ejemplar] = relationship(back_populates="prestamos")


class Reserva(Base):
    __tablename__ = "reservas"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    socio_id: Mapped[str] = mapped_column(
        String(24),
        ForeignKey("socios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    contenido_id: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    fecha_reserva: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
    )
    expira_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="pendiente")
