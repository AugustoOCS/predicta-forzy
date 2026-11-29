# Histórico de manutenção conversacional — evidência Sprint 4

O Volt consulta as ordens persistidas no catálogo por TAG exata. O fluxo determinístico reconhece perguntas de histórico antes de chamar o LLM; sem TAG, pede identificação e preserva essa intenção no turno seguinte. A ferramenta generativa `historico_manutencao` usa o mesmo serviço e os mesmos guardrails. Não consulta CMMS/ERP externo, não agrega silenciosamente mancais e não confunde criação da OS com reparo concluído.

A resposta contém número, timestamp de abertura, status, sintoma, hipótese e `actions_taken` quando registrado. Registros antigos têm ação nula e são apresentados como ação não informada, sem execução de reparo comprovada. Novas OS abertas pelo Volt registram somente a abertura para avaliação humana. A migração `0009_work_order_actions` adiciona a coluna opcional sem preencher ações retrospectivamente; executar `alembic upgrade head` antes de usar a versão atual.

A leitura requer operator/engineer/admin, em acordo com o endpoint existente de OS. Sem autenticação, o endpoint do Volt retorna401; viewer recebe recusa sem registros. A ferramenta verifica papel do servidor, não um papel fornecido pelo usuário/LLM. Exibe até10 ordens mais recentes e avisa se houver outras. A ausência de OS no Predicta não comprova ausência de manutenção fora do sistema.

## Cenário persistido

Arquivo: `history_scenario.json`. Entrada: **Qual o histórico de manutenção do MTR-H01?** Uma OS de teste é criada via repositório e gravada em SQLite antes da consulta HTTP ASGI. Há uma segunda OS de outro ativo para conferir isolamento. Esperado e obtido: somente `MTR-H01-OS001`, aberta em19/11/2026 às12h30, sintoma vibração e ação registrada de inspeção/encaminhamento. São dados **SIMULADOS de teste**, não registros de intervenção real da Forzy. O JSON preserva entrada, esperado, resposta integral, timestamp de execução e análise.

## Integração com contexto operacional

O router Volt injeta um callback para `_build_asset_context` dos endpoints RAG, usando as sessões da requisição. A consulta documental determinística acrescenta o contexto compartilhado por ponto de medição, incluindo baseline, anomalia, classificador, RUL e timestamps disponíveis. A ferramenta generativa `dados_do_ativo` usa esse mesmo callback quando invocada pelo router. Teste de integração confirma que as seções ML chegam ao contexto entregue ao RAG. O teste intercepta a geração; não valida LLM remoto.

A dependência callback do router Volt ao helper do router RAG é intencional e provisória: extrair futuramente um serviço de contexto compartilhado elimina esse acoplamento sem mudar o contrato.

## Reprodução e limites

A partir de `backend/`, no PowerShell:

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:HISTORY_EVIDENCE_PATH=(Join-Path (Resolve-Path '..') 'docs/evidence/history_scenario.json')
..\.venv\Scripts\python.exe -m pytest -o addopts= tests/test_volt_history.py tests/test_volt.py tests/test_volt_agent.py -q
```

A suíte cobre persistência real SQLite, filtro por ativo, pedido de TAG em dois turnos, inexistência de ativo/OS, anonimato/viewer, ferramenta generativa roteirizada, ação ausente, contexto compartilhado e migração upgrade/downgrade preservando registro antigo. A ferramenta generativa usa LLM mock; isso prova transporte e execução da ferramenta, não capacidade de escolha ou redação de um provedor real. PostgreSQL, notificações, CMMS e LLM externos não foram chamados. Timestamps SQLite podem perder o offset, portanto a evidência não atesta comportamento de timezone do PostgreSQL.

Resultado final desta rodada: **40 testes passaram em27,46s**. Uma tentativa anterior falhou antes da coleta por memória/paginação do Windows ao importar SciPy; a repetição com threads numéricas limitadas concluiu sem falhas.
