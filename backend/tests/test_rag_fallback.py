"""Provider failures simulated locally; never calls a remote provider."""
import pytest
from app.modules.rag.schemas import ChatRequest
from app.modules.rag.service import RagService


class ProviderStub:
    mode = "openai"

    def __init__(self, behavior):
        self.behavior = behavior

    async def stream(self, *args):
        if self.behavior == "partial":
            yield "Resposta parcial"
        if self.behavior != "empty":
            raise RuntimeError("simulated unavailable provider")
        if False:
            yield ""


@pytest.mark.parametrize("behavior", ["empty", "error", "partial"])
async def test_answer_fallback_reports_effective_mode(behavior):
    service = RagService()
    service._llm = ProviderStub(behavior)
    response = await service.answer(ChatRequest(message="rolamento"), "Leitura indisponível")
    assert response.mode == "offline"
    assert "modo offline" in response.answer
    assert "Resposta parcial" not in response.answer


@pytest.mark.parametrize("behavior", ["empty", "error", "partial"])
async def test_stream_failure_is_not_reported_as_complete_generation(behavior):
    service = RagService()
    service._llm = ProviderStub(behavior)
    events = [event async for event in service.stream(ChatRequest(message="rolamento"), "Sem leitura")]
    done = events[-1][1]
    if behavior == "partial":
        assert done["complete"] is False
        assert "interrompida" in done["answer"]
    else:
        assert done["mode"] == "offline"
        assert done["complete"] is True
        assert "modo offline" in done["answer"]


async def test_no_context_never_calls_configured_provider():
    service = RagService()
    class Forbidden(ProviderStub):
        async def stream(self, *args):
            pytest.fail("Provider called without context")
            yield ""
    service._llm = Forbidden("error")
    result = await service.answer(ChatRequest(message="Qual a pressão de operação do óleo hidráulico da prensa?"), None)
    assert result.mode == "offline"
    assert not result.sources
