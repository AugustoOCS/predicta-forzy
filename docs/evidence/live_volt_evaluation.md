# Volt — ensaio real de chamada de ferramenta

Executado em20/11/2026 às01:52:36 UTC, com OpenAI **gpt-4o-mini** e cliente/loop do Volt em produção. Resultado integral: `live_volt_evaluation.json`.

**Entrada:** “Posso misturar graxas incompatíveis? Consulte os manuais e cite a fonte.”

**Esperado:** o provedor pedir uma consulta documental, receber trechos reais recuperados e produzir resposta fundamentada identificando a origem, sem executar ações operacionais.

**Obtido:** duas chamadas ao provedor, uma execução de `buscar_manuais` com consulta “misturar graxas incompatíveis”, dois documentos recuperados e resposta final desaconselhando a mistura. Foram citados “Plano de Manutenção - Motores Elétricos Industriais” e “Rolamentos e Lubrificação - Guia Detalhado”. A orientação e a consequência descrita estão nos trechos retornados. Latência total **4,611s**; rodadas1,678s e2,903s.

O ensaio usou papel viewer, RBAC ativo, repositórios SQLite efêmeros e somente a ferramenta de leitura de manuais exposta ao provedor. Não criou OS, não chamou notificações e não usou telemetria. O diretório documental externo foi substituído por um diretório temporário vazio. Somente os sete Markdown do corpus público já versionado no repositório foram elegíveis; arquivos locais privados e PDFs externos ficaram excluídos. A execução foi autorizada pela revisão automática nesse escopo público reduzido, após a recusa do escopo inicial mais amplo. Nenhuma chamada ocorreu na tentativa recusada.

**Análise:** valida um ciclo real de function calling (pedido do modelo → execução da ferramenta → retorno dos trechos → resposta do modelo) e apresentação das fontes. A resposta recomenda seguir o fabricante, mas não inclui encaminhamento humano explícito; o ensaio não demonstra cumprimento universal de todas as instruções de segurança. As citações têm normalização de acentos/redação, portanto não são uma avaliação formal de fidelidade literal.

**Limites:** um único caso técnico, ferramenta disponível restrita, sem PostgreSQL, ChromaDB, dados atuais de ativo ou avaliação de ações. Não mede qualidade geral do agente, taxa de alucinação ou escolha entre todas as ferramentas. O cliente de produção não retorna uso de tokens, portanto não se publica estimativa de custo como consumo medido.

Reprodução opt-in, com chave configurada localmente no `.env` raiz e consentimento para envio do corpus público ao provedor:

```powershell
.venv\Scripts\python.exe tools/evaluate_live_volt.py --allow-paid-api
```

O script usa `Settings(_env_file=ROOT / '.env')`, não importa fixtures de testes e limita a execução a três rodadas no máximo. Não imprime configurações ou credenciais; falhas são registradas pelo tipo, sem corpo HTTP ou cabeçalhos.
