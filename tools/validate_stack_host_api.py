"""Diagnostic only: final host API against isolated real Docker databases.

Use when image construction failed; this does NOT validate the distributable image.
"""
from pathlib import Path
import os
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
config = json.loads((ROOT / "tmp/stack-validation/compose.json").read_text())
env = os.environ.copy()
env.update({k: str(v) for k, v in config["services"]["backend"]["environment"].items() if v is not None})
env.update(POSTGRES_HOST="127.0.0.1", POSTGRES_PORT="15432",
           TIMESCALE_HOST="127.0.0.1", TIMESCALE_PORT="15434",
           REDIS_HOST="127.0.0.1", REDIS_PORT="16379", MQTT_HOST="127.0.0.1", MQTT_PORT="11883",
           CHROMA_HOST="127.0.0.1", CHROMA_PORT="18001", OPENAI_API_KEY="", ANTHROPIC_API_KEY="",
           OPCUA_ENDPOINT="opc.tcp://127.0.0.1:14840/forzy/server/", RAG_DOCUMENTS_DIR=str(ROOT / "rag/documents"))
for args in (["alembic", "upgrade", "head"], ["app.scripts.seed"],
             ["app.scripts.import_history", "data/history_forzy_iolink.csv"]):
    subprocess.run([sys.executable, "-m", *args], env=env, cwd=ROOT / "backend", check=True)
subprocess.run([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "18000"],
               env=env, cwd=ROOT / "backend", check=True)
