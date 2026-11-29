from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin, socio_to_user, user_id_of
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.postgres import get_sql_session
from app.models import RefreshToken, Socio
from app.repositories.users import UserRepository
from app.schemas.auth import RegisterRequest
from app.schemas.common import Page
from app.schemas.content import ContentPublic
from app.schemas.stats import DashboardResponse
from app.schemas.user import AdminUserUpdate, UserPublic
from app.services.auth import AuthService
from app.services.contents import ContentService
from app.services.stats import StatsService
from app.utils.pagination import page_meta

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get(
    "/dashboard",
    response_model=DashboardResponse,
    summary="Dashboard administrativo (Consulta 10)",
    description=(
        "Consulta MongoDB #10: combina `$group`, `$dateToString`, `$facet`, `$count` "
        "y `$lookup` para métricas globales. El total de usuarios se lee de PostgreSQL."
    ),
    tags=["Admin", "Consultas MongoDB"],
)
async def dashboard(
    user=Depends(require_admin),  # noqa: ARG001
    db=Depends(get_db),
    session: AsyncSession = Depends(get_sql_session),
):
    result = await StatsService(db).dashboard()
    result["totals"]["users"] = int(
        await session.scalar(select(func.count()).select_from(Socio)) or 0
    )
    return result


@router.get(
    "/users",
    response_model=Page[UserPublic],
    summary="Listar usuarios (admin)",
)
async def list_users(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    search: str | None = None,
    user=Depends(require_admin),  # noqa: ARG001
    session: AsyncSession = Depends(get_sql_session),
):
    filters = []
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(or_(Socio.nombre.ilike(pattern), Socio.email.ilike(pattern)))

    total = await session.scalar(select(func.count()).select_from(Socio).where(*filters))
    rows = await session.scalars(
        select(Socio)
        .where(*filters)
        .order_by(Socio.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    )
    return {
        "data": [socio_to_user(item) for item in rows],
        "meta": page_meta(page=page, limit=limit, total=int(total or 0)),
    }


@router.post(
    "/users", response_model=UserPublic, status_code=201, summary="Crear cuenta lectora (admin)"
)
async def create_user(
    payload: RegisterRequest,
    admin=Depends(require_admin),  # noqa: ARG001
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    return await AuthService(session, db).register(payload)


@router.patch(
    "/users/{user_id}",
    response_model=UserPublic,
    summary="Actualizar rol o estado de un usuario (admin)",
)
async def update_user(
    user_id: str,
    payload: AdminUserUpdate,
    admin=Depends(require_admin),
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    socio = await session.get(Socio, user_id)
    if socio is None:
        raise AppError(404, "USER_NOT_FOUND", "El usuario no existe")

    data = payload.model_dump(exclude_unset=True)
    if user_id == user_id_of(admin) and (
        data.get("status") == "disabled" or data.get("role") == "reader"
    ):
        raise AppError(409, "SELF_ADMIN_CHANGE", "No puedes desactivar tu propia administración")
    now = datetime.now(UTC)
    if data.get("role") is not None:
        socio.rol = data["role"]
    if data.get("status") is not None:
        socio.estado = data["status"]
        if socio.estado == "disabled":
            await session.execute(
                update(RefreshToken)
                .where(
                    RefreshToken.socio_id == socio.id,
                    RefreshToken.revoked_at.is_(None),
                )
                .values(revoked_at=now)
            )
    socio.updated_at = now
    await session.commit()

    await UserRepository(db).upsert_mirror(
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
    return socio_to_user(socio)


@router.get(
    "/contents",
    response_model=Page[ContentPublic],
    summary="Listar todos los contenidos, incluidos borradores (admin)",
)
async def list_all_contents(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: str = Query("all"),
    user=Depends(require_admin),
    db=Depends(get_db),
):
    data, total = await ContentService(db).list(
        page=page,
        limit=limit,
        status=status,
        sort="-created_at",
        user_id=user_id_of(user),
    )
    return {"data": data, "meta": page_meta(page=page, limit=limit, total=total)}
