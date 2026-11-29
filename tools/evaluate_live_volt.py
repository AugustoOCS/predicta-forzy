"""Opt-in live Volt tool loop: public bundled corpus only, <=3 calls, read-only."""
import argparse
import asyncio
from datetime import UTC, datetime
import hashlib
import json
import logging
import os
from pathlib import Path
import sys
import time
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
QUESTION = "Posso misturar graxas incompatíveis? Consulte os manuais e cite a fonte."


async def evaluate():
    from app.core.config import Settings, get_settings
    settings = Settings(_env_file=ROOT / ".env")
    if settings.llm_provider != "openai" or not settings.openai_api_key:
        raise SystemExit("OpenAI not configured; no request made.")
    os.environ["OPENAI_API_KEY"] = settings.openai_api_key
    os.environ["LLM_PROVIDER"] = "openai"
    os.environ["LLM_MODEL"] = settings.llm_model
    os.environ["RAG_VECTOR_BACKEND"] = "memory"
    # Empty temporary directory excludes every external/local private document.
    external_docs = tempfile.TemporaryDirectory(prefix="volt-public-corpus-only-")
    os.environ["RAG_DOCUMENTS_DIR"] = external_docs.name
    os.environ["RBAC_ENABLED"] = "true"
    get_settings.cache_clear()
    settings = settings.model_copy(update={"rbac_enabled": True, "rag_vector_backend": "memory", "rag_documents_dir": external_docs.name})
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
    from app.infra.db.base import CatalogBase
    from app.modules.assets.repository import AssetRepository
    from app.modules.rag.llm import LlmClient
    from app.modules.telemetry.repository import TelemetryRepository
    from app.modules.volt import agent as agent_module
    from app.modules.volt.repository import WorkOrderRepository
    from app.modules.volt.schemas import VoltStateModel

    calls, executions = [], []

    class BoundedClient(LlmClient):
        async def complete_with_tools(self, messages, tools):
            if len(calls) >= 3:
                raise RuntimeError("Provider round limit reached")
            started = time.perf_counter()
            call = {"round": len(calls) + 1}
            calls.append(call)
            allowed = [t for t in tools if t["function"]["name"] == "buscar_manuais"]
            try:
                result = await super().complete_with_tools(messages, allowed)
                call["tool_calls"] = [t.get("function", {}).get("name") for t in result.get("tool_calls", [])]
                return result
            finally:
                call["elapsed_seconds"] = round(time.perf_counter() - started, 3)

    class RecordedAgent(agent_module.VoltAgent):
        async def _execute(self, name, args):
            if name != "buscar_manuais":
                executions.append({"name": name, "blocked": True})
                return {"erro": "Only manual retrieval allowed in this evaluation"}
            result = await super()._execute(name, args)
            executions.append({"name": name, "arguments": args, "result": result})
            return result

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    report = {
        "executed_at": datetime.now(UTC).isoformat(), "provider": "openai", "model": settings.llm_model,
        "question": QUESTION,
        "environment": "Real OpenAI + production VoltAgent loop/retrieval; ephemeral SQLite; viewer; RBAC true",
        "harness_restrictions": "Only buscar_manuais exposed/executable; <=3 calls; external documents disabled; only public bundled corpus; no OS or notifications",
        "agent_sha256": hashlib.sha256((ROOT / "backend/app/modules/volt/agent.py").read_bytes()).hexdigest(),
    }
    started = time.perf_counter()
    previous_limit = agent_module._MAX_STEPS
    agent_module._MAX_STEPS = 3
    try:
        async with engine.begin() as connection:
            await connection.run_sync(CatalogBase.metadata.create_all)
        async with sessions() as session:
            agent = RecordedAgent(assets=AssetRepository(session), telemetry=TelemetryRepository(session),
                work_orders=WorkOrderRepository(session), settings=settings, role="viewer",
                llm=BoundedClient(provider="openai", api_key=settings.openai_api_key, model=settings.llm_model))
            response = await agent.run(QUESTION, VoltStateModel(), [])
            report["response"] = response.model_dump(mode="json")
    except Exception as exc:
        report["error_type"] = type(exc).__name__
    finally:
        agent_module._MAX_STEPS = previous_limit
        await engine.dispose()
        external_docs.cleanup()
    report["elapsed_seconds"] = round(time.perf_counter() - started, 3)
    report["provider_rounds"] = calls
    report["tools_executed"] = executions
    report["tool_loop_validated"] = bool(executions and any(x.get("result", {}).get("trechos") for x in executions)
        and len(calls) >= 2 and report.get("response", {}).get("sources") and not report.get("error_type"))
    report["limitations"] = "One restricted read-only technical case; no telemetry, PostgreSQL/Chroma, operational validation or population-level quality estimate. Billing usage not returned by production client."
    target = ROOT / "docs/evidence/live_volt_evaluation.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"path": str(target), "rounds": len(calls), "tool_loop_validated": report["tool_loop_validated"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-paid-api", action="store_true", required=True)
    parser.parse_args()
    logging.disable(logging.CRITICAL)
    try:
        asyncio.run(evaluate())
    except Exception as exc:
        raise SystemExit("Live Volt evaluation failed: " + type(exc).__name__)
