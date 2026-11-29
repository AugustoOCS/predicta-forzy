"""Autenticacao por contas persistidas com hashing argon2 e RBAC."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_actor
from app.core.rbac import require_role
from app.core.security import create_access_token, verify_password
from app.infra.db.base import get_catalog_session
from app.modules.auth.models import User
from app.modules.auth.repository import UserRepository
from app.modules.auth.schemas import LoginIn, TokenOut, UserAccount, UserOut

router = APIRouter(tags=["auth"])

@router.post("/auth/login", response_model=TokenOut)
async def login(payload: LoginIn, session: AsyncSession = Depends(get_catalog_session)) -> TokenOut:
    """Autentica exclusivamente uma conta ativa do catalogo."""
    user = await UserRepository(session).get_by_username(payload.username)
    if (
        user is not None
        and user.is_active
        and verify_password(payload.password, user.password_hash)
    ):
        token = create_access_token(user.username, user.role)
        return TokenOut(access_token=token, username=user.username, role=user.role)

    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciais invalidas")


@router.get("/auth/me", response_model=UserOut)
async def me(
    actor: str = Depends(get_current_actor),
    session: AsyncSession = Depends(get_catalog_session),
) -> UserOut:
    """Devolve o usuario corrente, resolvido a partir do token Bearer."""
    if actor == "anonymous":
        return UserOut(username="anonymous", role="viewer")
    user = await UserRepository(session).get_by_username(actor)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Conta indisponivel")
    return UserOut(username=user.username, role=user.role)


@router.get(
    "/users",
    response_model=list[UserAccount],
    dependencies=[Depends(require_role("admin"))],
)
async def list_users(
    session: AsyncSession = Depends(get_catalog_session),
) -> list[User]:
    """Lista as contas de usuario cadastradas (requer papel admin)."""
    return await UserRepository(session).list_all()
