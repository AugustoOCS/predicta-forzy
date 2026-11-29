"""Opt-in small live RAG evaluation. Reads local .env; never exports credentials."""
import argparse
import asyncio
from datetime import datetime, timezone
import hashlib
import json
import logging
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


async def main():
    from app.core.config import Settings, get_settings
    settings = Settings(_env_file=ROOT / ".env")
    if settings.llm_provider != "openai" or not settings.openai_api_key:
        raise SystemExit("OpenAI credential not configured; no request made.")
    # Explicit local file convention even when invoked from another directory.
    import os
    os.environ["OPENAI_API_KEY"] = settings.openai_api_key
    os.environ["LLM_PROVIDER"] = settings.llm_provider
    os.environ["LLM_MODEL"] = settings.llm_model
    os.environ["RAG_VECTOR_BACKEND"] = "memory"
    get_settings.cache_clear()
    from app.modules.rag.service import RagService
    from app.modules.rag.schemas import ChatRequest
    service = RagService()
    cases = [
        ("technical", "Posso misturar graxas de bases incompatíveis? Explique usando as fontes e indique quem deve validar a intervenção.", "MTR-F01", None),
        ("operation_documents", "O que causa desgaste de rolamento? Relacione com o contexto fornecido sem confirmar defeito real.", "MTR-001",
         "DADOS EXCLUSIVAMENTE SIMULADOS PARA TESTE. MTR-001: velocidade RMS 6,9 mm/s, temperatura 55,2 °C. "
         "Classificador demonstrativo: bearing_wear, confiança 0,869; baseline e autoencoder indisponíveis. "
         "Não existem laudo, inspeção ou manutenção confirmada. Não são medições atuais da Forzy."),
        ("insufficient", "Qual a pressão de operação do óleo hidráulico da prensa?", None, None),
    ]
    outputs = []
    for name, question, tag, context in cases:
        started = time.perf_counter()
        response = await service.answer(ChatRequest(message=question, asset_tag=tag), context)
        outputs.append(dict(name=name, question=question, asset_tag=tag, context=context,
                            elapsed_seconds=round(time.perf_counter()-started, 3), output=response.model_dump()))
    report = dict(executed_at=datetime.now(timezone.utc).isoformat(), provider=settings.llm_provider,
                  model=settings.llm_model, environment="Real provider + local production RagService/retrieval; supplied operational context is simulated; no live sensors",
                  api_generation_validated=all(x["output"]["mode"] == "openai" for x in outputs[:2]),
                  results=outputs,
                  retrieval_configuration=dict(top_k=settings.rag_top_k, chunk_size=settings.rag_chunk_size,
                                               overlap=settings.rag_chunk_overlap, min_similarity=settings.rag_min_similarity),
                  prompt_sha256=hashlib.sha256((ROOT/"backend/app/modules/rag/prompts.py").read_bytes()).hexdigest(),
                  service_sha256=hashlib.sha256((ROOT/"backend/app/modules/rag/service.py").read_bytes()).hexdigest(),
                  limitations="Three cases; no population-level hallucination estimate, no field validation; provider billing usage not returned by this client")
    destination = ROOT / "docs/evidence/live_llm_evaluation.json"
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"path": str(destination), "api_generation_validated": report["api_generation_validated"], "cases": len(outputs)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-paid-api", action="store_true", required=True)
    parser.parse_args()
    logging.disable(logging.CRITICAL)
    try:
        asyncio.run(main())
    except Exception as exc:
        # Never print HTTP payloads, environment or exception details with credentials.
        raise SystemExit("Live evaluation failed: " + type(exc).__name__)
