"""Consulta comum ao fluxo deterministico e a ferramenta generativa do Volt."""
from __future__ import annotations

import re
import unicodedata

from app.core import rbac
from app.modules.assets.repository import AssetRepository
from app.modules.volt.nlu import extract_asset_code
from app.modules.volt.repository import WorkOrderRepository
from app.modules.volt.schemas import VoltReply, VoltStateModel, WorkOrderOut


def is_maintenance_history_query(message: str) -> bool:
    text = "".join(c for c in unicodedata.normalize("NFKD", message.lower())
                   if not unicodedata.combining(c))
    return bool(re.search(r"historico.*(manutenc|ordens|servic|repar)|"
                          r"(ordens? de servico|ultimas? manutenc|manutencoes|reparos realizados)|"
                          r"\bos\b.*(abert|registrad|anterio)", text))


async def maintenance_history_reply(
    message: str, state: VoltStateModel, *, assets: AssetRepository,
    orders: WorkOrderRepository, role: str,
) -> VoltReply:
    """Le somente OS da TAG exata; nao agrega silenciosamente outros mancais."""
    if rbac.rbac_enforced() and not rbac.has_required_role(role, "operator"):
        return VoltReply(message="Consultar histórico de manutenção requer papel operator ou superior.",
                         state=state)
    tag = extract_asset_code(message) or state.asset_tag
    if not tag:
        state.pending_history = True
        return VoltReply(message="De qual ativo você quer consultar o histórico de manutenção? "
                                 "Informe a TAG (por exemplo, MTR-F01).", state=state)
    asset = await assets.get_asset_by_tag(tag)
    if asset is None:
        state.pending_history = True
        return VoltReply(message=f"Não encontrei o ativo {tag}. Confira a TAG para consultar o histórico.",
                         state=state)
    state.asset_tag = asset.tag
    state.asset_name = asset.name
    state.pending_history = False
    # Uma linha extra permite declarar truncamento sem afirmar total inexistente.
    stored = await orders.list_orders(asset.tag, limit=11)
    entries = [WorkOrderOut.model_validate(order) for order in stored[:10]]
    lines = [f"Histórico de manutenção registrado no Predicta — {asset.tag}."]
    if not entries:
        lines.append("Nenhuma ordem de serviço registrada para este ativo. "
                     "Isso não comprova ausência de manutenção fora do sistema.")
    for entry in entries:
        lines.append(f"{entry.number} | abertura: {entry.created_at.isoformat()} | "
                     f"status: {entry.status} | sintoma: {entry.symptom} | "
                     f"hipótese registrada: {entry.fault} | ação registrada: "
                     f"{entry.actions_taken or 'não informada; execução de reparo não comprovada'}")
    if len(stored) > 10:
        lines.append("Exibindo as 10 OS mais recentes; existem registros anteriores.")
    lines.append("Fonte: ordens persistidas no Predicta, somente desta TAG. "
                 "Não inclui histórico externo de CMMS/ERP. Abertura de OS não comprova reparo executado.")
    return VoltReply(message="\n\n".join(lines), state=state, maintenance_history=entries)
