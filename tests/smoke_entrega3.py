"""Smoke test manual de Entrega 3 sobre una API desplegada.

Ejecutar: python tests/smoke_entrega3.py https://lector-api-k2ak.onrender.com
Crea datos identificados como demo; elimina su contenido y da de baja su ejemplar
y cuenta al terminar. Nunca modifica cuentas o contenidos ajenos a esta ejecución.
No imprime contraseñas ni cookies.
"""

from __future__ import annotations

import secrets
import sys
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx


def main(base: str) -> None:
    prefix = uuid4().hex[:10]
    with httpx.Client(base_url=base.rstrip("/"), timeout=120) as admin:

        def check(response: httpx.Response, expected: int = 200) -> dict:
            if response.status_code != expected:
                raise AssertionError(
                    f"{response.request.method} {response.request.url.path}: "
                    f"{response.status_code} (esperado {expected})"
                )
            return response.json()

        ready = check(admin.get("/ready"))
        assert ready.get("sql") == "postgresql", "La API aun no ejecuta la Entrega 3 con PostgreSQL"
        print("OK readiness MongoDB + PostgreSQL")
        auth = check(
            admin.post(
                "/api/v1/auth/login",
                json={
                    "email": "admin@lector.com",
                    "password": "Admin123!",
                },
            )
        )
        assert set(auth) == {"user"}
        assert admin.cookies.get("lector_access")
        print("OK login SQL, respuesta sin tokens")
        account = {
            "name": "Alta administrativa demo",
            "email": f"alta-e3-{prefix}@example.com",
            "password": secrets.token_urlsafe(24),
        }
        created = check(admin.post("/api/v1/admin/users", json=account), 201)
        try:
            assert created["role"] == "reader" and "password_hash" not in created
            check(admin.post("/api/v1/admin/users", json=account), 409)
            check(
                admin.patch(
                    f"/api/v1/admin/users/{auth['user']['id']}", json={"status": "disabled"}
                ),
                409,
            )
        finally:
            check(admin.patch(f"/api/v1/admin/users/{created['id']}", json={"status": "disabled"}))
        print("OK alta administrativa, duplicado y proteccion de cuenta propia")
        content = check(
            admin.post(
                "/api/v1/contents",
                json={
                    "title": f"Demo Entrega 3 {prefix}",
                    "author": "Grupo 17",
                    "description": "Dato temporal de verificacion SQL y NoSQL",
                    "tags": ["demo-entrega-3"],
                },
            ),
            201,
        )
        content_id = content["id"]
        reader_id = None
        copy_id = None
        loan_id = None
        reader = httpx.Client(base_url=base.rstrip("/"), timeout=120)
        try:
            check(admin.get(f"/api/v1/contents/{content_id}"))
            check(
                admin.patch(
                    f"/api/v1/contents/{content_id}",
                    json={
                        "description": "Actualizado por verificacion de CRUD MongoDB",
                    },
                )
            )
            copy = check(
                admin.post(
                    "/api/v1/admin/inventory",
                    json={
                        "content_id": content_id,
                        "codigo": f"DEMO-{prefix}",
                        "ubicacion": "Demo",
                    },
                ),
                201,
            )
            copy_id = copy["id"]
            check(
                admin.patch(
                    f"/api/v1/admin/inventory/{copy_id}", json={"ubicacion": "Demo actualizada"}
                )
            )
            stock = check(admin.get(f"/api/v1/contents/{content_id}/availability"))
            assert stock["available"] == 1
            print("OK CRUD MongoDB create/read/update; inventario SQL create/read/update")

            email = f"demo-e3-{prefix}@example.com"
            password = secrets.token_urlsafe(24)
            user = check(
                reader.post(
                    "/api/v1/auth/register",
                    json={
                        "name": "Demo Entrega 3",
                        "email": email,
                        "password": password,
                    },
                ),
                201,
            )
            reader_id = user["id"]
            check(reader.post("/api/v1/auth/login", json={"email": email, "password": password}))
            check(reader.get("/api/v1/auth/me"))
            check(reader.post("/api/v1/auth/refresh"))
            with ThreadPoolExecutor(max_workers=2) as workers:
                responses = list(
                    workers.map(
                        lambda _: reader.post("/api/v1/loans", json={"content_id": content_id}),
                        range(2),
                    )
                )
            assert sorted(r.status_code for r in responses) == [201, 409]
            loan = check(next(r for r in responses if r.status_code == 201), 201)
            print("OK concurrencia PostgreSQL: dos solicitudes, un solo prestamo")
            loan_id = loan["id"]
            check(reader.post("/api/v1/loans", json={"content_id": content_id}), 409)
            check(admin.delete(f"/api/v1/admin/inventory/{copy_id}"), 409)
            assert check(reader.get("/api/v1/loans/me"))["meta"]["total"] == 1
            assert check(reader.get("/api/v1/notifications/unread-count"))["count"] == 1
            notes = check(reader.get("/api/v1/notifications"))["data"]
            check(reader.patch(f"/api/v1/notifications/{notes[0]['id']}/read"))
            check(reader.post(f"/api/v1/loans/{loan_id}/return"))
            loan_id = None
            assert (
                check(reader.get(f"/api/v1/contents/{content_id}/availability"))["available"] == 1
            )
            check(reader.patch("/api/v1/notifications/read-all"))
            assert check(reader.get("/api/v1/notifications/unread-count"))["count"] == 0
            print("OK registro, refresh, prestamo, errores 409, devolucion y notificaciones")
            for name, params in [
                ("inventory_by_content", {"content_id": content_id}),
                ("loans_by_user", {"socio_id": reader_id}),
                ("overdue_loans", {}),
                ("unread_notifications", {"socio_id": reader_id}),
                ("loan_counts_by_status", {}),
                ("top_borrowed_contents", {"limit": "5"}),
            ]:
                check(admin.get(f"/api/v1/queries/sql/{name}", params=params))
            print("OK seis consultas SQL reales parametrizadas")
        finally:
            if loan_id:
                check(reader.post(f"/api/v1/loans/{loan_id}/return"))
            reader.close()
            if copy_id:
                check(admin.delete(f"/api/v1/admin/inventory/{copy_id}"))
            if reader_id:
                check(admin.patch(f"/api/v1/admin/users/{reader_id}", json={"status": "disabled"}))
            check(admin.delete(f"/api/v1/contents/{content_id}"))
            print("OK limpieza: contenido eliminado, ejemplar y cuenta demo deshabilitados")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python tests/smoke_entrega3.py URL_API")
    main(sys.argv[1])
