from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, socio_to_user, user_id_of
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.postgres import get_sql_session
from app.models import Socio
from app.repositories.users import UserRepository
from app.schemas.progress import ProgressPublic, ProgressUpdate
from app.schemas.user import UserProfilePublic, UserPublic, UserUpdate
from app.services.progress import ProgressService
from app.utils.serializers import serialize_doc

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserPublic, summary="Ver mi perfil")
async def get_me(user=Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserPublic, summary="Actualizar mi perfil")
async def update_me(
    payload: UserUpdate,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    socio = await session.get(Socio, user_id_of(user))
    if socio is None:
        raise AppError(404, "USER_NOT_FOUND", "El usuario no existe")

    data = payload.model_dump(exclude_unset=True)
    if "name" in data and data["name"] is not None:
        socio.nombre = data["name"].strip()
    if "avatar_url" in data:
        socio.avatar_url = data["avatar_url"]
    if "bio" in data:
        socio.bio = data["bio"]
    socio.updated_at = datetime.now(UTC)
    await session.commit()

    mirror_payload = {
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
    await UserRepository(db).upsert_mirror(mirror_payload)
    return socio_to_user(socio)


@router.get(
    "/me/progress",
    response_model=list[ProgressPublic],
    summary="Ver mi progreso de lectura",
)
async def list_progress(
    limit: int = Query(20, ge=1, le=50),
    user=Depends(get_current_user),
    db=Depends(get_db),
):
    return await ProgressService(db).list(user_id=user_id_of(user), limit=limit)


@router.get(
    "/me/progress/{content_id}",
    response_model=ProgressPublic | None,
    summary="Ver mi progreso en un contenido",
)
async def get_progress(
    content_id: str,
    user=Depends(get_current_user),
    db=Depends(get_db),
):
    return await ProgressService(db).get(
        user_id=user_id_of(user),
        content_id=content_id,
    )


@router.put(
    "/me/progress/{content_id}",
    response_model=ProgressPublic,
    summary="Guardar mi progreso de lectura",
)
async def upsert_progress(
    content_id: str,
    payload: ProgressUpdate,
    user=Depends(get_current_user),
    db=Depends(get_db),
):
    return await ProgressService(db).upsert(
        user_id=user_id_of(user),
        content_id=content_id,
        data=payload,
    )


@router.get(
    "/{user_id}",
    response_model=UserProfilePublic,
    summary="Ver el perfil público de un usuario",
    description=(
        "Devuelve solo el nombre, avatar, biografía y fecha de registro. "
        "No expone correo, estado de la cuenta ni actividad de lectura."
    ),
)
async def get_user_profile(
    user_id: str,
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    user = await UserRepository(db).find_by_id(user_id)
    if user is None:
        socio = await session.get(Socio, user_id)
        if socio is None or socio.estado != "active":
            raise AppError(404, "USER_NOT_FOUND", "El usuario no existe")
        return {
            "id": socio.id,
            "name": socio.nombre,
            "avatar_url": socio.avatar_url,
            "bio": socio.bio,
            "created_at": socio.created_at,
        }
    if user.get("status") != "active":
        raise AppError(404, "USER_NOT_FOUND", "El usuario no existe")
    return serialize_doc(user)
