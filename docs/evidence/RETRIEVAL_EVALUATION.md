# Avaliação exploratória da recuperação

Reprodução: `python tools/evaluate_retrieval.py` na raiz, com dependências do backend instaladas. Não utiliza credenciais nem chamadas a LLM. O JSON registra perguntas, documentos esperados, conteúdo mínimo, resultados e SHA256 de cada arquivo do corpus.

O conjunto contém seis perguntas com resposta no corpus e quatro perguntas sem informação suficiente. As expectativas foram definidas lendo o corpus; não constituem anotação independente por especialistas. Foi mantida a configuração existente: hashing 384, chunks 800/150, top-k 4 e limiar 0,20. Não houve ajuste de limiar sobre essas perguntas.

Resultado inicial: documento esperado em 5/6 consultas (83,3%); conteúdo mínimo no conjunto recuperado em 5/6 (83,3%); abstenção nas 4/4 consultas sem suporte. A pergunta sobre corrigir desbalanceamento do rotor não recuperou o procedimento existente. Essa falha documenta a limitação lexical: não se omite a pergunta nem se reduz o limiar para produzir nota maior.

A métrica de conteúdo verifica os trechos recuperados, não a resposta final de um LLM. O conjunto é pequeno, correlacionado com o corpus e exploratório; 100% em quatro abstenções não estima taxa geral de alucinação. Uma evolução exige perguntas independentes, paráfrases, validação técnica e avaliação da resposta completa.

## Proveniência documental

Os sete Markdown em `backend/app/modules/rag/corpus` são textos incorporados ao projeto recebido. Seus nomes fazem referência a normas, fabricantes e técnicas, mas não vêm acompanhados de edição, página, licença ou comprovação de revisão técnica. Devem ser tratados como resumos internos demonstrativos, e não como reprodução autenticada de manual ou texto normativo oficial. O manifesto do teste permite rastrear a versão exata usada.

`manual-motor-mtr-001` descreve o motor demonstrativo e é restrito à sua TAG. Os demais textos são gerais e não comprovam aplicabilidade a cada equipamento Forzy. Limiares e exemplos numéricos exigem revisão do responsável técnico e da documentação oficial específica antes de uso operacional. A indisponibilidade de um procedimento completo de segurança no corpus deve resultar em abstenção e encaminhamento, nunca em geração de autorização de intervenção.
