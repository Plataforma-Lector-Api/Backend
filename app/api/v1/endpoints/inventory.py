from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.core.database import get_db
from app.core.postgres import get_sql_session
from app.schemas.common import Message, Page
from app.schemas.inventory import InventoryCreate, InventoryItemPublic, InventoryUpdate
from app.services.inventory import InventoryService
from app.utils.pagination import page_meta

router = APIRouter(prefix="/admin/inventory", tags=["Admin", "Inventory"])


@router.get("", response_model=Page[InventoryItemPublic], summary="Listar ejemplares")
async def list_inventory(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    content_id: str | None = None,
    user=Depends(require_admin),  # noqa: ARG001
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    data, total = await InventoryService(session, db).list(
        page=page,
        limit=limit,
        content_id=content_id,
    )
    return {"data": data, "meta": page_meta(page=page, limit=limit, total=total)}


@router.post(
    "",
    response_model=InventoryItemPublic,
    status_code=201,
    summary="Crear un ejemplar",
)
async def create_inventory(
    payload: InventoryCreate,
    user=Depends(require_admin),  # noqa: ARG001
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    return await InventoryService(session, db).create(payload)


@router.patch(
    "/{item_id}",
    response_model=InventoryItemPublic,
    summary="Editar un ejemplar",
)
async def update_inventory(
    item_id: str,
    payload: InventoryUpdate,
    user=Depends(require_admin),  # noqa: ARG001
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    return await InventoryService(session, db).update(item_id, payload)


@router.delete(
    "/{item_id}",
    response_model=Message,
    summary="Dar de baja un ejemplar",
)
async def retire_inventory(
    item_id: str,
    user=Depends(require_admin),  # noqa: ARG001
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    await InventoryService(session, db).retire(item_id)
    return {"message": "Ejemplar dado de baja correctamente"}
