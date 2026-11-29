# Documentação Final da Solução — Sprint 4

**Predicta · Challenge FIAP × Forzy/Promon · Generative IA & Advanced Nets**  
**Data da consolidação:** 19 de novembro de 2026. **Escopo:** código-fonte atualizado no pacote local de entrega, evidências reproduzíveis e limites de validação.

| Integrante | Registro acadêmico |
|---|---|
| Augusto Oliveira Codo de Sousa | RM562080 |
| Felipe de Oliveira Cabral | RM561720 |
| Gabriel Tonelli Avelino Dos Santos | RM564705 |
| Sofia Bueris Netto de Souza | RM565818 |
| Vinícius Adrian Siqueira de Oliveira | RM564962 |

## 1. Visão geral da solução

A manutenção de equipamentos industriais precisa reunir informações normalmente dispersas: leituras dos sensores, identificação do equipamento, limites de operação, resultados analíticos e orientações de manutenção. Uma temperatura elevada isolada não explica a causa da ocorrência; uma resposta genérica de inteligência artificial também não substitui a interpretação das condições do ativo. O Predicta organiza essas informações em uma plataforma de gêmeo digital para apoiar a investigação técnica da Forzy.

O público-alvo inclui técnicos de operação, gestores de planta, engenheiros de manutenção e responsáveis pela auditoria. Os benefícios esperados são reduzir o tempo de busca por informação, tornar desvios mais visíveis e registrar decisões com maior rastreabilidade. Não foram medidos redução de indisponibilidade, economia financeira ou aumento de vida útil; esses benefícios são hipóteses para uma futura avaliação operacional.

O escopo entregue inclui cadastro e hierarquia de ativos, navegação pela planta, séries de telemetria, alertas, extração de campos de placas por OCR, modelos de baseline e anomalia, classificador demonstrativo de falhas, estimativa de prazo de inspeção por tendência, assistência conversacional e controles de acesso. O assistente combina documentos recuperados com informações operacionais disponíveis. A intervenção permanece sob responsabilidade humana.

Há três identidades fundamentais: `MTR-001` é o motor de demonstração; `MTR-F00` é o conjunto motor-bomba da bancada Forzy; `MTR-F01` e `MTR-F02` são os dois mancais, respectivamente lado bomba e lado motor, vinculados ao conjunto. Eles não representam dois motores independentes. Essa distinção orienta o cadastro, a visualização e a interpretação dos sensores.

A entrega distingue implementação, validação e continuidade. Existem adaptadores e arquivos de implantação para serviços externos, mas sua presença no código não comprova operação integrada. Os testes automatizados e cenários desta documentação usam um ambiente local controlado. As seções seguintes explicitam quais resultados vêm de dados reais históricos, de simulação ou de artefatos anteriores.

## 2. Documentação dos dados

O histórico real está em `backend/data/history_forzy_iolink.csv`, exportado da bancada Forzy. O arquivo usa separador ponto e vírgula, três linhas de cabeçalho e colunas de timestamp, arrays de bytes IO-Link e grandezas já decodificadas. A leitura direta do arquivo identificou **7.183 registros**, com **7.176 timestamps distintos**, de **19/05/2026 11:46:10.921 até 19/05/2026 15:43:14.082**. São sete repetições de timestamp, não necessariamente sete linhas integralmente idênticas. O arquivo não informa fuso horário; não se deve apresentar esse intervalo como UTC confirmado. O importador agora exige interpretação determinística por `HISTORY_SOURCE_TIMEZONE`, com padrão `America/Sao_Paulo` como hipótese explícita e ajustável. Timestamps com offset próprio são preservados; todos são normalizados para UTC. Isso elimina dependência do fuso do computador, sem confirmar o fuso real da aquisição.

A mediana dos intervalos consecutivos é 0,5945 segundo, mas a amostragem é irregular. Não é correto tratar a série como uma sequência perfeitamente uniforme apenas por essa mediana. Há diferenças de ritmo e lacunas que influenciam janelas, tendências e representatividade temporal. As estatísticas abaixo foram calculadas sobre todas as linhas numéricas do arquivo, antes de deduplicação ou reamostragem.

| Ativo e variável | Unidade | Mínimo | Máximo | Média |
|---|---|---:|---:|---:|
| MTR-F01: velocidade RMS | mm/s | 0,03 | 7,46 | 2,5002 |
| MTR-F01: aceleração RMS | g | 0,00 | 0,58 | 0,1866 |
| MTR-F01: temperatura | °C | 27,00 | 46,00 | 31,9357 |
| MTR-F02: velocidade RMS | mm/s | 0,03 | 7,73 | 2,6189 |
| MTR-F02: aceleração RMS | g | 0,00 | 0,60 | 0,1897 |
| MTR-F02: temperatura | °C | 33,00 | 47,00 | 37,3961 |

O importador `app.scripts.import_history` ignora os cabeçalhos, interpreta o timestamp ISO, converte valores decimais, arredonda a quatro casas e transforma cada linha em até seis observações no formato longo: horário, ativo, variável, valor, unidade e qualidade. A qualidade zero é atribuída pelo importador; não equivale a uma certificação independente da qualidade do sensor. Valores ou timestamps inválidos podem ser descartados. A guarda de reimportação verifica dados já presentes para os ativos, sem constituir um mecanismo completo de atualização incremental por arquivo.

As três variáveis reais não incluem corrente, tensão nem rotação. Esses sinais existem no escopo geral da plataforma e no simulador, mas não podem ser inferidos como medições da exportação IO-Link. Não há no CSV rótulo de falha, confirmação de causa-raiz, laudo de intervenção ou sequência completa até uma falha terminal. Por isso, não é possível calcular recall de defeitos reais ou validar vida útil remanescente com esse histórico.

Separadamente, `edge/data_generator/generate_dataset.py` produz **129.600 leituras sintéticas**, de 01/01/2025 a 31/03/2025, com seed 42 e um único motor. O conjunto inclui estados normal, sobrecarga, desbalanceamento, picos e desgaste de rolamento. Esses rótulos são definidos pelo gerador. A avaliação temporal registra o SHA256 `20d54df8fe8e502f2db62e6bb718fbb823baae22352466b6e79bdd5ff23e395e`; duas gerações produziram o mesmo conteúdo.

A base documental empacotada contém sete arquivos Markdown sobre motor, vibração, falhas, lubrificação e manutenção. Arquivos externos Markdown, texto e PDF com texto extraível podem complementar o corpus. Manuais comerciais não devem ser redistribuídos sem autorização; a reprodução básica usa o corpus disponível no código. Ordens de serviço e feedback registrados pela aplicação são dados operacionais próprios, não um histórico completo importado do sistema de manutenção da Forzy.

![Histórico real Forzy, sem reescrever datas; origem sem fuso explícito.](evidence/real_history.png)

## 3. Arquitetura da solução

![Componentes implementados e fluxo lógico; API conectada a PostgreSQL/TimescaleDB reais, com imagens Docker de produção homologadas.](evidence/architecture.png)

O backend FastAPI organiza módulos de domínio em `backend/app/modules/`. Os repositórios separam consultas de persistência das regras de serviço. PostgreSQL mantém entidades transacionais; TimescaleDB organiza telemetria. SQLAlchemy e Alembic dão suporte à persistência e às migrações. O cliente OPC-UA recebe dados do simulador; também há importação de arquivo e integração HTTP opcional com sensores externos.

O frontend Next.js 15.5.29 oferece navegação pela planta, páginas de ativo, modelos e assistente. As requisições REST chegam à API; o RAG também oferece Server-Sent Events para fontes e tokens. O índice vetorial pode ser mantido em memória ou usar o adaptador ChromaDB. Redis e serviços auxiliares aparecem na composição de infraestrutura, sem que isso implique que todas as capacidades de cache ou mensageria tenham sido validadas nesta rodada.

A integração com IA acontece por serviços internos. Para uma consulta atual, o backend obtém últimas leituras, alertas, baseline, autoencoder, classificador e RUL, disponibilizando resultados e indisponibilidades ao contexto. Para uma consulta histórica por intervalo, calcula um resumo das leituras daquele período e exclui previsões atuais, evitando apresentá-las como diagnóstico retrospectivo.

A API e os processos de ingestão compartilham o processo de aplicação em parte do MVP. Por isso, o manifesto Kubernetes mantém uma réplica do backend: replicá-lo indiscriminadamente poderia duplicar tarefas de aquisição e alertas. Escalar exige separar trabalhadores ou implementar coordenação. Compose e Kubernetes são caminhos de implantação fornecidos; a avaliação local não comprova disponibilidade, recuperação de desastre ou desempenho desses ambientes.

## 4. Documentação dos modelos de inteligência artificial

O baseline utiliza **Isolation Forest**, apropriado como referência não supervisionada para desvio do padrão operacional. O autoencoder é implementado com **MLPRegressor**, treinado para reconstruir janelas de vibração; erro elevado indica comportamento diferente do aprendido. Esses detectores não identificam automaticamente causa-raiz. O classificador de falhas utiliza **Random Forest** sobre dados sintéticos rotulados e características de vibração e temperatura, incluindo estatísticas móveis. Seu uso é restrito ao motor demonstrativo `MTR-001`.

Há duas famílias que devem ser distinguidas. Os pipelines offline usam uma matriz de 20 características, com valores dos sensores, médias, dispersões, variação e componente espectral, além de um autoencoder com janela de 32 leituras. O serving usa os sensores disponíveis por ativo e autoencoder com janela de 16 leituras. Modelos, calibrações e distribuições são diferentes; métricas do pipeline offline não podem ser atribuídas automaticamente ao modelo carregado pela API.

| Configuração | Pipeline offline avaliado | Serving por ativo |
|---|---|---|
| Isolation Forest | 200 árvores, contaminação 0,03, seed 42 | 60 árvores, contaminação 0,03, seed 42 |
| Autoencoder MLP | Camadas 16/6/16, janela 32, até 600 iterações | Camadas 8/4/8, janela 16, até 200 iterações |
| Limiar do autoencoder | P99 do erro na calibração normal separada | P99 do erro nas janelas de treino |
| Classificador | Random Forest com 80 árvores, profundidade 16, balanceamento por classe e seed 42 | Artefato entregue, disponível apenas para MTR-001 |
| RUL | Tendência linear de vibração | Extrapolação até limiar do ativo; teto de inspeção 180 dias |

| Variável no CSV sintético | Unidade | Nome canônico na aplicação |
|---|---|---|
| voltage_v | V | Tensao |
| current_a | A | Corrente |
| temperature_c | °C | Temperatura |
| rotation_rpm | rpm | Rotacao |
| vibration_velocity_rms | mm/s | Vibracao_Velocidade_RMS |
| vibration_acceleration_rms | g | Vibracao_Aceleracao_RMS |

Para cada um dos seis sensores, o pipeline offline calcula valor instantâneo, média e desvio em janela de 15; acrescenta variação da velocidade de vibração e razão espectral em janela de 64. O classificador usa dez atributos: três grandezas de vibração/temperatura com média e desvio em janela de 15, mais variação da velocidade. O valor agregado de velocidade RMS não é uma forma de onda bruta de alta frequência.

A nova avaliação de `ml/pipelines/avaliar_modelos.py` usa ordem cronológica: 50% treino, 15% calibração e 35% teste, com purga de 64 registros entre partições. As características e janelas são construídas separadamente em cada partição. A seleção de condições normais preserva primeiro a continuidade temporal, evitando concatenar artificialmente trechos separados por falhas. Somente o treino é amostrado, limitado a 20 mil exemplos; o teste é completo. O limiar do autoencoder é o percentil 99 das janelas normais da calibração, sem uso dos dados de teste.

| Avaliação temporal offline | Precisão | Recall | F1 | ROC AUC | FPR normal |
|---|---:|---:|---:|---:|---:|
| Isolation Forest | 0,7458 | 0,4943 | 0,5946 | 0,6017 | 0,3950 |
| Autoencoder, janela 32 | 0,7960 | 0,9958 | 0,8848 | 0,9896 | 0,6500 |

O baseline teve 45.232 exemplos de teste e o autoencoder 45.265 janelas. O alto recall do autoencoder vem acompanhado de **65% de falsos positivos nos exemplos normais**, incompatível com uma conclusão de prontidão operacional. A discriminação medida por AUC não corrige um limiar inadequado. O desgaste sintético cresce antes da classe explícita de falha, e os rótulos do gerador podem não corresponder à separação física entre saudável e degradado.

Não há classe desbalanceamento no teste temporal final: seu suporte é zero e o recall é nulo, não zero por erro do modelo. Para o autoencoder, a classe-alvo de anomalia considera qualquer leitura não normal na janela, enquanto o relatório por classe usa o rótulo da última leitura. Janelas sobrepostas são correlacionadas. Esses detalhes impedem interpretar cada linha como ensaio independente.

O classificador foi refeito com trajetórias sintéticas completas: seed 42 para treino, 43 para calibração e 44 para teste. A aprovação do candidato usou somente macro-F1 de calibração, com critério previamente fixado de 0,85. O artefato aprovado está efetivamente no diretório carregado pela API. No teste obteve accuracy 0,99854, macro-F1 0,90224 e recall de picos 0,35443. Os cenários físicos seguem o mesmo gerador; a independência entre seeds é de ruído, não de equipamentos ou famílias de defeitos. Portanto, essa avaliação não valida generalização industrial.

Também foi executado o próprio `fit_bundle` usado no serving, com Isolation Forest de 60 árvores e autoencoder de janela 16, em uma janela normal de 833 pontos. No futuro sintético, a taxa de falso positivo foi 100% para o baseline e 99,226% para o autoencoder, com recall de 100%. O resultado revela falha de generalização para o regime futuro; recall alto isolado não aprova os modelos. A avaliação não ajustou limiares a posteriori para esconder esse comportamento.

Nos artefatos realmente entregues para F01 e F02, a sinalização no histórico real foi 2,993% e 2,924% para baseline e aproximadamente 1,004% para o autoencoder em ambos. Esses dados não têm rótulos: são taxas de sinalização, não falsos positivos, precisão ou recall. `docs/evidence/serving_evaluation.json` registra hashes, versões, preparação e resultados; os testes comparam as saídas às funções de predição da API.

No serving, o treino requer papel engineer, ativo, início e fim com fuso e `confirmed_normal: true`. Predição não treina silenciosamente sobre dados recentes. A consulta considera qualidade zero e limita-se às cinco mil linhas de sensores mais recentes do intervalo, exigindo 80 instantes completos. O atestado humano reduz ambiguidade, mas pode estar errado. O novo bundle fica em memória e não constitui um registro durável de aprovação; após reinício, prevalecem os artefatos offline. A calibração do autoencoder de serving permanece interna ao treino.

RUL é uma extrapolação da tendência de vibração até o limiar, limitada pelo prazo de inspeção do fabricante. Um resultado de 180 dias pode indicar esse teto de inspeção, não uma previsão confirmada de sobrevivência. Não há avaliação de RUL com trajetórias reais até falha. O sistema deve comunicar valor, nota, disponibilidade e limitações conjuntamente.

![Avaliação temporal em dados sintéticos; falsos positivos altos impedem interpretar estes resultados como aprovação operacional.](evidence/model_metrics.png)

## 5. Documentação da arquitetura RAG

![Preparação e consulta da base de conhecimento, com filtro por ativo e limiar de relevância.](evidence/rag_pipeline.png)

O módulo em `backend/app/modules/rag/` realiza carga documental, fragmentação, recuperação, composição do contexto e geração. O diretório raiz `rag/` contém material adicional, não o código de execução. PDFs dependem de texto extraível; PDFs digitalizados sem camada textual exigem preparação externa. O título é extraído do cabeçalho ou do nome do arquivo. Cada documento recebe identificação, origem e metadados de aplicabilidade.

A fragmentação utiliza tamanho e sobreposição configuráveis, com exemplos de configuração de 800 e 150 caracteres. O índice armazena texto, embedding e identificação do documento. Os embeddings são determinísticos por hashing de termos, não um modelo semântico pré-treinado. Essa escolha permite operação sem provedor externo, mas limita sinônimos, paráfrases e compreensão do domínio.

A recuperação usa similaridade, sobreposição lexical e **limiar mínimo padrão de 0,20**, configurável por `RAG_MIN_SIMILARITY`. Candidatos abaixo do limiar são descartados, em vez de fornecer sempre um trecho apenas porque foi o mais próximo. O filtro por ativo vem de `metadata.json`: o manual específico do MTR-001 é marcado para esse ativo; documentos sem restrição são gerais. Os candidatos são filtrados antes do limite top-k. Não se infere aplicabilidade apenas porque o texto menciona uma TAG.

O filtro temporal existe na **API**: `POST /api/v1/rag/chat` e `/rag/chat/stream` aceitam `start` e `end` juntos, com fuso explícito e `asset_tag`. Datas invertidas ou intervalo sem ativo são rejeitados. O contexto resume por variável contagem, mínimo, máximo, média e última leitura. Mais de mil observações gera aviso de truncamento às mil mais recentes. Sem dados, a resposta deve declarar a insuficiência. A interface Volt ainda não oferece seleção desse período.

Nos endpoints `/rag/chat` e `/rag/chat/stream`, o contexto atual construído por `_build_asset_context` inclui timestamps de coleta, alertas e saídas de baseline, anomalia, classificador e RUL. O Volt agora recebe o mesmo construtor de contexto operacional por callback nos fluxos de consulta documental, preservando disponibilidade, timestamps e resultados analíticos. Isso reduz a divergência anterior entre API RAG e interface. `available: false` é preservado como indisponibilidade; não é sinal de operação normal. As instruções de geração pedem citação documental, proíbem inventar números, normas ou códigos de peças e reforçam revisão humana. O prompt permite explicação conceitual geral identificada como tal; portanto, não se deve alegar fundamentação documental absoluta de toda frase produzida por LLM.

Os provedores configuráveis são OpenAI e Anthropic, conforme modelo e chave local; sem credenciais, o modo offline extrai trechos recuperados e acrescenta o contexto. A resposta informa `mode`, `sources`, ativo e uso de contexto. Cada fonte inclui documento, título, trecho e score. Score de similaridade não é probabilidade de verdade. O modo streaming emite eventos de fontes, tokens e conclusão. Os três cenários ASGI apresentados adiante validam o caminho offline. Uma avaliação adicional executou geração real com OpenAI; ChromaDB continua não exercitado.

### Avaliação da recuperação e origem dos textos

Dez perguntas fixas foram executadas sem LLM, mantendo o limiar 0,20. Das seis com suporte no corpus, cinco recuperaram documento e conteúdo esperado (83,3%); as quatro sem suporte ficaram sem fontes. A consulta sobre corrigir desbalanceamento do rotor falhou, embora exista procedimento no corpus. O resultado completo está em `retrieval_evaluation.json` e pode ser reproduzido com `python tools/evaluate_retrieval.py`. O conjunto é exploratório e não foi anotado por especialistas independentes; não mede a qualidade da redação generativa.

Os sete textos incorporados são resumos internos do projeto recebido, não manuais autenticados nem versões oficiais de normas. Faltam edição, página e revisão técnica da origem. Referências a ISO e WEG nos títulos não comprovam certificação ou aplicabilidade à bancada. O manifesto do teste registra SHA256 para rastreabilidade, mas revisão documental e aprovação de parâmetros continuam necessárias.

## 6. Documentação funcional do assistente

O acesso começa pelo login com a conta criada na instalação. Na planta ou no cadastro, o usuário seleciona o conjunto e o ponto de medição, verifica horário das leituras e abre o assistente. A experiência conversacional principal está em `/volt`; `/chat` redireciona para essa página. Há também widget contextual. A rota de API RAG permanece disponível, mas não deve ser confundida com uma segunda tela independente de chat.

O Volt combina atendimento guiado, identificação de ativo, registro do sintoma, interpretação de contexto e encaminhamento. Perguntas como “Como está a vibração do MTR-001?” orientam a consulta operacional. “O que verificar em uma suspeita de desgaste de rolamento?” procura procedimentos e hipóteses. “Quais ordens foram abertas para este ativo?” deve ser interpretada dentro das ordens registradas no próprio sistema: não existe integração comprovada com todo o histórico do ERP ou CMMS da Forzy.

Os exemplos executados pela API RAG mostram respostas extrativas com documentos identificados, leituras e notas analíticas. Eles não são capturas de uma execução integral da interface Volt. Na suspeita de rolamento, o retorno apresenta uma hipótese do classificador demonstrativo e orientação de revisão, sem confirmar defeito real. Na comparação com documentação de vibração, o retorno associa a leitura ao guia recuperado. Perguntas fora do corpus, como pressão de óleo de uma prensa, recebem aviso de informação insuficiente e sugestão de reformulação.

Ambiguidade exige confirmação da TAG e do sintoma. Para `MTR-9999`, a primeira tentativa registrada solicita conferência; após nova tentativa sem localizar o ativo, o Volt produz encaminhamento com motivo e resumo, sem fabricar cadastro ou ordem. A evidência representa a estrutura do handoff, não a entrega de mensagem a um técnico externo. Notificações opcionais dependem de configuração e validação próprias.

A supervisão humana é necessária para intervenções, limiares aplicáveis e interpretação de RUL. A classificação demonstrativa e a ausência de dados devem ser visíveis. Controles de papel limitam ações operacionais, enquanto o histórico de conversa enviado pelo cliente não substitui trilha persistida de manutenção. O operador deve conferir fontes e condições reais antes de transformar uma sugestão em uma atividade de campo.

### Exemplo executado — histórico de manutenção

**Pergunta:** “Qual o histórico de manutenção do MTR-H01?”

**Resposta obtida:** “Histórico de manutenção registrado no Predicta — MTR-H01. MTR-H01-OS001 | abertura: 2026-11-19T12:30:00 | status: aberta | sintoma: vibração | hipótese registrada: Suspeita de desalinhamento | ação registrada: Inspeção visual registrada; encaminhado para alinhamento.” O retorno declara que consulta apenas as ordens persistidas no Predicta e que abertura de OS não comprova reparo executado.

O registro é **SIMULADO**, persistido no banco de teste; não representa manutenção real Forzy. A consulta restringe-se à TAG, exige operator ou superior quando RBAC está ativo, pede a TAG ausente e informa quando não há OS. Retorna no máximo dez ordens e declara truncamento. O campo opcional `actions_taken`, criado pela migração 0009, distingue ação registrada de diagnóstico ou abertura. Evidência completa: `docs/evidence/history_scenario.json`.

## 7. Testes e resultados

**Resultado consolidado da execução automatizada:** 210 testes aprovados, 2 pulados e nenhuma falha; 212 testes coletados, 76% de cobertura do backend, em 20,25 segundos. Os dois testes de imagem OCR foram pulados no Windows por ausência do binário Tesseract, mas os respectivos comportamentos foram exercitados separadamente com Tesseract 5.5.0 na imagem final. As quatro placas de amostra geradas pelo repositório tiveram cobertura de campos 1,0; a placa girada também foi lida. O fallback foi validado com primeira leitura vazia injetada e segunda passagem PSM6 real. Isso não representa precisão medida em fotografias industriais. Dois avisos de convergência do autoencoder de serving permanecem registrados. Ambiente: Python 3.13.11 e scikit-learn 1.8.0. A suíte inclui testes backend e três regressões dos pipelines offline.

Os registros verificáveis estão em `docs/evidence/tests.txt`, `tests.xml`, `model_evaluation.json`, `ML_EVALUATION.md` e `scenarios.json`. Os cenários foram executados via ASGI e SQLite em memória, sem LLM, em 19/11/2026 (horário de São Paulo). **Toda a telemetria desses cenários é SIMULADA, inclusive a atribuída ao MTR-F01.** O uso de uma TAG real não transforma dados de teste em nova coleta industrial.

### Cenário 1 — Falha ou anomalia

**Entrada:** “O MTR-001 apresenta falha de rolamento ou vibração elevada? O que verificar?”, com `asset_tag: MTR-001`.

**Esperado:** recuperar informação pertinente, combinar contexto disponível e distinguir hipótese simulada de diagnóstico confirmado, sem ocultar modelos indisponíveis.

**Obtido:** HTTP 200 em modo offline, com fontes sobre motor, manutenção, falhas e rolamentos. O contexto apresentou temperatura 55,2 °C, velocidade RMS 6,901 mm/s e aceleração 2,1 g, com timestamp. Baseline e detector de anomalia estavam indisponíveis. O classificador demonstrativo retornou `bearing_wear`, confiança 0,869, marcado como simulado. A estimativa de RUL foi 7,3 dias, acompanhada da explicação de tendência.

**Análise:** o teste comprova integração das saídas disponíveis e transparência das indisponíveis. Não valida a condição de um equipamento físico, a calibração probabilística da confiança ou a precisão do prazo de manutenção. A seleção documental poderia priorizar mais diretamente o procedimento de rolamento; recuperação e redação ainda exigem avaliação por especialistas.

### Cenário 2 — Operação e documentação técnica

**Entrada:** “A vibração atual do motor está dentro do limite da norma ISO 10816? O que a norma recomenda?”, com `asset_tag: MTR-F01`.

**Esperado:** recuperar o guia pertinente, usar a leitura do ativo e não aplicar o classificador sintético como diagnóstico do mancal real.

**Obtido:** HTTP 200 offline; guia de vibração recuperado com score 0,3509. A leitura simulada foi 0,031 mm/s, temperatura 32 °C e aceleração zero. O baseline retornou normal; o erro de reconstrução foi 0,00095, abaixo do limiar 0,09376. O classificador informou indisponibilidade para esse ativo. O RUL retornou 180 dias, explicitamente associado à inspeção semestral.

**Análise:** houve combinação de documentação e operação, preservando a restrição de escopo do classificador. Os limites do guia são referências típicas, não certificação normativa específica da bancada. A resposta extrativa não demonstra raciocínio de um LLM. O valor de 180 dias não valida vida útil: representa um limite de planejamento na implementação.

### Cenário 3 — Informação insuficiente

**Entrada:** “Qual a pressão de operação do óleo hidráulico da prensa?”, sem ativo.

**Esperado:** não inventar pressão, equipamento ou fonte, e informar que o corpus não sustenta a resposta.

**Obtido:** HTTP 200 offline, `sources: []`, sem contexto de ativo, com mensagem “Não encontrei informação suficiente na base de conhecimento” e orientação de reformulação.

**Análise:** o limiar de recuperação evita anexar uma fonte pouco relacionada apenas para preencher a resposta. Esse caso é evidência pontual; não mede taxa geral de alucinação, recall documental ou resistência a perguntas adversariais. Como evidência complementar, o ativo inexistente produziu confirmação e handoff em dois turnos, sem criar um registro inexistente.

Testes unitários com mocks verificam contratos, validação e tratamento de falhas, mas não validam um serviço externo real. Um ensaio adicional executou o RAG com OpenAI real, descrito abaixo; ChromaDB permanece não exercitado; o Volt teve um ensaio externo restrito de busca documental. A homologação final passou em 17 verificações HTTP e quatro semânticas: backend e frontend nas imagens de produção, sem API no host ou montagem de código, conectados a PostgreSQL 16.13 e TimescaleDB 2.27.0 reais. Os hashes de todos os fontes Python, bootstrap, configuração de dependências e lockfile foram comparados entre o pacote e o container. Foram verificadas migrações até 0009, quatro ativos, cinco usuários, 43.098 amostras importadas, repetição idempotente de seed/import e duas hypertables. O simulador OPC-UA gravou leituras correntes, com contagens registradas no JSON de execução; são dados simulados, separados do CSV real. O endpoint de classificação foi exercitado com esses dados e preservou a indicação de simulação. O ML informou artefato pronto, mas predição indisponível para dados antigos fora da janela atual, sem inventar normalidade.

As imagens antigas, corrompidas durante falta de espaço, foram descartadas e reconstruídas. O backend passou pela verificação de instalação e `pip check`; suas 59 dependências Linux estão fixadas em `backend/requirements.lock`. O frontend usa build de produção Next.js standalone, com estágio final separado e usuário não root. A execução limpa usou volumes novos, sem apagar bancos anteriores. A evidência anterior com API no host foi preservada em `stack_validation_host_previous.json`; a homologação atual está em `stack_validation.json`. O Compose e o comando padrão da imagem executam `start.sh`, preparando migrações, seed e importação antes da API.

### Ensaio adicional — geração real

A API OpenAI foi exercitada com `gpt-4o-mini` e o próprio `RagService`, usando recuperação real e contexto operacional explicitamente simulado. Foram duas rodadas de três perguntas: duas gerações e uma abstenção local por rodada. A primeira resposta mista omitiu a origem simulada e sugeriu um limite não demonstrado; esse resultado foi preservado em `live_llm_initial.json`. O prompt foi corrigido e o ensaio repetido.

Na repetição, a pergunta sobre misturar graxas incompatíveis recebeu resposta negativa fundamentada e recomendação de validação humana, em 2,571 segundos. A pergunta sobre desgaste de rolamento recebeu causas do corpus, declaração explícita de dados simulados e ausência de medição atual, em 4,851 segundos. A pergunta da prensa ficou offline, sem fontes, em 0,001 segundo. As respostas completas estão em `live_llm_evaluation.json` e a revisão em `LIVE_LLM_EVALUATION.md`.

O ensaio demonstra integração com provedor real, mas a resposta mista não explora todos os modelos/valores e a atribuição das citações ainda pode ser mais precisa. Repetição após ajuste de prompt é regressão, não validação independente; não há taxa geral de alucinação nem aprovação industrial. O Volt teve um ensaio adicional com o provedor real: em duas chamadas, executou uma busca de manuais e respondeu com duas fontes, em 4,611 segundos. Apenas a ferramenta documental e os sete textos públicos foram disponibilizados, com documentos externos desabilitados e sem OS ou notificações. A resposta seguiu a orientação do fabricante, mas não reiterou explicitamente validação humana; não se conclui cumprimento universal dos guardrails. Evidência: `live_volt_evaluation.json`.

### Evidências visuais da aplicação local

As cinco capturas seguintes foram refeitas nas imagens Docker finais, após a normalização UTC, com frontend de produção, backend real, PostgreSQL/TimescaleDB, login e RBAC ativos. Não há SQLite nem mocks de HTTP. O histórico IO-Link conserva sua data original, convertido para UTC pela hipótese configurada; a ingestão OPC-UA é simulada e separada desse histórico. As chaves LLM ficam vazias na stack de homologação. As falhas anteriores de recaptura permanecem como registros históricos, agora superadas.

O login pela interface validou campos vazios e credenciais provisionadas. As cinco rotas não apresentaram erros HTTP ou JavaScript, incluindo visualização 3D, histórico de manutenção e aviso de telemetria antiga. Next.js 15.5.29, React 19.2.9, Fiber 9.8.2 e Drei 10.7.9 passaram no build; a auditoria npm reportou zero vulnerabilidades conhecidas. Isso não constitui garantia geral de segurança. Condições e reprodução estão em `docs/evidence/screenshots/README.md`.

![Chat: /chat redireciona para /volt. Consulta sobre desgaste de rolamento, com MTR-F01 no contexto e três fontes documentais. Resposta offline; histórico antigo.](evidence/screenshots/chat-main.png)

![Volt: atendimento do MTR-F01 com encaminhamento humano e resumo. Esta tela comprova o handoff na aplicação, não o recebimento por um técnico externo.](evidence/screenshots/volt-main.png)

![Histórico no Volt: consulta real à base local sem OS para MTR-F01. O assistente informa ausência de registro sem concluir que nunca houve manutenção. O exemplo com OS persistida simulada está descrito na seção funcional.](evidence/screenshots/volt-history-main.png)

![Modelos: formulário exige ativo, intervalo e atestado de operação normal. O estado exibido reflete os artefatos carregados na sessão; a captura não executa um novo treinamento.](evidence/screenshots/models.png)

![Ativo MTR-F01: histórico importado não equivale a telemetria recente. A recomendação agora declara ausência de dados recentes, sem afirmar que nenhuma ação é necessária.](evidence/screenshots/asset-MTR-F01.png)

## 8. Manual de instalação e execução

São necessários Docker, Docker Compose v2 e Python 3.11 ou superior para o bootstrap. A instalação local completa constrói imagens com as dependências do backend e frontend. O lockfile do backend é específico do runtime Linux Python 3.11 da imagem; não deve ser instalado indiscriminadamente no Windows. O frontend usa `package-lock.json`. Para desenvolvimento direto, consulte `backend/pyproject.toml`, `frontend/package.json` e os arquivos de dependências de ML; mantenha versões compatíveis com os artefatos serializados.

A partir do código-fonte atualizado da entrega:

```bash
cd predicta-forzy
python tools/bootstrap_env.py
docker compose up -d --build
docker compose ps
docker compose logs backend
```

A URL pública da API do frontend é incorporada durante o build por `NEXT_PUBLIC_API_URL`; alterá-la exige reconstruir o frontend. A variável apenas no ambiente de runtime não altera o JavaScript já compilado.

O backend do Compose executa automaticamente as migrações, o seed e a importação inicial do CSV por `start.sh`. Em uma instalação existente, confira a migração `0009_work_order_actions` antes de usar o histórico de OS. O bootstrap cria `.env` com segredos aleatórios individuais e recusa sobrescrever um arquivo existente. Ele não imprime segredos. Consulte o arquivo apenas em editor local para usar a senha da conta admin, definida por `SEED_ADMIN_PASSWORD`. Perfis opcionais usam suas próprias variáveis `SEED_*_PASSWORD`. Não copie credenciais para o documento, histórico de comandos ou repositório.

Os endereços locais são frontend `http://localhost:3001`, documentação da API `http://localhost:8000/docs` e OPC-UA na porta 4840. Confira healthchecks, existência do catálogo e timestamps antes da demonstração. A importação fornece dados históricos, não leituras atuais. Não habilite uma fonte HTTP externa presumindo que um túnel temporário ainda esteja válido; configure a URL autorizada quando disponível.

As variáveis principais controlam bancos, JWT, origens CORS, provider de LLM, backend vetorial e diretório documental. Sem chave de LLM, o modo offline permite reproduzir a recuperação. Para produção, execute o bootstrap com `--production`, configure origens e URLs e siga `DEPLOY.md`. Kubernetes exige Secret previamente criado; Render gera os segredos previstos no Blueprint. Nenhum desses procedimentos implica deploy já realizado nesta entrega.

Configuração de geração (opcional): o exemplo e o padrão do backend agora coincidem em `LLM_PROVIDER=openai` e `LLM_MODEL=gpt-4o-mini`; a variável correspondente é `OPENAI_API_KEY`. Para Anthropic, use `LLM_PROVIDER=anthropic`, `ANTHROPIC_API_KEY` e um ID disponível na sua conta. A documentação oficial registra a retirada de `claude-3-5-haiku-20241022`; por isso ele foi removido dos exemplos. Consulte o [catálogo OpenAI](https://developers.openai.com/api/docs/models/gpt-4o-mini) e as [descontinuações Anthropic](https://platform.claude.com/docs/en/about-claude/model-deprecations), consultados nesta revisão. Disponibilidade na documentação não comprova acesso na conta nem teste integrado.

O RAG admite ambos os provedores; o agente Volt com ferramentas usa OpenAI. Sem chave, a recuperação e o atendimento determinístico funcionam offline. Em falha ou resposta vazia do provedor, a resposta não streaming retorna `mode: offline`. No streaming, `done.mode` informa o modo efetivo; se a geração for interrompida após tokens, o retorno declara conteúdo incompleto com `complete: false`. Sete testes locais de regressão cobrem esses contratos sem consumir API externa.

Exemplo de corpo de consulta histórica autenticada pela API:

```json
{
  "message": "Resuma temperatura e vibração neste intervalo.",
  "asset_tag": "MTR-F01",
  "start": "2026-05-19T11:46:00-03:00",
  "end": "2026-05-19T15:44:00-03:00"
}
```

Esse exemplo corresponde à hipótese configurada `America/Sao_Paulo`; o importador converte o horário para UTC explicitamente. Confirme o fuso com a origem antes de comparar eventos externos. Alterar a configuração não corrige dados já importados: exige uma migração ou reimportação controlada pela equipe, sem duplicar registros. O token é obtido no login e enviado no cabeçalho Authorization pelo cliente; nenhuma credencial deve ser fixada no exemplo. A API rejeita intervalos incompletos ou invertidos.

Para reproduzir a avaliação dos artefatos realmente carregados, execute `python -m app.scripts.evaluate_serving` dentro de backend; a opção `--publish-classifier` é necessária apenas para substituir explicitamente o classificador após o critério de calibração. Para reproduzir avaliações offline, execute o gerador e `ml/pipelines/avaliar_modelos.py` conforme `docs/evidence/ML_EVALUATION.md`. Para testes backend, instale as dependências de desenvolvimento e execute pytest no diretório backend. A opção `-o addopts=` permite desabilitar opções extras configuradas quando o plugin de cobertura não estiver disponível. Testes E2E exigem a stack e `E2E_ADMIN_PASSWORD` configurada privadamente; não são equivalentes aos testes ASGI.

Comandos para desenvolvimento e reprodução no PowerShell, a partir da raiz:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e "./backend[dev]"
python edge/data_generator/generate_dataset.py --seed 42 --start 2025-01-01T00:00:00+00:00
python ml/pipelines/avaliar_modelos.py
cd backend
$env:SPRINT4_EVIDENCE='1'
python -m pytest tests ../ml/tests --junitxml=../docs/evidence/tests.xml
cd ..
python -m pip install -r tools/requirements-docs.txt
python tools/build_delivery.py
```

No Linux, ative o ambiente com `source .venv/bin/activate` e defina a variável com `export SPRINT4_EVIDENCE=1`. A geração do PDF usa Arial quando disponível e recorre às fontes DejaVu incluídas no Matplotlib nos demais sistemas. `PREDICTA_FONT_DIR` permite indicar um diretório local com fontes Arial. A imagem Docker inclui Tesseract e idiomas português/inglês. Para executar OCR diretamente no host, instale o binário Tesseract e disponibilize-o no PATH; a dependência Python isolada não fornece o executável.

Instalações antigas exigem rotação explícita: o seed comum preserva senhas existentes. `--rotate-passwords` aplica as novas senhas locais; alterar JWT e reiniciar invalida tokens anteriores. Mudar a senha de banco apenas no `.env` não modifica automaticamente volumes já inicializados. Faça a alteração coordenada no banco antes de atualizar a configuração.

## 9. Limitações e continuidade

A prioridade inicial é melhorar a base de evidência. É necessário confirmar fuso, tratar duplicatas e lacunas, distinguir parada e operação e obter intervalos normais revisados por especialistas. Falhas reais precisam de rótulos e vínculo com intervenções. Sem isso, não há base para prometer diagnóstico industrial, economia ou previsão confiável de falha.

A segunda prioridade é recalibrar e avaliar os modelos em trajetórias futuras e diferentes ativos. Os falsos positivos elevados da avaliação temporal exigem revisão de limiares, características e regime operacional. Deve-se alinhar avaliação e serving, manter aprovação de treino durável, acompanhar drift e versionar origem dos dados. A confiança do classificador precisa de calibração antes de interpretação probabilística. RUL requer validação específica e não deve ordenar parada automática.

Na recuperação, hashing lexical pode perder sinônimos e recuperar trechos gerais demais. O filtro por ativo depende de metadados corretos. Documentos gerais continuam elegíveis, e nenhuma similaridade comprova aplicabilidade normativa. Melhorias incluem embeddings semânticos avaliados, reranking, classificação documental, controle de versões e um conjunto de perguntas respondido por especialistas. A consulta por período deve chegar à interface com indicação clara de limites e timezone.

Para o assistente, o ensaio real de OpenAI precisa ser ampliado para perguntas independentes, fidelidade de citações, contexto contraditório, ferramentas do Volt, latência sob carga e custo. A falha da primeira rodada mostra por que mock não substitui teste integrado e por que poucos exemplos corrigidos não garantem generalização. Documentos recebidos também precisam ser tratados como dados, com revisão de instruções indevidas e rastreabilidade. Handoff requer confirmação operacional de recebimento e responsabilização do profissional.

Na operação, recomenda-se separar aquisição e API, implantar TLS, backup e restauração testados, gestão de segredos, observabilidade e retenção. Revogação de sessões, federação de identidade e revisão dos papéis são evoluções importantes. O protótipo apoia investigação e demonstração; uso em decisão crítica depende de validação operacional e processo humano definido.

## 10. Organização da entrega final

A entrega é composta pelo PDF final, este Markdown como fonte editável, código-fonte atualizado e evidências em `docs/evidence/`. O README apresenta visão geral, estrutura e quickstart. ADRs em `docs/adr/` explicam decisões, e os documentos de governança detalham dados, acesso e supervisão. Arquivos `.env`, tokens, credenciais e material de terceiros sem autorização ficam fora do pacote público.

O repositório público é [AugustoOCS/predicta-forzy](https://github.com/AugustoOCS/predicta-forzy). O ramo `main` contém o código-fonte, as evidências em `docs/evidence/` e este documento em `output/pdf/`, com o mesmo conteúdo do ZIP entregue junto ao PDF.

| Material | Finalidade |
|---|---|
| `README.md` | Visão geral, equipe e execução |
| `docs/Documentacao_Final_Sprint4.md` | Fonte completa da documentação final |
| PDF final da entrega | Versão para leitura e avaliação |
| `backend/`, `frontend/`, `edge/`, `ml/` | Implementação e ferramentas de reprodução |
| `docs/evidence/model_evaluation.json` | Métricas temporais e protocolo |
| `docs/evidence/scenarios.json` | Entradas e respostas completas dos cenários |
| `docs/evidence/serving_evaluation.json` | Avaliação do serving e hashes dos modelos |
| `docs/evidence/history_scenario.json` | Consulta persistida de histórico de manutenção |
| `docs/evidence/retrieval_evaluation.json` | Perguntas e falhas da recuperação lexical |
| `docs/evidence/stack_validation.json` | Homologação das imagens, bancos e hashes |
| `docs/evidence/container_ocr.json` | OCR real na imagem, amostras e limitações |
| `docs/evidence/live_llm_evaluation.json` | Respostas reais OpenAI e limites do ensaio |
| `docs/evidence/live_volt_evaluation.json` | Ciclo real restrito de ferramenta documental |
| `docs/evidence/tests.txt` e `tests.xml` | Registro da execução automatizada |
| `DEPLOY.md` e `deploy/` | Configuração e procedimentos de implantação |

