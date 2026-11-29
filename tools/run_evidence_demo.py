"""Local screenshot fixture: real application, ephemeral SQLite, official seed/CSV.

Run from repository root: python tools/run_evidence_demo.py
This is NOT a production deployment or a PostgreSQL integration test.
"""
import asyncio
import os
from pathlib import Path
import secrets
import json
import sys
from contextlib import asynccontextmanager

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
os.chdir(ROOT / "backend")
os.environ.update(ENVIRONMENT="test", JWT_SECRET_KEY=secrets.token_hex(32),
                  FEATURE_GOVERNANCE="false", RBAC_ENABLED="true",
                  RAG_VECTOR_BACKEND="memory", LOG_LEVEL="WARNING",
                  OPENAI_API_KEY="", ANTHROPIC_API_KEY="",
                  CORS_ORIGINS="http://localhost:3000,http://127.0.0.1:3000")
for feature in ("AUTH", "ASSETS", "TELEMETRY", "VISION", "AUTOMATION", "ML", "ALERTS", "RAG", "VOLT"):
    os.environ[f"FEATURE_{feature}"] = "true"
credentials_file = ROOT / "tmp/evidence-credentials.json"
credentials_file.parent.mkdir(exist_ok=True)
password = secrets.token_urlsafe(32)
credentials_file.write_text(json.dumps({"username": "admin", "password": password}), encoding="utf-8")
os.environ["SEED_ADMIN_PASSWORD"] = password

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool
import app.infra.db.base as db

engine = create_async_engine("sqlite+aiosqlite:///:memory:", poolclass=StaticPool)
factory = async_sessionmaker(engine, expire_on_commit=False)
db.catalog_engine = db.timeseries_engine = engine
db.catalog_session_factory = db.timeseries_session_factory = factory

from app.main import app
from app.infra.db.timescale import timeseries_metadata, telemetry_processed
from app.scripts.seed import seed
from app.scripts.import_history import _data_rows, parse_row, MOTOR_COLUMNS

@asynccontextmanager
async def fixture_lifespan(_app):
    async with engine.begin() as conn:
        await conn.run_sync(db.CatalogBase.metadata.create_all)
        await conn.run_sync(timeseries_metadata.create_all)
    await seed()
    rows = _data_rows(str(ROOT / "backend/data/history_forzy_iolink.csv"))
    async with factory() as session:
        for start in range(0, len(rows), 1000):
            samples = [sample for row in rows[start:start + 1000]
                       for sample in parse_row(row, MOTOR_COLUMNS)]
            if samples:
                await session.execute(telemetry_processed.insert(), samples)
        await session.commit()
    print(f"Evidence fixture ready: {len(rows)} CSV rows, no timestamp rewriting", flush=True)
    yield
    await engine.dispose()

app.router.lifespan_context = fixture_lifespan

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
