# Sprint 4 - Documentação final e validação

Esta revisão consolida a solução Forzy e corrige as pendências levantadas na documentação anterior.
O documento principal é [Documentacao_Final_Sprint4.md](../Documentacao_Final_Sprint4.md).
O PDF é gerado em `output/pdf/Predicta_Documentacao_Final_Sprint4.pdf`.

## Entregas revisadas

- RAG com limiar mínimo configurável (0,20), confirmação de sobreposição lexical e filtro por aplicabilidade do documento ao ativo, antes de selecionar top-k.
- Abstenção explícita quando nenhuma fonte passa pelo filtro; modo extrativo continua disponível sem chave.
- API do chat com intervalo `start`/`end` e resumo das leituras do período, separado de previsões atuais.
- Contexto da API RAG inclui horários de coleta, baseline, autoencoder, classificador e RUL; o frontend usa o assistente unificado Volt (`/chat` redireciona para `/volt`).
- Treino por ativo exige intervalo explicitamente confirmado normal; predição não treina automaticamente sobre degradação recente.
- Dataset sintético com origem temporal fixa e seed 42; avaliação temporal com purga e calibração separada, com falsos positivos elevados declarados.
- Instalação sem senhas fixas: bootstrap de segredos locais, seed por ambiente e autenticação por usuário persistido/ativo.

## Evidências e limites

Consulte `docs/evidence/tests.xml`, `tests.txt`, `scenarios.json` e `model_evaluation.json`.
Esses registros substituem as antigas alegações de “60 testes”, métricas exclusivamente in-sample e validação genérica do LLM.
OpenAI e Anthropic são suportados no código; chamadas reais a provedores e function calling com um modelo externo não foram validados nesta revisão.
Os testes de contrato com respostas simuladas não equivalem a validação de um serviço externo.

Os artefatos Docker/Kubernetes foram revisados, mas esta revisão não é evidência de implantação da stack completa.
Nenhuma alteração local foi publicada no repositório remoto.
