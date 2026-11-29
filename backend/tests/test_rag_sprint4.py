from app.infra.vector_store.embeddings import HashingEmbedder
from app.infra.vector_store.store import InMemoryVectorStore
from app.modules.rag.knowledge_base import Document, load_documents
from app.modules.rag.retriever import Retriever


def test_out_of_domain_has_no_sources():
    retriever = Retriever(HashingEmbedder(), InMemoryVectorStore())
    retriever.index(load_documents(), 800, 150)
    assert retriever.search("Qual a pressão de operação do óleo hidráulico da prensa?") == []


def test_asset_filter_before_top_k():
    retriever = Retriever(HashingEmbedder(), InMemoryVectorStore())
    retriever.index([
        Document("a", "Manual A", "vibracao rolamento motor", "test", asset_tags=("MTR-A",)),
        Document("b", "Manual B", "vibracao rolamento motor", "test", asset_tags=("MTR-B",)),
        Document("g", "Geral", "vibracao rolamento inspecao", "test"),
    ], 800, 150)
    hits = retriever.search("vibracao rolamento motor", top_k=2, asset_tag="MTR-B")
    assert {h.document_id for h in hits} == {"b", "g"}


async def test_unknown_question_abstains_even_with_llm(client, monkeypatch):
    from app.modules.rag.service import rag_service
    async def forbidden(*args, **kwargs):
        raise AssertionError("Sem contexto, não deve consultar LLM")
        yield ""
    monkeypatch.setattr(rag_service._llm, "stream", forbidden)
    response = await client.post("/api/v1/rag/chat", json={
        "message": "Qual a pressão de operação do óleo hidráulico da prensa?"})
    body = response.json()
    assert body["sources"] == []
    assert "informação suficiente" in body["answer"]


async def test_period_requires_order_and_timezone(client):
    for fields in [
        {"start": "2026-01-01T00:00:00Z"},
        {"start": "2026-02-01T00:00:00Z", "end": "2026-01-01T00:00:00Z"},
        {"start": "2026-01-01T00:00:00", "end": "2026-02-01T00:00:00"},
    ]:
        response = await client.post("/api/v1/rag/chat", json={"message": "vibracao", **fields})
        assert response.status_code == 422


async def test_period_does_not_mix_current_predictions(client):
    response = await client.post("/api/v1/rag/chat", json={
        "message": "vibracao", "asset_tag": "MTR-F01",
        "start": "2020-01-01T00:00:00Z", "end": "2020-01-02T00:00:00Z"})
    body = response.json()
    assert "Sem leituras no período" in body["answer"]
    assert "RUL estimado" not in body["answer"]


async def test_period_filters_asset_and_time(client, timeseries_sessionmaker):
    from datetime import UTC, datetime
    from sqlalchemy import insert
    from app.infra.db.timescale import telemetry_processed
    async with timeseries_sessionmaker() as session:
        await session.execute(insert(telemetry_processed), [
            dict(time=datetime(2020, 1, day, tzinfo=UTC), asset_tag=tag,
                 variable="Temperatura", value=value, unit="C", quality=0)
            for day, tag, value in [(1, "MTR-F01", 35), (3, "MTR-F01", 99), (1, "MTR-F02", 88)]
        ])
        await session.commit()
    response = await client.post("/api/v1/rag/chat", json={
        "message": "temperatura", "asset_tag": "MTR-F01",
        "start": "2020-01-01T00:00:00Z", "end": "2020-01-02T00:00:00Z"})
    assert "n=1, mínimo=35.0000, máximo=35.0000" in response.json()["answer"]


def test_external_document_metadata(tmp_path):
    import json
    (tmp_path / "especial.md").write_text("# Manual\nVibração do ativo B", encoding="utf-8")
    (tmp_path / "metadata.json").write_text(json.dumps({"especial": {"asset_tags": ["MTR-B"]}}))
    documents = load_documents(str(tmp_path))
    assert next(d for d in documents if d.id == "especial").asset_tags == ("MTR-B",)


async def test_stream_unknown_question_no_sources(client):
    response = await client.post("/api/v1/rag/chat/stream", json={
        "message": "Qual a pressão de operação do óleo hidráulico da prensa?"})
    assert response.status_code == 200
    assert '"sources": []' in response.text
    assert "informação suficiente" in response.text
