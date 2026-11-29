from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.core.postgres import get_sql_session
from app.schemas.stats import QueryInfo
from app.services.query_catalog import QUERY_CATALOG
from app.services.sql_queries import SQL_QUERY_CATALOG, run_sql_query

router = APIRouter(prefix="/queries", tags=["Consultas MongoDB"])


@router.get(
    "",
    response_model=list[QueryInfo],
    summary="Catálogo de las 10 consultas MongoDB",
    description=(
        "Devuelve la documentación viva de las 10 consultas: endpoint, operadores "
        "de MongoDB utilizados e índice que las soporta."
    ),
)
async def list_queries():
    return QUERY_CATALOG


@router.get(
    "/sql",
    summary="Catálogo de consultas SQL parametrizadas",
    tags=["Consultas SQL"],
)
async def list_sql_queries():
    return [
        {
            "name": item["name"],
            "description": item["description"],
            "params": item["params"],
        }
        for item in SQL_QUERY_CATALOG
    ]


@router.get(
    "/sql/{name}",
    summary="Ejecutar una consulta SQL parametrizada (admin)",
    tags=["Consultas SQL"],
)
async def execute_sql_query(
    name: str,
    request: Request,
    user=Depends(require_admin),  # noqa: ARG001
    session: AsyncSession = Depends(get_sql_session),
):
    return await run_sql_query(session, name, dict(request.query_params))
