# Pendências Sprint 4 - situação após a revisão

Revisão de 19/11/2026, publicada em https://github.com/AugustoOCS/predicta-forzy. O repositório anterior (viniciusadrian1/predicta-forzy) não é mais a referência.

| Item do TXT original | Situação e evidência |
|---|---|
| 1. Credenciais publicadas | Corrigido nesta cópia: README sem IP/senha; exemplos sem segredo fixo; bootstrap local; seed configurável; fallback de login removido. Instalações antigas precisam da rotação descrita em DEPLOY.md. |
| 2. Acesso ao repositório | Confirmado público via metadados GitHub. A versão revisada é entregue no ZIP e no ramo `main` do repositório novo (AugustoOCS/predicta-forzy). |
| 3. README | RM562080, localização real do módulo RAG, instalação e comandos de avaliação corrigidos. Contagem atual nos registros: 210 aprovados, 2 pulados no Windows; OCR real validado na imagem. |
| 4. Capa e equipe | Alinhada ao PDF original e à correção de RM do TXT. Cadastro acadêmico oficial não foi consultado. |
| 5. Qual entrega vale | O enunciado fornecido pede documentação da solução Forzy. Esta entrega segue seus dez itens; não houve contato com o professor. |
| 6. Modo LLM real | RAG validado em ensaio curto com OpenAI real; falha inicial preservada e prompt corrigido. Respostas finais e limitações em live_llm_evaluation.json. Volt executou ciclo externo restrito de busca documental; demais ferramentas não foram testadas com LLM real. |
| 7. Capturas da interface | Cinco capturas refeitas nas imagens finais, com PostgreSQL/TimescaleDB, login real e importação UTC. /chat redireciona para /volt. Sem erros HTTP/JavaScript observados. |
| 8. Ausência de informação | Corrigido: limiar 0,20, sobreposição lexical e resposta explícita sem fontes; cenário da prensa passou. Limiar ainda exige calibração em conjunto maior. |
| 9. Filtro por ativo | Implementado por metadata.json antes de top-k; manual MTR-001 excluído de consultas MTR-F01. Documentos gerais continuam elegíveis. |
| 10. Modelos no contexto | Baseline, anomalia, classificador e RUL na API RAG, com disponibilidade explícita. Volt passa a receber o mesmo construtor de contexto por callback; testes cobrem integração. |
| 11. Treino normal | Treino implícito removido; janela com fuso e confirmação de normalidade exigidas no backend e tela. Atestado humano não é ground truth; artefatos antigos continuam exigindo revisão. |
| 12. Dataset reproduzível | Gerador com seed 42 e origem fixa; SHA256 verificado em duas gerações e salvo na avaliação. Dataset pode ser regenerado. |
| 13. Avaliação versionada | ml/pipelines/avaliar_modelos.py incluído; avaliação temporal com purga e calibração separada; métricas reais em JSON. |
| 14. Comentário classificador | Corrigido para refletir serving demonstrativo MTR-001; artefato regenerado e avaliado com trajetórias completas seeds42/43/44; hashes e limitações em serving_evaluation.json. |

## Limites preservados na documentação

- RAG OpenAI real executado; Volt documental real executado em escopo restrito; ChromaDB não exercitado; imagens Docker finais aprovadas em 17 verificações HTTP e quatro semânticas, com PostgreSQL/TimescaleDB reais, hashes conferidos e sem montagem de fontes.
- Dois testes OCR continuam pulados no Windows. Ensaio separado na imagem final aprovou quatro placas geradas, leitura girada e fallback PSM6 com Tesseract real; não mede acurácia em fotografias industriais.
- Falsos positivos elevados no holdout sintético e dois avisos de convergência do autoencoder registrados.
- Cenários API usam telemetria simulada inclusive para a TAG MTR-F01; capturas usam histórico real antigo, sem deslocar timestamps.
- Consulta histórica por período existe na API RAG; ainda não há seletor de período no Volt.
- Segredos já utilizados em instalações remotas não foram alterados. A revisão corrige o código e fornece instruções de rotação.

## Correções adicionais após a avaliação de 82/100

- Histórico de OS consultável pelo Volt, com TAG, data, status, sintoma e ação registrada; RBAC e migração0009 testados.
- Fallback informa modo efetivo offline; streaming parcial declara interrupção. Sete regressões locais.
- Avaliação dos próprios modelos de serving e dos artefatos entregues; falhas de generalização registradas sem esconder FPR elevado.
- Dez consultas de recuperação:5/6 com documento/conteúdo esperado;4/4 sem suporte abstiveram. Limitação lexical mantida explícita.
- Compose executa bootstrap automático; URL de túnel temporário removida dos valores padrão.
- PDF com sumário paginado/clicável e fontes portáveis. ZIP verifica SHA256 de todos os arquivos do manifesto.

## Entrega

PDF em output/pdf, fonte editável em docs/Documentacao_Final_Sprint4.md, código atualizado e registros em docs/evidence. O ZIP e o ramo `main` do repositório AugustoOCS/predicta-forzy têm o mesmo conteúdo.
