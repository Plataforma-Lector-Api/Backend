from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_admin, user_id_of
from app.core.database import get_db
from app.core.postgres import get_sql_session
from app.schemas.common import Page
from app.schemas.loan import AdminLoanUpdate, Availability, LoanCreate, LoanPublic
from app.services.loans import LoanService
from app.utils.pagination import page_meta

router = APIRouter(tags=["Loans"])


@router.get(
    "/loans/me",
    response_model=Page[LoanPublic],
    summary="Mis préstamos",
)
async def my_loans(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    data, total = await LoanService(session, db).my_loans(
        socio_id=user_id_of(user),
        page=page,
        limit=limit,
    )
    return {"data": data, "meta": page_meta(page=page, limit=limit, total=total)}


@router.post(
    "/loans",
    response_model=LoanPublic,
    status_code=201,
    summary="Pedir un préstamo",
)
async def request_loan(
    payload: LoanCreate,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    return await LoanService(session, db).request(
        socio_id=user_id_of(user),
        data=payload,
    )


@router.post(
    "/loans/{loan_id}/return",
    response_model=LoanPublic,
    summary="Devolver un préstamo",
)
async def return_loan(
    loan_id: str,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    return await LoanService(session, db).return_loan(
        socio_id=user_id_of(user),
        loan_id=loan_id,
    )


@router.get(
    "/contents/{content_id}/availability",
    response_model=Availability,
    summary="Disponibilidad de un contenido",
)
async def content_availability(
    content_id: str,
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    return await LoanService(session, db).availability(content_id)


@router.get(
    "/admin/loans",
    response_model=Page[LoanPublic],
    summary="Listar todos los préstamos (admin)",
)
async def admin_loans(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user=Depends(require_admin),  # noqa: ARG001
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    data, total = await LoanService(session, db).admin_list(page=page, limit=limit)
    return {"data": data, "meta": page_meta(page=page, limit=limit, total=total)}


@router.patch(
    "/admin/loans/{loan_id}",
    response_model=LoanPublic,
    summary="Actualizar un préstamo (admin)",
)
async def admin_update_loan(
    loan_id: str,
    payload: AdminLoanUpdate,
    user=Depends(require_admin),  # noqa: ARG001
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    return await LoanService(session, db).admin_update(loan_id, payload)
