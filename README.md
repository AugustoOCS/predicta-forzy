# Predicta

Plataforma de **Digital Twin** para monitoramento em tempo real e manutenção
preditiva de motores elétricos industriais (220 V trifásicos). Desenvolvida para o
**Challenge FIAP × Forzy (Promon)** pelo grupo **Predicta**.

**Entrega Sprint 4:** [documentação final](docs/Documentacao_Final_Sprint4.md),
[evidências reproduzíveis](docs/evidence/) e PDF em `output/pdf/`.

## Equipe

| Integrante | RM |
|---|---|
| Augusto Oliveira Codo de Sousa | RM562080 |
| Felipe de Oliveira Cabral | RM561720 |
| Gabriel Tonelli Avelino Dos Santos | RM564705 |
| Sofia Bueris Netto de Souza | RM565818 |
| Vinícius Adrian Siqueira de Oliveira | RM564962 |

---

## O problema

A manutenção de ativos industriais costuma ser **corretiva** ou baseada em
calendário fixo. Isso gera paradas não planejadas, custo elevado de estoque de
peças e risco de falhas catastróficas. A Forzy precisa de uma solução que:

- capture dados dos motores em tempo real (tensão, corrente, temperatura,
  rotação e vibração);
- detecte desvios de comportamento **antes** da falha;
- estime o tempo restante de vida útil (RUL) dos componentes;
- ofereça apoio à decisão para a equipe de manutenção.

## A solução

Um **gêmeo digital** que integra IoT, IA e uma interface web navegável a partir
da planta baixa do ativo:

| Capacidade | Como |
|---|---|
| Aquisição de dados | Servidor/simulador OPC-UA → cliente assíncrono → TimescaleDB |
| Visualização | Next.js 15.5.29 — planta interativa, dashboards em tempo real |
| Cadastro de ativos | CRUD + OCR da placa de identificação |
| Detecção de anomalias | ML (Isolation Forest + autoencoder MLP sobre janelas de vibração) |
| Manutenção preditiva | RUL por tendência de vibração até o limite do motor, com teto na inspeção do fabricante |
| Troubleshooting | Chat com LLM + RAG sobre manuais técnicos |
| Governança | RBAC, auditoria, classificação de dados |

## Arquitetura

```mermaid
flowchart TD
    subgraph Apresentacao["Camada de Apresentacao"]
        FE["Next.js 15.5.29 + Tailwind + shadcn/ui<br/>Planta interativa - Dashboards - Chat"]
    end
    subgraph Aplicacao["Camada de Aplicacao"]
        API["FastAPI (BFF / API Gateway)<br/>auth - assets - telemetry - vision - ml - rag - governance"]
    end
    subgraph Dados["Persistencia"]
        PG[("PostgreSQL<br/>catalogo")]
        TS[("TimescaleDB<br/>series temporais")]
        CH[("ChromaDB<br/>embeddings RAG")]
    end
    subgraph Edge["Camada de Edge / IoT"]
        OPC["Simulador OPC-UA<br/>motor MTR-001"]
    end

    FE <-->|REST + SSE| API
    API --> PG
    API --> TS
    API --> CH
    OPC -->|OPC-UA subscription| API
```

Detalhes em [`docs/architecture.md`](docs/architecture.md) e nos
[ADRs](docs/adr/).

## Quickstart

Pré-requisitos: **Docker**, **Docker Compose v2** e **Python 3.11+**.

```bash
# 1. Entrar no diretorio do projeto
cd predicta-forzy

# 2. Criar o arquivo de ambiente
python tools/bootstrap_env.py

# 3. Subir toda a stack
docker compose up -d --build

# 4. Aguardar os healthchecks (~1-2 min)
docker compose ps

# 5. Aplicar as migrations e o seed inicial
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.scripts.seed

# 6. Importar o historico real da bancada (MTR-F01 / MTR-F02).
#    Sem este passo os dois mancais sobem cadastrados e sem leitura nenhuma.
#    E idempotente: rodar de novo nao duplica dado.
docker compose exec backend python -m app.scripts.import_history data/history_forzy_iolink.csv

# 7. Acessar:
#    Frontend ......... http://localhost:3001
#    API (Swagger) .... http://localhost:8000/docs
#    OPC-UA ........... opc.tcp://localhost:4840/forzy/server/
```

Faça login com `admin` e a senha `SEED_ADMIN_PASSWORD` do `.env` local.
O bootstrap gera segredos individuais e não sobrescreve arquivos existentes.
Após ~1 minuto, a tela
`http://localhost:3001/asset/MTR-001` exibe o gráfico de temperatura em tempo
real. O conjunto motor-bomba da Forzy fica em `/asset/MTR-F00`, com os dois
mancais lado a lado. O assistente de manutenção (Volt) fica em `/volt` e também
como widget flutuante em qualquer tela.

## Estrutura

```
backend/    API FastAPI (auth, assets, telemetry, vision, ml, rag, governance)
frontend/   Aplicacao Next.js 15.5.29
edge/       Simulador OPC-UA + geradores de dados
ml/         Notebooks, pipelines e modelos
rag/        Documentos e dados locais do corpus
backend/app/modules/rag/  Codigo de ingestao e recuperacao para o chat
docs/       Arquitetura, ADRs, governanca, relatorios de sprint
assets/     Plantas, modelos 3D e amostras de placas
```

## Roadmap

| Sprint | Entrega | Status |
|---|---|---|
| 1 | Fundamentos: simulador, telemetria, cadastro, base de dados | concluída |
| 2 | Planta interativa, OCR de placas, telemetria completa | concluída |
| 3 | ML: baseline, anomalia, RUL e alertas | concluída |
| 4 | RAG conversacional, governança e deploy | concluída |

## Stack

Next.js 15.5.29 · FastAPI · PostgreSQL 16 · TimescaleDB · ChromaDB · `asyncua` ·
scikit-learn · LLM configurável (OpenAI ou Anthropic) · Docker Compose · Kubernetes.

## Documentação

- [`docs/architecture.md`](docs/architecture.md) — visão C4 da arquitetura
- [`docs/adr/`](docs/adr/) — decisões arquiteturais (ADRs)
- [`docs/sprints/`](docs/sprints/) — relatórios executivos por sprint
- [`docs/governance/`](docs/governance/) — classificação de dados e controle de acesso (RBAC)
- [`docs/demo-scenario.md`](docs/demo-scenario.md) — roteiro de demonstração ponta a ponta
- [`docs/video-script.md`](docs/video-script.md) — roteiro do vídeo de demonstração
- [`deploy/`](deploy/) — artefatos de implantação (Docker Compose de produção e Kubernetes)

## Licença

Projeto acadêmico desenvolvido para o Challenge FIAP × Forzy/Promon.

## Reprodução da entrega Sprint 4

O PDF e o Markdown descrevem esta cópia revisada. O repositório oficial da entrega é https://github.com/AugustoOCS/predicta-forzy.

```bash
python edge/data_generator/generate_dataset.py --seed 42 --start 2025-01-01T00:00:00+00:00
python ml/pipelines/avaliar_modelos.py
cd backend
python -m pytest tests ../ml/tests --junitxml=../docs/evidence/tests.xml
python -m pytest tests/test_sprint4_evidence.py -o addopts=
```

Para exportar as respostas completas dos três cenários, defina `SPRINT4_EVIDENCE=1` antes do último comando (PowerShell: `$env:SPRINT4_EVIDENCE='1'`). Os testes usam bancos SQLite em memória e leituras explicitamente simuladas. Métricas e limitações: [avaliação dos modelos](docs/evidence/ML_EVALUATION.md).

O treino pela tela Modelos exige ativo, início/fim e confirmação de operação normal. A API recebe `asset_tag`, `normal_start`, `normal_end` com fuso e `confirmed_normal: true`; predição sem artefato não provoca treino automático.

A API RAG aceita `asset_tag` e, opcionalmente, `start`/`end` com fuso para resumo histórico. O período ainda não é selecionável pela interface Volt. Metadados em `RAG_DOCUMENTS_DIR/metadata.json` mapeiam IDs de documentos para `asset_tags`; ausência de tags significa documento geral. O manual específico do MTR-001 não é recuperado para MTR-F01. `RAG_MIN_SIMILARITY=0.20` é uma heurística inicial, não uma garantia de relevância.

Para regenerar o PDF, instale `tools/requirements-docs.txt` e execute `python tools/build_delivery.py`. O script usa Arial quando disponível e fontes DejaVu do Matplotlib nos demais sistemas.

A revisão final executou **210 testes aprovados e 2 pulados** no Windows; OCR real aprovado separadamente na imagem Docker com Tesseract 5.5.0, com 76% de cobertura backend. O histórico de OS é consultável pelo Volt com papel operator ou superior e migração0009; ações não registradas nunca são inferidas como reparos.

Evidências adicionais:

- [Modelos efetivamente servidos](docs/evidence/serving_evaluation.md): protocolo, hashes, resultados e falhas de generalização.
- [Recuperação documental](docs/evidence/RETRIEVAL_EVALUATION.md):10 perguntas, incluindo um falso negativo documentado.
- [LLM real](docs/evidence/LIVE_LLM_EVALUATION.md): integração OpenAI, primeira falha preservada e repetição após correção do prompt.
- [Homologação das imagens Docker com bancos reais](docs/evidence/stack_validation.md): escopo realmente exercitado e limitações observadas.

O arquivo `.env` permanece privado. Testes comuns apagam credenciais de provedores do ambiente de teste; o ensaio externo exige explicitamente `python tools/evaluate_live_llm.py --allow-paid-api` e pode gerar cobrança. Para verificar o ZIP sem extrair ou ter Git, use `python tools/package_delivery.py --verify caminho/do/Predicta_Entrega_Final_Sprint4.zip`.

CSV sem fuso usa `HISTORY_SOURCE_TIMEZONE=America/Sao_Paulo` como hipótese configurável; a importação normaliza UTC independentemente do computador. Confirmar a hipótese com a origem antes de correlacionar eventos.

A homologação final aprovou 17 verificações HTTP, quatro semânticas e cinco rotas no navegador. Backend com dependências Linux fixadas em `backend/requirements.lock`; frontend Next.js standalone de produção. `NEXT_PUBLIC_API_URL` é incorporada durante o build: alterá-la exige reconstruir a imagem. Procedimento e limites em `docs/evidence/stack_validation.md`.
