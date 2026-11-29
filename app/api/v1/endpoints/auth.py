from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.cookies import clear_auth_cookies, set_auth_cookies
from app.core.database import get_db
from app.core.postgres import get_sql_session
from app.core.rate_limit import limiter
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
)
from app.schemas.common import Message
from app.schemas.user import UserPublic
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=UserPublic,
    status_code=201,
    summary="Registrar una cuenta en PostgreSQL",
)
async def register(
    payload: RegisterRequest,
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    return await AuthService(session, db).register(payload)


@router.post(
    "/login",
    response_model=LoginResponse,
    summary="Iniciar sesión; los tokens quedan en cookies HttpOnly",
)
@limiter.limit("10/minute")
async def login(
    request: Request,  # noqa: ARG001
    response: Response,
    payload: LoginRequest,
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    result = await AuthService(session, db).login(payload)
    set_auth_cookies(
        response,
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
    )
    return {"user": result["user"]}


@router.post(
    "/refresh",
    response_model=LoginResponse,
    summary="Renovar la sesión usando la cookie HttpOnly",
)
async def refresh(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    token = request.cookies.get(settings.refresh_cookie_name)
    if not token and payload is not None:
        token = payload.refresh_token
    result = await AuthService(session, db).refresh(token)
    set_auth_cookies(
        response,
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
    )
    return {"user": result["user"]}


@router.post("/logout", response_model=Message, summary="Cerrar sesión y borrar cookies")
async def logout(
    request: Request,
    response: Response,
    payload: LogoutRequest | None = None,
    session: AsyncSession = Depends(get_sql_session),
    db=Depends(get_db),
):
    token = request.cookies.get(settings.refresh_cookie_name)
    if not token and payload is not None:
        token = payload.refresh_token
    await AuthService(session, db).logout(token)
    clear_auth_cookies(response)
    return {"message": "Sesión cerrada correctamente"}


@router.get("/me", response_model=UserPublic, summary="Obtener el usuario autenticado")
async def me(user=Depends(get_current_user)):
    return user
