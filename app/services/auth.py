from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import jwt
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AppError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models import RefreshToken, Socio
from app.repositories.users import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest


def _as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


class AuthService:
    def __init__(self, session: AsyncSession, mongo_db: AsyncDatabase) -> None:
        self.session = session
        self.mirror = UserRepository(mongo_db)

    async def register(self, data: RegisterRequest) -> dict[str, Any]:
        email = data.email.lower().strip()
        existing = await self.session.scalar(select(Socio).where(Socio.email == email))
        if existing is not None:
            raise AppError(409, "EMAIL_EXISTS", "El correo ya está registrado")

        now = datetime.now(UTC)
        socio = Socio(
            id=str(ObjectId()),
            nombre=data.name.strip(),
            email=email,
            password_hash=hash_password(data.password),
            rol="reader",
            estado="active",
            created_at=now,
            updated_at=now,
        )
        self.session.add(socio)
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise AppError(409, "EMAIL_EXISTS", "El correo ya está registrado") from exc

        await self._sync_mirror(socio)
        return self._public_user(socio)

    async def login(self, data: LoginRequest) -> dict[str, Any]:
        email = data.email.lower().strip()
        socio = await self.session.scalar(select(Socio).where(Socio.email == email))
        if socio is None or not verify_password(data.password, socio.password_hash):
            raise AppError(401, "INVALID_CREDENTIALS", "Correo o contraseña incorrectos")
        if socio.estado != "active":
            raise AppError(403, "USER_DISABLED", "La cuenta está deshabilitada")

        socio.last_login_at = datetime.now(UTC)
        await self.session.commit()
        await self._sync_mirror(socio)

        tokens = await self._issue_tokens(socio)
        await self.session.commit()
        return {"user": self._public_user(socio), **tokens}

    async def refresh(self, refresh_token: str | None) -> dict[str, Any]:
        if not refresh_token:
            raise AppError(401, "INVALID_REFRESH_TOKEN", "No hay una sesión para renovar")

        try:
            payload = decode_token(refresh_token)
        except jwt.PyJWTError as exc:
            raise AppError(
                401,
                "INVALID_REFRESH_TOKEN",
                "El refresh token no es válido o expiró",
            ) from exc

        if payload.get("type") != "refresh":
            raise AppError(401, "INVALID_REFRESH_TOKEN", "Tipo de token incorrecto")

        token_hash = hash_token(refresh_token)
        record = await self.session.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash).with_for_update()
        )
        if record is None or record.revoked_at is not None:
            raise AppError(401, "REFRESH_TOKEN_REVOKED", "El refresh token fue revocado")
        expires_at = _as_utc(record.expires_at)
        if expires_at is None or expires_at <= datetime.now(UTC):
            raise AppError(401, "INVALID_REFRESH_TOKEN", "El refresh token expiró")

        socio = await self.session.get(Socio, payload.get("sub", ""))
        if socio is None or socio.estado != "active":
            raise AppError(401, "USER_NOT_FOUND", "El usuario ya no está disponible")

        record.revoked_at = datetime.now(UTC)
        tokens = await self._issue_tokens(socio)
        await self.session.commit()
        return {"user": self._public_user(socio), **tokens}

    async def logout(self, refresh_token: str | None) -> None:
        if not refresh_token:
            return
        record = await self.session.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == hash_token(refresh_token))
        )
        if record is not None and record.revoked_at is None:
            record.revoked_at = datetime.now(UTC)
            await self.session.commit()

    async def _issue_tokens(self, socio: Socio) -> dict[str, str]:
        access_token = create_access_token(socio.id, socio.rol)
        refresh_token = create_refresh_token(socio.id, socio.rol)
        now = datetime.now(UTC)
        self.session.add(
            RefreshToken(
                id=str(uuid4()),
                socio_id=socio.id,
                token_hash=hash_token(refresh_token),
                expires_at=now + timedelta(days=settings.refresh_token_expire_days),
                created_at=now,
            )
        )
        await self.session.flush()
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }

    async def _sync_mirror(self, socio: Socio) -> None:
        """Crea/actualiza el documento Mongo usado por perfiles y reseñas."""
        try:
            await self.mirror.upsert_mirror(
                {
                    "id": socio.id,
                    "name": socio.nombre,
                    "email": socio.email,
                    "password_hash": socio.password_hash,
                    "role": socio.rol,
                    "status": socio.estado,
                    "avatar_url": socio.avatar_url,
                    "bio": socio.bio,
                    "created_at": socio.created_at,
                    "updated_at": socio.updated_at,
                    "last_login_at": socio.last_login_at,
                }
            )
        except Exception:
            # Mongo no debe tumbar el login si el espejo de perfil falla.
            pass

    @staticmethod
    def _public_user(socio: Socio) -> dict[str, Any]:
        return {
            "id": socio.id,
            "name": socio.nombre,
            "email": socio.email,
            "role": socio.rol,
            "status": socio.estado,
            "avatar_url": socio.avatar_url,
            "bio": socio.bio,
            "created_at": socio.created_at,
            "last_login_at": socio.last_login_at,
        }
