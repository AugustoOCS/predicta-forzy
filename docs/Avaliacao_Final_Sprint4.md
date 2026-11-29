# Reavaliação criteriosa — Predicta Sprint 4

Esta é uma avaliação técnica do pacote local revisado, baseada nos dez entregáveis do enunciado. O enunciado não fornece pesos numéricos; foram atribuídos dez pontos a cada item para tornar o julgamento auditável. Não é uma nota oficial do professor nem certificação de prontidão industrial.

## Rubrica

| Entregável | Nota / 10 | Fundamentação e desconto |
|---|---:|---|
| 1. Visão geral | 10 | Problema, usuários, escopo e benefícios esperados claramente separados de ganhos não medidos. |
| 2. Dados | 9 | Fontes, formatos, período, variáveis, unidades, ativos, tratamentos e simulação documentados. Fuso original e proveniência técnica dos resumos ainda não confirmados por fonte primária. |
| 3. Arquitetura | 10 | Diagrama, componentes e contexto ML compartilhado entre RAG/Volt coerentes com o código. Integração API, bancos reais e ingestão OPC-UA demonstrada; escopo de cada ambiente explicitado. |
| 4. Modelos | 9 | Avaliação agora cobre o código e os artefatos efetivamente servidos, com hashes, protocolo, métricas e falhas explícitas. Falta validação com falhas reais e regimes independentes; seeds diferentes preservam a mesma física sintética. |
| 5. RAG | 9 | Preparação, hashing, filtros, período, prompts, fontes e ensaio real documentados. Recuperação exploratória perde uma pergunta com suporte; precisão de citações e robustez generativa precisam de amostra independente maior. |
| 6. Funcionalidades | 10 | Exemplos sobre sensores, falhas, procedimentos, insuficiência e histórico persistido de OS. Ambiguidade, RBAC, ausência de ações e encaminhamento humano descritos e testados. |
| 7. Testes e resultados | 10 | 210 testes aprovados, três cenários, histórico, provedor real e cinco capturas finais. Dois skips Windows explicitados e OCR real validado separadamente na imagem. Escopos e limitações registrados. |
| 8. Instalação | 10 | Imagens finais reconstruídas e homologadas com bancos novos, bootstrap, 17 verificações HTTP, quatro semânticas e hashes de fontes. Backend com 59 versões Linux fixadas; frontend standalone de produção. |
| 9. Limitações e continuidade | 10 | Limitações concretas ligadas a dados, modelos, recuperação, operação e decisões humanas; resultados desfavoráveis preservados. |
| 10. Organização | 10 | PDF, fonte editável, código, evidências, README e manifesto; sumário navegável e validação de hashes do ZIP. Versão local distinguida do remoto. |
| **Total** | **97/100** | **Revisões anteriores: 82/100 e 95/100.** |

## O que mudou de forma verificável

- Corrigido o modo de resposta quando há fallback; streaming parcial passa a declarar interrupção.
- Incluída consulta conversacional de manutenção por TAG, com OS persistidas, datas, status, sintomas e ações registradas; migração0009 e controle de acesso.
- Contexto de modelos compartilhado com o Volt; leituras identificadas como registradas, sem presumir recência.
- Avaliado o próprio `fit_bundle`, os artefatos F01/F02 e o classificador regenerado. A evidência não confunde taxas de sinalização sem rótulos com falsos positivos.
- Executado provedor real com chave privada. A primeira falha de origem/limite foi preservada; prompt corrigido e ensaio repetido, sem tratar repetição como generalização.
- Atualizadas dependências frontend e verificada a auditoria; ampliados testes e evidências visuais.
- Melhorados manual, sumário, rastreabilidade documental e verificação de cada arquivo do ZIP.

## Por que não é 100

As pendências de Docker, OCR e recaptura foram encerradas. Os três pontos restantes decorrem da proveniência/fuso dos dados sem confirmação primária, da ausência de validação dos modelos com falhas reais independentes e da recuperação lexical ainda perder uma pergunta com suporte. O ensaio generativo é pequeno e não permite estimar taxa geral de erro; o corpus não possui proveniência normativa autenticada. ChromaDB opcional permanece não exercitado.

O desempenho dos modelos exige cautela adicional: no teste temporal de serving, baseline teve FPR100% e autoencoder99,226%; no classificador, recall de picos foi35,443%. Esses resultados estão documentados e não foram ocultados. O enunciado pede fidelidade ao estado real, portanto um resultado desfavorável relatado corretamente não zera a documentação; ele impede afirmar diagnóstico industrial confiável.

Não foram descontados pontos apenas porque há dados simulados, porque o projeto não foi enviado ao remoto ou porque RUL não foi validado em campo: o enunciado permite fonte local e exige explicitar esses limites. Os descontos acima se referem à força da evidência e à validação independente ainda limitada, sem transformar requisitos futuros em funcionalidades entregues.

## Evidências para conferir

`docs/evidence/tests.xml`, `tests.txt`, `scenarios.json`, `history_scenario.json`, `serving_evaluation.json`, `retrieval_evaluation.json`, `live_llm_initial.json`, `live_llm_evaluation.json`, `live_volt_evaluation.json`, `frontend-audit.json`, `screenshots/capture-results.json` `stack_validation.json` e `container_ocr.json`. A lista de arquivos e seus SHA256 está em `DELIVERY_MANIFEST.json`.
