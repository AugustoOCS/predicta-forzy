# Homologação das imagens Docker finais

Resultado: 17 verificações HTTP e quatro semânticas aprovadas; backend e frontend executados nas imagens finais, sem API no host nem montagem de fontes. Cinco rotas passaram no navegador, com login real e sem erros registrados. `stack_validation.json` registra digests, versões, hashes, respostas e contagens; `container_ocr.json` identifica a mesma imagem backend.

PostgreSQL 16.13 e TimescaleDB 2.27.0 passaram no readiness. Volumes novos receberam migrações até `0009_work_order_actions`, quatro ativos, cinco usuários e 43.098 amostras históricas. Seed e importação repetidos foram idempotentes; duas hypertables foram verificadas. A ingestão OPC-UA usa o simulador e permanece identificada como simulação. A classificação de MTR-001 retornou disponível e simulada; MTR-F01 permaneceu indisponível por telemetria antiga. Não se confunde disponibilidade do artefato com validade de uma predição.

Autenticação, RBAC, rejeição de treino sem atestado de normalidade, recuperação com fontes e abstenção sem suporte foram exercitados. O JSON confirma hashes de todos os arquivos Python da aplicação, bootstrap, pyproject e lockfile. Backend passou por pip check, com 59 versões Linux Python 3.11 fixadas. Frontend usa Next.js standalone, estágio final separado e usuário não root. As imagens base ainda usam tags; os digests registrados identificam a execução, sem garantir identidade binária de builds futuros.

## Reprodução

Execute a partir da raiz, com Docker disponível, ambiente Python e dependências frontend instaladas (`npm ci` em frontend). A captura usa Microsoft Edge/Playwright.

```powershell
.venv/Scripts/python.exe tools/validate_stack_prepare.py --fresh-storage
docker compose --parallel 1 -f tmp/stack-validation/compose.json -p predicta-validation up -d --build backend frontend
.venv/Scripts/python.exe tools/capture_container_evidence.py
.venv/Scripts/python.exe tools/validate_stack_smoke.py
.venv/Scripts/python.exe tools/evaluate_container_ocr.py
```

O preparador gera segredos privados em tmp, esvazia chaves LLM, configura portas loopback exclusivas e cria nomes únicos de volumes sem apagar bancos anteriores. Aguarde o frontend responder antes da captura. A URL pública da API é incorporada no build do frontend. Os scripts retornam erro quando as condições de aprovação falham.

## Escopo e histórico

As imagens corrompidas durante falta de espaço foram reconstruídas. A validação anterior com API no host permanece em `stack_validation_host_previous.json`, como histórico; não é a evidência de aprovação atual. A homologação final usa código com normalização UTC explícita. `HISTORY_SOURCE_TIMEZONE=America/Sao_Paulo` é uma hipótese configurável, ainda sem confirmação independente da origem. Datas antigas não foram deslocadas para parecer atuais.

O RAG desta stack é offline, sem cobrança externa; os ensaios anteriores de OpenAI estão registrados separadamente. ChromaDB opcional não foi exercitado. O teste valida funcionamento técnico local da distribuição, não precisão industrial, capacidade sob carga ou segurança de uma implantação pública.
