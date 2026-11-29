from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, user_id_of
from app.core.postgres import get_sql_session
from app.schemas.common import Page
from app.schemas.notification import NotificationPublic, UnreadCount
from app.services.notifications import NotificationService
from app.utils.pagination import page_meta

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get(
    "",
    response_model=Page[NotificationPublic],
    summary="Listar mis notificaciones",
)
async def list_notifications(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    unread_only: bool = Query(False),
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_sql_session),
):
    data, total = await NotificationService(session).list(
        socio_id=user_id_of(user),
        page=page,
        limit=limit,
        unread_only=unread_only,
    )
    return {"data": data, "meta": page_meta(page=page, limit=limit, total=total)}


@router.get(
    "/unread-count",
    response_model=UnreadCount,
    summary="Cantidad de notificaciones sin leer",
)
async def unread_count(
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_sql_session),
):
    count = await NotificationService(session).unread_count(user_id_of(user))
    return {"count": count}


@router.patch(
    "/read-all",
    response_model=dict,
    summary="Marcar todas mis notificaciones como leídas",
)
async def mark_all_read(
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_sql_session),
):
    updated = await NotificationService(session).mark_all_read(user_id_of(user))
    return {"updated": updated}


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationPublic,
    summary="Marcar una notificación como leída",
)
async def mark_read(
    notification_id: str,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_sql_session),
):
    return await NotificationService(session).mark_read(
        socio_id=user_id_of(user),
        notification_id=notification_id,
    )
