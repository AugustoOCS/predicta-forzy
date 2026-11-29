# Ensaio real do RAG com OpenAI

Executado em 19/11/2026 (São Paulo), usando `gpt-4o-mini` e o serviço de produção `RagService`, com recuperação local real. A chave foi configurada privadamente pelo usuário e não consta das evidências ou do pacote. Reprodução opcional, com cobrança do provedor: `python tools/evaluate_live_llm.py --allow-paid-api`.

Foram feitas duas rodadas de três casos, cada uma com duas gerações reais e uma abstenção local. Não foram medidas chamadas do agente Volt com ferramentas, sensores físicos, Chroma ou latência sob carga. O contexto operacional fornecido é explicitamente SIMULADO.

## Primeira rodada e correção

`live_llm_initial.json` preserva o resultado inicial, sem ocultar falhas. A pergunta sobre desgaste de rolamento recebeu causas coerentes com o corpus, mas a resposta omitiu a origem simulada e disse que os valores estavam próximos de um limite sem demonstrar aplicabilidade. Isso não foi aceito como validação plena.

O prompt foi reforçado para preservar origem simulada, recência, indisponibilidade dos modelos e exigir limite explícito da mesma variável e ativo antes de comparar valores. Não foram alterados números ou respostas da evidência.

## Repetição após a correção

`live_llm_evaluation.json` registra as respostas completas e hashes do serviço/prompt:

| Caso | Resultado observado | Tempo |
|---|---|---:|
| Mistura de graxas incompatíveis | Geração real; orienta não misturar, fundamenta-se nos dois textos recuperados e exige profissional qualificado | 2,571 s |
| Causas de desgaste + contexto simulado | Geração real; apresenta causas documentadas, declara dados simulados e ausência de medições atuais, recomenda inspeção; não repete a comparação indevida de limite | 4,851 s |
| Pressão hidráulica de prensa fora do corpus | Abstenção offline, sem fontes nem geração externa | 0,001 s |

## Revisão crítica das respostas

A segunda rodada corrigiu a falha observada de origem e limite, mas não é perfeita. A resposta mista não discute todos os valores/modelos disponíveis, e a resposta sobre graxa aproxima a atribuição de trechos de dois documentos. A fundamentação geral é compatível com o corpus, mas precisão de citação e completude ainda precisam de avaliação específica.

Repetir as mesmas perguntas após ajustar o prompt é regressão, não teste independente de generalização. Duas respostas geradas não medem taxa de alucinação nem garantem segurança operacional. Os textos do corpus são resumos internos não autenticados, e as saídas geradas não os transformam em normas oficiais. Nenhum resultado foi reclassificado como manutenção real ou diagnóstico confirmado.


Ensaio separado do ciclo de ferramentas: consulte `live_volt_evaluation.md` e JSON correspondente. Seu escopo restrito não altera os limites deste ensaio RAG.
