from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

from app.core.database import database
from app.core.postgres import engine, init_sql
from app.core.security import hash_password
from app.main import app
from app.models import Base
from app.scripts.backfill_users import backfill_users_from_mongo
from app.scripts.indexes import ensure_indexes

TEST_DB = "lector_plus_test"


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    await database.connect()
    assert database.db is not None
    db = database.db
    await ensure_indexes(db)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
    await init_sql()

    for name in ("users", "contents", "collections", "reviews", "reading_progress"):
        await db[name].delete_many({})

    now = datetime.now(UTC)
    admin_id = ObjectId()
    reader_id = ObjectId()
    await db.users.insert_many(
        [
            {
                "_id": admin_id,
                "name": "Admin Test",
                "email": "admin@test.com",
                "password_hash": hash_password("Admin123!"),
                "role": "admin",
                "status": "active",
                "created_at": now,
                "updated_at": now,
                "last_login_at": None,
            },
            {
                "_id": reader_id,
                "name": "Reader Test",
                "email": "reader@test.com",
                "password_hash": hash_password("Reader123!"),
                "role": "reader",
                "status": "active",
                "created_at": now,
                "updated_at": now,
                "last_login_at": None,
            },
        ]
    )

    await backfill_users_from_mongo(db)

    first_id = ObjectId()
    second_id = ObjectId()
    await db.contents.insert_many(
        [
            {
                "_id": first_id,
                "title": "MongoDB aplicado",
                "author": "Ana Autora",
                "type": "book",
                "description": "Consultas y agregaciones con MongoDB.",
                "tags": ["mongodb", "bases-de-datos"],
                "language": "es",
                "published_at": datetime(2023, 1, 1, tzinfo=UTC),
                "status": "published",
                "popularity": 10,
                "rating_avg": 0.0,
                "rating_count": 0,
                "file_id": None,
                "created_at": now,
                "updated_at": now,
            },
            {
                "_id": second_id,
                "title": "FastAPI en práctica",
                "author": "Luis Autor",
                "type": "article",
                "description": "APIs modernas con Python.",
                "tags": ["python", "fastapi"],
                "language": "es",
                "published_at": datetime(2024, 1, 1, tzinfo=UTC),
                "status": "published",
                "popularity": 5,
                "rating_avg": 0.0,
                "rating_count": 0,
                "file_id": None,
                "created_at": now,
                "updated_at": now,
            },
        ]
    )
    await db.collections.insert_one(
        {
            "user_id": reader_id,
            "content_id": first_id,
            "added_at": now,
        }
    )
    await db.reviews.insert_one(
        {
            "user_id": reader_id,
            "content_id": first_id,
            "rating": 5,
            "comment": "Excelente.",
            "created_at": now,
            "updated_at": now,
        }
    )
    await db.contents.update_one(
        {"_id": first_id},
        {"$set": {"rating_avg": 5.0, "rating_count": 1}},
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        yield http

    await database.client.drop_database(TEST_DB)
    await database.disconnect()


async def login(client: AsyncClient, email: str, password: str) -> dict:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200, response.text
    return response.json()


async def test_health_and_openapi(client: AsyncClient) -> None:
    assert (await client.get("/health")).json()["status"] == "ok"
    assert (await client.get("/ready")).status_code == 200
    for path in ("/health", "/ready"):
        response = await client.head(path)
        assert response.status_code == 200
        assert response.content == b""
    openapi = (await client.get("/openapi.json")).json()
    assert "paths" in openapi
    assert "/api/v1/contents" in openapi["paths"]


async def test_login_and_profile(client: AsyncClient) -> None:
    result = await login(client, "reader@test.com", "Reader123!")
    assert set(result) == {"user"}
    profile = await client.get("/api/v1/auth/me")
    assert profile.status_code == 200
    assert profile.json()["email"] == "reader@test.com"
    assert "password_hash" not in profile.json()


async def test_catalog_search_and_top_rated(client: AsyncClient) -> None:
    catalog = await client.get("/api/v1/contents")
    assert catalog.status_code == 200
    assert catalog.json()["meta"]["total"] == 2

    search = await client.get("/api/v1/contents/search", params={"q": "MongoDB"})
    assert search.status_code == 200
    assert search.json()["meta"]["total"] >= 1

    top_rated = await client.get("/api/v1/contents/top-rated")
    assert top_rated.status_code == 200
    assert top_rated.json()[0]["title"] == "MongoDB aplicado"


async def test_library_and_recommendations(client: AsyncClient) -> None:
    await login(client, "reader@test.com", "Reader123!")

    library = await client.get("/api/v1/collections/me")
    assert library.status_code == 200
    assert library.json()["meta"]["total"] == 1
    assert library.json()["data"][0]["content"]["title"] == "MongoDB aplicado"

    recommendations = await client.get(
        "/api/v1/collections/me/recommendations",
    )
    assert recommendations.status_code == 200
    assert all(item["title"] != "MongoDB aplicado" for item in recommendations.json())


async def test_admin_dashboard_and_permissions(client: AsyncClient) -> None:
    await login(client, "admin@test.com", "Admin123!")

    dashboard = await client.get("/api/v1/admin/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json()["totals"]["users"] == 2
    assert dashboard.json()["totals"]["contents"] == 2

    await login(client, "reader@test.com", "Reader123!")
    forbidden = await client.get("/api/v1/admin/dashboard")
    assert forbidden.status_code == 403


async def test_query_catalog_endpoint(client: AsyncClient) -> None:
    response = await client.get("/api/v1/queries")
    assert response.status_code == 200
    assert len(response.json()) == 10


async def test_validation_error_format(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "no-es-correo", "password": "x"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_cookie_refresh_rotation_and_logout(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login", json={"email": "reader@test.com", "password": "Reader123!"}
    )
    assert set(response.json()) == {"user"}
    assert all("HttpOnly" in cookie for cookie in response.headers.get_list("set-cookie"))
    previous = client.cookies.get("lector_refresh")
    assert (await client.post("/api/v1/auth/refresh")).status_code == 200
    assert client.cookies.get("lector_refresh") != previous
    replay = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": previous}, headers={"Cookie": ""}
    )
    assert replay.status_code == 401
    assert (await client.post("/api/v1/auth/logout")).status_code == 200
    assert (await client.get("/api/v1/auth/me")).status_code == 401
    assert (await client.post("/api/v1/auth/refresh")).status_code == 401


async def test_inventory_loans_notifications_flow(client: AsyncClient) -> None:
    await login(client, "admin@test.com", "Admin123!")
    catalog = (await client.get("/api/v1/contents")).json()["data"]
    content_id = catalog[0]["id"]
    copy = await client.post(
        "/api/v1/admin/inventory",
        json={
            "content_id": content_id,
            "codigo": "TEST-001",
            "ubicacion": "Sala A",
        },
    )
    assert copy.status_code == 201, copy.text
    copy_id = copy.json()["id"]
    await login(client, "reader@test.com", "Reader123!")
    assert (await client.get(f"/api/v1/contents/{content_id}/availability")).json()[
        "available"
    ] == 1
    loan = await client.post("/api/v1/loans", json={"content_id": content_id})
    assert loan.status_code == 201, loan.text
    loan_id = loan.json()["id"]
    assert (await client.post("/api/v1/loans", json={"content_id": content_id})).status_code == 409
    assert (await client.get(f"/api/v1/contents/{content_id}/availability")).json()[
        "available"
    ] == 0
    assert (await client.get("/api/v1/loans/me")).json()["meta"]["total"] == 1
    assert (await client.get("/api/v1/notifications/unread-count")).json()["count"] == 1
    notes = (await client.get("/api/v1/notifications")).json()["data"]
    assert (await client.patch(f"/api/v1/notifications/{notes[0]['id']}/read")).status_code == 200
    assert (await client.get("/api/v1/notifications/unread-count")).json()["count"] == 0
    await login(client, "admin@test.com", "Admin123!")
    assert (await client.delete(f"/api/v1/admin/inventory/{copy_id}")).status_code == 409
    assert (
        await client.patch(f"/api/v1/admin/inventory/{copy_id}", json={"status": "available"})
    ).status_code == 409
    await login(client, "reader@test.com", "Reader123!")
    returned = await client.post(f"/api/v1/loans/{loan_id}/return")
    assert returned.status_code == 200, returned.text
    assert returned.json()["status"] == "returned"
    assert (await client.post(f"/api/v1/loans/{loan_id}/return")).status_code == 409
    assert (await client.get(f"/api/v1/contents/{content_id}/availability")).json()[
        "available"
    ] == 1


async def test_sql_user_status_is_authoritative(client: AsyncClient) -> None:
    await login(client, "reader@test.com", "Reader123!")
    reader_cookie = client.cookies.get("lector_access")
    reader_id = (await client.get("/api/v1/auth/me")).json()["id"]
    await login(client, "admin@test.com", "Admin123!")
    disabled = await client.patch(f"/api/v1/admin/users/{reader_id}", json={"status": "disabled"})
    assert disabled.status_code == 200
    profile = await client.get(
        "/api/v1/auth/me", headers={"Cookie": f"lector_access={reader_cookie}"}
    )
    assert profile.status_code == 401
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "reader@test.com",
            "password": "Reader123!",
        },
    )
    assert response.status_code == 403


async def test_sql_catalog_and_parameters(client: AsyncClient) -> None:
    assert (await client.get("/api/v1/queries/sql")).status_code == 200
    assert (await client.get("/api/v1/queries/sql/loan_counts_by_status")).status_code == 401
    await login(client, "admin@test.com", "Admin123!")
    assert (await client.get("/api/v1/queries/sql/loan_counts_by_status")).status_code == 200
    assert (
        await client.get("/api/v1/queries/sql/top_borrowed_contents?limit=oops")
    ).status_code == 400
    assert (
        await client.get(
            "/api/v1/queries/sql/inventory_by_content",
            params={
                "content_id": "' OR 1=1 --",
            },
        )
    ).json()["count"] == 0


async def test_reject_cross_site_mutation(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        headers={"Origin": "https://evil.test"},
        json={"email": "reader@test.com", "password": "Reader123!"},
    )
    assert response.status_code == 403


async def test_r2_upload_download_and_failed_replacement(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.services import files

    storage = AsyncMock()
    storage.enabled = True
    monkeypatch.setattr(files, "R2Storage", lambda: storage)
    await login(client, "admin@test.com", "Admin123!")
    content_id = (await client.get("/api/v1/contents")).json()["data"][0]["id"]
    data = b"%PDF-1.7\nexample"
    uploaded = await client.post(
        f"/api/v1/contents/{content_id}/file",
        files={"file": ("lectura.pdf", data, "application/pdf")},
    )
    assert uploaded.status_code == 200, uploaded.text
    storage.upload.assert_awaited_once()
    old_key = uploaded.json()["id"]
    content = (await client.get(f"/api/v1/contents/{content_id}")).json()
    assert content["has_file"] is True

    stream = AsyncMock()
    stream.read.side_effect = [data, b""]
    storage.open_download.return_value = stream
    downloaded = await client.get(f"/api/v1/contents/{content_id}/file")
    assert downloaded.status_code == 200
    assert downloaded.content == data
    storage.open_download.assert_awaited_once_with(old_key)
    stream.close.assert_awaited_once()

    storage.upload.side_effect = RuntimeError("storage unavailable")
    # ASGITransport re-raises unexpected errors after the exception handler runs.
    with pytest.raises(RuntimeError, match="storage unavailable"):
        await client.post(
            f"/api/v1/contents/{content_id}/file",
            files={"file": ("replacement.pdf", data, "application/pdf")},
        )
    storage.delete.assert_not_awaited()
    metadata = await client.get(f"/api/v1/contents/{content_id}/file/metadata")
    assert metadata.json()["id"] == old_key


async def test_registration_and_gridfs_file(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Nueva Lectora",
            "email": "nueva@test.com",
            "password": "Password123!",
        },
    )
    assert response.status_code == 201, response.text
    assert "password_hash" not in response.json()
    await login(client, "nueva@test.com", "Password123!")
    assert (await client.get("/api/v1/auth/me")).json()["email"] == "nueva@test.com"
    await login(client, "admin@test.com", "Admin123!")
    content_id = (await client.get("/api/v1/contents")).json()["data"][0]["id"]
    data = b"%PDF-1.7\ngridfs"
    uploaded = await client.post(
        f"/api/v1/contents/{content_id}/file",
        files={"file": ("archivo.pdf", data, "application/pdf")},
    )
    assert uploaded.status_code == 200, uploaded.text
    downloaded = await client.get(f"/api/v1/contents/{content_id}/file")
    assert downloaded.content == data


async def test_admin_create_user_and_self_protection(client: AsyncClient) -> None:
    await login(client, "reader@test.com", "Reader123!")
    body = {"name": "Cuenta creada", "email": "creada@test.com", "password": "Password123!"}
    assert (await client.post("/api/v1/admin/users", json=body)).status_code == 403
    await login(client, "admin@test.com", "Admin123!")
    admin_id = (await client.get("/api/v1/auth/me")).json()["id"]
    created = await client.post("/api/v1/admin/users", json=body)
    assert created.status_code == 201, created.text
    assert created.json()["role"] == "reader"
    assert "password_hash" not in created.json()
    assert (await client.post("/api/v1/admin/users", json=body)).status_code == 409
    for change in ({"status": "disabled"}, {"role": "reader"}):
        response = await client.patch(f"/api/v1/admin/users/{admin_id}", json=change)
        assert response.status_code == 409
