from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.utils.serializers import serialize_value

SQL_QUERY_CATALOG: list[dict[str, Any]] = [
    {
        "name": "loans_by_user",
        "description": "Préstamos de un socio con el código del ejemplar.",
        "params": ["socio_id"],
        "sql": (
            "SELECT p.id, p.estado, p.fecha_prestamo, p.fecha_vencimiento, "
            "e.codigo, e.contenido_id "
            "FROM prestamos p "
            "JOIN ejemplares e ON e.id = p.ejemplar_id "
            "WHERE p.socio_id = :socio_id "
            "ORDER BY p.fecha_prestamo DESC"
        ),
    },
    {
        "name": "overdue_loans",
        "description": "Préstamos activos o vencidos cuya fecha de vencimiento ya pasó.",
        "params": ["now"],
        "sql": (
            "SELECT p.id, p.socio_id, p.fecha_vencimiento, e.codigo, e.contenido_id "
            "FROM prestamos p "
            "JOIN ejemplares e ON e.id = p.ejemplar_id "
            "WHERE p.estado IN ('activo', 'vencido') "
            "AND p.fecha_vencimiento < :now "
            "ORDER BY p.fecha_vencimiento ASC"
        ),
    },
    {
        "name": "inventory_by_content",
        "description": "Ejemplares y estados de un contenido.",
        "params": ["content_id"],
        "sql": (
            "SELECT id, codigo, ubicacion, estado, created_at "
            "FROM ejemplares "
            "WHERE contenido_id = :content_id "
            "ORDER BY codigo ASC"
        ),
    },
    {
        "name": "unread_notifications",
        "description": "Notificaciones sin leer de un socio.",
        "params": ["socio_id", "leida"],
        "sql": (
            "SELECT id, tipo, titulo, mensaje, link, leida, created_at "
            "FROM notificaciones "
            "WHERE socio_id = :socio_id AND leida = :leida "
            "ORDER BY created_at DESC"
        ),
    },
    {
        "name": "loan_counts_by_status",
        "description": "Conteo de préstamos agrupado por estado.",
        "params": [],
        "sql": "SELECT estado, COUNT(*) AS total FROM prestamos GROUP BY estado ORDER BY estado",
    },
    {
        "name": "top_borrowed_contents",
        "description": "Contenidos con más préstamos registrados.",
        "params": ["limit"],
        "sql": (
            "SELECT contenido_id, COUNT(*) AS total "
            "FROM prestamos p "
            "JOIN ejemplares e ON e.id = p.ejemplar_id "
            "GROUP BY contenido_id "
            "ORDER BY total DESC "
            "LIMIT :limit"
        ),
    },
]

_BY_NAME = {item["name"]: item for item in SQL_QUERY_CATALOG}


def _coerce_params(name: str, raw: dict[str, str]) -> dict[str, Any]:
    params: dict[str, Any] = {}
    for key, value in raw.items():
        if key == "limit":
            try:
                params[key] = max(1, min(int(value), 100))
            except ValueError as exc:
                raise AppError(400, "INVALID_PARAM", "El límite debe ser un entero") from exc
        elif key == "leida":
            params[key] = value.lower() in {"1", "true", "yes"}
        elif key == "now":
            try:
                params[key] = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError as exc:
                raise AppError(400, "INVALID_PARAM", "La fecha 'now' no es válida") from exc
        else:
            params[key] = value

    if name == "overdue_loans" and "now" not in params:
        params["now"] = datetime.now(UTC)
    if name == "unread_notifications" and "leida" not in params:
        params["leida"] = False
    if name == "top_borrowed_contents" and "limit" not in params:
        params["limit"] = 10
    return params


async def run_sql_query(
    session: AsyncSession,
    name: str,
    raw_params: dict[str, str],
) -> dict[str, Any]:
    query = _BY_NAME.get(name)
    if query is None:
        raise AppError(404, "SQL_QUERY_NOT_FOUND", "La consulta SQL no existe")

    params = _coerce_params(name, raw_params)
    missing = [param for param in query["params"] if param not in params]
    if missing:
        raise AppError(
            422,
            "MISSING_SQL_PARAM",
            f"Faltan parámetros: {', '.join(missing)}",
        )

    result = await session.execute(text(query["sql"]), params)
    rows = [serialize_value(dict(row._mapping)) for row in result]
    return {
        "name": name,
        "description": query["description"],
        "params": params,
        "rows": rows,
        "count": len(rows),
    }
