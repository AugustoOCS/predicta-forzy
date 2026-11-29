# Capturas das imagens finais

As cinco rotas foram capturadas por Microsoft Edge/Playwright contra frontend Next.js standalone e backend FastAPI em Docker, conectados a PostgreSQL/TimescaleDB reais. Login por formulário e campos obrigatórios foram verificados; não houve mocks HTTP ou SQLite. Consulte data, textos, URLs e erros em `capture-results.json`.

Após iniciar a stack de homologação, execute `python tools/capture_container_evidence.py`. O wrapper lê credenciais privadas em tmp sem imprimi-las. As chaves LLM da stack estão vazias. A captura exige cinco rotas e estado “Sem telemetria recente” para MTR-F01. /chat redireciona para /volt. O histórico de OS vazio corresponde ao seed; `*-main.png` são capturas diretas do elemento main para o PDF.

O CSV conserva datas originais, normalizadas para UTC pela hipótese configurada. A ingestão OPC-UA é simulada e separada. Capturas anteriores à correção UTC e tentativas que falharam foram substituídas pela rodada final; registros de falhas anteriores são históricos. Estas telas comprovam o fluxo local observado, sem comprovar desempenho industrial ou geração externa nesta stack.
