from __future__ import annotations

from typing import Any

import jwt
from bson import ObjectId
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AppError
from app.core.postgres import get_sql_session
from app.core.security import decode_token
from app.models import Socio

bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Pega aquí el access token JWT (sin la palabra Bearer).",
)


def socio_to_user(socio: Socio) -> dict[str, Any]:
    """Adapta el modelo SQL al formato que ya usan los endpoints existentes."""
    return {
        "_id": ObjectId(socio.id),
        "id": socio.id,
        "name": socio.nombre,
        "email": socio.email,
        "role": socio.rol,
        "status": socio.estado,
        "avatar_url": socio.avatar_url,
        "bio": socio.bio,
        "created_at": socio.created_at,
        "updated_at": socio.updated_at,
        "last_login_at": socio.last_login_at,
    }


async def _resolve_user(token: str, session: AsyncSession) -> dict[str, Any]:
    try:
        payload = decode_token(token)
    except jwt.PyJWTError as exc:
        raise AppError(401, "INVALID_TOKEN", "El token no es válido o expiró") from exc

    if payload.get("type") != "access":
        raise AppError(401, "INVALID_TOKEN", "Se requiere un access token")

    socio = await session.get(Socio, payload.get("sub", ""))
    if socio is None or socio.estado != "active":
        raise AppError(401, "USER_NOT_FOUND", "El usuario no existe o está deshabilitado")
    return socio_to_user(socio)


def _token_from_request(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None,
) -> str | None:
    cookie_token = request.cookies.get(settings.access_cookie_name)
    if cookie_token:
        return cookie_token
    if credentials is not None:
        return credentials.credentials
    return None


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_sql_session),
) -> dict[str, Any]:
    token = _token_from_request(request, credentials)
    if not token:
        raise AppError(401, "UNAUTHORIZED", "Debes iniciar sesión")
    return await _resolve_user(token, session)


async def get_optional_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_sql_session),
) -> dict[str, Any] | None:
    token = _token_from_request(request, credentials)
    if not token:
        return None
    return await _resolve_user(token, session)


async def require_admin(
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    if user.get("role") != "admin":
        raise AppError(403, "FORBIDDEN", "Se requiere rol de administrador")
    return user


def user_id_of(user: dict[str, Any]) -> str:
    return str(user["_id"])
