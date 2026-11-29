"""Bootstrap de contas sem credenciais publicas e rotacao explicita."""
import secrets

import pytest
from sqlalchemy import select

from app.core.security import verify_password
from app.modules.auth.models import User
from app.scripts import seed as seed_module


async def test_seed_requires_initial_admin_password(catalog_sessionmaker, monkeypatch):
    monkeypatch.setattr(seed_module, "catalog_session_factory", catalog_sessionmaker)
    for username, _, _ in seed_module._SEED_USERS:
        monkeypatch.delenv(f"SEED_{username.upper()}_PASSWORD", raising=False)
    with pytest.raises(ValueError, match="SEED_ADMIN_PASSWORD"):
        await seed_module.seed()
    async with catalog_sessionmaker() as session:
        assert (await session.execute(select(User))).scalars().all() == []


async def test_seed_preserves_password_until_explicit_rotation(catalog_sessionmaker, monkeypatch):
    monkeypatch.setattr(seed_module, "catalog_session_factory", catalog_sessionmaker)
    for username, _, _ in seed_module._SEED_USERS:
        monkeypatch.delenv(f"SEED_{username.upper()}_PASSWORD", raising=False)
    initial = secrets.token_hex(24)
    replacement = secrets.token_hex(24)
    monkeypatch.setenv("SEED_ADMIN_PASSWORD", initial)
    await seed_module.seed()
    monkeypatch.setenv("SEED_ADMIN_PASSWORD", replacement)
    await seed_module.seed()
    async with catalog_sessionmaker() as session:
        users = (await session.execute(select(User))).scalars().all()
        assert len(users) == 1
        assert verify_password(initial, users[0].password_hash)
    await seed_module.seed(rotate_passwords=True)
    async with catalog_sessionmaker() as session:
        user = (await session.execute(select(User))).scalar_one()
        assert verify_password(replacement, user.password_hash)
        assert not verify_password(initial, user.password_hash)


def test_startup_rejects_empty_or_published_jwt_in_development():
    from app.core.config import Settings
    from app.main import _assert_production_secure

    for secret in ("", "dev-only-secret-change-me-use-openssl-rand-hex-32"):
        cfg = Settings(environment="development", jwt_secret_key=secret)
        with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
            _assert_production_secure(cfg)


def test_startup_accepts_generated_jwt_and_requires_production_rbac():
    from app.core.config import Settings
    from app.main import _assert_production_secure

    cfg = Settings(environment="production", jwt_secret_key=secrets.token_hex(32), rbac_enabled=True)
    _assert_production_secure(cfg)
    with pytest.raises(RuntimeError, match="RBAC_ENABLED"):
        _assert_production_secure(cfg.model_copy(update={"rbac_enabled": False}))
