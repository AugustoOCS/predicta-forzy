"""Historico conversacional com SQL real em SQLite e LLM roteirizado."""
from datetime import UTC, datetime
import json
import os
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from app.core import rbac
from app.core.config import Settings
from app.core.security import create_access_token
from app.modules.assets.models import Asset
from app.modules.assets.repository import AssetRepository
from app.modules.telemetry.repository import TelemetryRepository
from app.modules.volt.agent import VoltAgent
from app.modules.volt.models import WorkOrder
from app.modules.volt.repository import WorkOrderRepository
from app.modules.volt.schemas import VoltStateModel


@pytest.fixture
async def stored_history(catalog_sessionmaker):
    async with catalog_sessionmaker() as session:
        session.add_all([Asset(tag="MTR-H01", name="Mancal de teste"),
                         Asset(tag="MTR-H02", name="Outro mancal"),
                         Asset(tag="MTR-H03", name="Sem OS")])
        await session.commit()
        for tag in ("MTR-H01", "MTR-H02"):
            await WorkOrderRepository(session).create(WorkOrder(
                number=f"{tag}-OS001", asset_tag=tag, symptom="vibração",
                fault="Suspeita de desalinhamento", confidence=0.7, priority="media",
                status="aberta", opened_by="operador-teste",
                created_at=datetime(2026, 11, 19, 12, 30, tzinfo=UTC),
                actions_taken="Inspeção visual registrada; encaminhado para alinhamento."))


def headers(role="operator"):
    return {"Authorization": "Bearer " + create_access_token("test-history", role)}


async def test_history_persisted_api(client, stored_history, monkeypatch):
    monkeypatch.setattr(rbac, "rbac_enforced", lambda: True)
    question = {"message": "Qual o histórico de manutenção do MTR-H01?"}
    response = await client.post("/api/v1/volt/message", json=question, headers=headers())
    assert response.status_code == 200
    body = response.json()
    assert len(body["maintenance_history"]) == 1
    assert body["maintenance_history"][0]["number"] == "MTR-H01-OS001"
    for text in ("2026-11-19T12:30:00", "vibração", "Inspeção visual", "CMMS/ERP", "aberta"):
        assert text in body["message"]
    assert "MTR-H02-OS001" not in body["message"]
    assert body["work_order"] is None
    target = os.environ.get("HISTORY_EVIDENCE_PATH")
    if target:
        Path(target).write_text(json.dumps({
            "executed_at": datetime.now(UTC).isoformat(),
            "environment": "ASGI + SQLite em memória; OS persistida de teste; sem serviço externo",
            "data_origin": "Registro de manutenção SIMULADO inserido no banco de teste; não é manutenção real da Forzy.",
            "input": question,
            "expected": "Somente OS da TAG, com número, data, status, sintoma e ação; sem inventar reparo ou CMMS.",
            "http_status": response.status_code, "obtained": body,
            "analysis": "Endpoint, serviço e SQL SQLite exercitados. Não valida PostgreSQL nem LLM real.",
        }, ensure_ascii=False, indent=2), encoding="utf-8")


async def test_history_asks_asset_then_reads(client, stored_history):
    first = (await client.post("/api/v1/volt/message", json={"message": "Histórico de manutenção"}, headers=headers())).json()
    assert first["state"]["pending_history"]
    second = (await client.post("/api/v1/volt/message", json={"message": "MTR-H01", "state": first["state"]}, headers=headers())).json()
    assert second["maintenance_history"][0]["number"] == "MTR-H01-OS001"
    assert not second["state"]["pending_history"]


async def test_history_empty_and_unknown(client, stored_history):
    for tag, expected in [("MTR-H03", "Nenhuma ordem"), ("MTR-H99", "Não encontrei")]:
        body = (await client.post("/api/v1/volt/message", json={"message": f"Histórico de manutenção {tag}"}, headers=headers())).json()
        assert expected in body["message"]
        assert body["maintenance_history"] == []


async def test_history_rbac_does_not_leak(client, stored_history, monkeypatch):
    monkeypatch.setattr(rbac, "rbac_enforced", lambda: True)
    query = {"message": "Histórico de manutenção MTR-H01"}
    assert (await client.post("/api/v1/volt/message", json=query)).status_code == 401
    denied = (await client.post("/api/v1/volt/message", json=query, headers=headers("viewer"))).json()
    assert "requer papel" in denied["message"]
    assert denied["maintenance_history"] == []
    assert "Inspeção" not in denied["message"]


async def test_agent_history_tool_reads_persisted_orders(stored_history, catalog_sessionmaker, timeseries_sessionmaker, monkeypatch):
    monkeypatch.setattr(rbac, "rbac_enforced", lambda: True)
    llm = AsyncMock()
    llm.complete_with_tools.side_effect = [
        {"role": "assistant", "content": None, "tool_calls": [{"id": "history-1",
         "function": {"name": "historico_manutencao", "arguments": '{"tag":"MTR-H01"}'}}]},
        {"role": "assistant", "content": "Consultei a OS persistida MTR-H01-OS001."},
    ]
    async with catalog_sessionmaker() as catalog, timeseries_sessionmaker() as telemetry:
        agent = VoltAgent(assets=AssetRepository(catalog), telemetry=TelemetryRepository(telemetry),
                          work_orders=WorkOrderRepository(catalog), settings=Settings(), role="operator", llm=llm)
        reply = await agent.run("Consulte intervenções anteriores", VoltStateModel(), [])
        assert reply.maintenance_history[0].number == "MTR-H01-OS001"
        tool_output = next(m for m in llm.complete_with_tools.call_args_list[-1].args[0] if m["role"] == "tool")
        assert "Inspeção visual" in tool_output["content"]
        assert "MTR-H02" not in tool_output["content"]
        agent._role = "viewer"
        result = await agent._execute("historico_manutencao", {"tag": "MTR-H01"})
        assert result["orders"] == []
        assert "requer papel" in result["message"]


async def test_volt_knowledge_uses_shared_operational_context(client, stored_history, monkeypatch):
    from app.modules.rag.schemas import ChatResponse
    from app.modules.rag.service import rag_service

    contexts = []

    async def answer(request, context):
        contexts.append(context)
        return ChatResponse(answer="Contexto recebido", mode="offline", sources=[],
                            asset_tag=request.asset_tag, used_asset_context=bool(context))

    monkeypatch.setattr(rag_service, "answer", answer)
    reply = await client.post("/api/v1/volt/message", headers=headers(),
                              json={"message": "Qual o modelo do MTR-H01?"})
    assert reply.status_code == 200
    assert contexts
    for section in ("Ativo: MTR-H01", "Baseline:", "Anomalia:", "Classificador de falhas:"):
        assert section in contexts[0]


async def test_history_missing_action_is_not_invented(client, catalog_sessionmaker, stored_history):
    from sqlalchemy import update
    async with catalog_sessionmaker() as session:
        await session.execute(update(WorkOrder).where(WorkOrder.asset_tag == "MTR-H01").values(actions_taken=None))
        await session.commit()
    body = (await client.post("/api/v1/volt/message", headers=headers(),
                              json={"message": "Ordens de serviço MTR-H01"})).json()
    assert "execução de reparo não comprovada" in body["message"]
    assert body["maintenance_history"][0]["actions_taken"] is None


def test_history_migration_preserves_old_orders(monkeypatch):
    import importlib.util
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import create_engine, inspect, text

    path = Path(__file__).parents[1] / "alembic/versions/0009_work_order_actions.py"
    spec = importlib.util.spec_from_file_location("history_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE work_orders (number VARCHAR(64))"))
        connection.execute(text("INSERT INTO work_orders VALUES ('OLD-OS001')"))
        monkeypatch.setattr(migration, "op", Operations(MigrationContext.configure(connection)))
        migration.upgrade()
        row = connection.execute(text("SELECT number, actions_taken FROM work_orders")).one()
        assert row == ("OLD-OS001", None)
        migration.downgrade()
        assert [column["name"] for column in inspect(connection).get_columns("work_orders")] == ["number"]
    engine.dispose()
