from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pymongo.asynchronous.database import AsyncDatabase
from sqlalchemy import select

from app.core.postgres import SessionLocal
from app.models import Socio


def _as_datetime(value: Any, fallback: datetime) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=UTC)
    return fallback


async def backfill_users_from_mongo(db: AsyncDatabase) -> int:
    """Copia a PostgreSQL los usuarios históricos que solo existen en MongoDB.

    Es idempotente: nunca sobrescribe credenciales, roles ni estados que ya
    fueron modificados en la base relacional. Los IDs se conservan para que las
    reseñas, colecciones y progreso existentes sigan apuntando al mismo usuario.
    """
    async with SessionLocal() as session:
        existing_ids = set((await session.scalars(select(Socio.id))).all())
        existing_emails = {
            email.lower().strip()
            for email in (await session.scalars(select(Socio.email))).all()
        }

        inserted = 0
        async for document in db.users.find({}):
            user_id = str(document.get("_id") or document.get("id") or "")
            email = str(document.get("email") or "").lower().strip()
            password_hash = document.get("password_hash")
            if not user_id or not email or not password_hash:
                continue
            if user_id in existing_ids or email in existing_emails:
                continue

            now = datetime.now(UTC)
            session.add(
                Socio(
                    id=user_id,
                    nombre=str(document.get("name") or email.split("@")[0]),
                    email=email,
                    password_hash=str(password_hash),
                    rol=str(document.get("role") or "reader"),
                    estado=str(document.get("status") or "active"),
                    avatar_url=document.get("avatar_url"),
                    bio=document.get("bio"),
                    created_at=_as_datetime(document.get("created_at"), now),
                    updated_at=_as_datetime(document.get("updated_at"), now),
                    last_login_at=document.get("last_login_at"),
                )
            )
            existing_ids.add(user_id)
            existing_emails.add(email)
            inserted += 1

        if inserted:
            await session.commit()
        return inserted
