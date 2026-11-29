# Evidência ML — Sprint 4

Reprodução a partir da raiz do projeto (Python 3.13.11, sklearn 1.8.0, NumPy 2.2.3):

```powershell
.venv/Scripts/python.exe edge/data_generator/generate_dataset.py
.venv/Scripts/python.exe ml/pipelines/avaliar_modelos.py
.venv/Scripts/python.exe -m pytest ml/tests -q -o addopts=
# a partir de backend/
../.venv/Scripts/python.exe -m pytest tests/test_ml.py -q -o addopts=
```

`model_evaluation.json` contém contagens, períodos, versões, hash e métricas. Dataset: 129600 leituras de um único motor sintético, início 2025-01-01T00:00:00Z e seed42. Duas gerações produziram o mesmo SHA256 `20d54df8fe8e502f2db62e6bb718fbb823baae22352466b6e79bdd5ff23e395e`.

Separação temporal 50% treino / 15% calibração / 35% teste, com purga de64 leituras nas fronteiras. Features e janelas são construídas separadamente em cada partição. Seleção de normal ocorre depois de preservar as janelas contíguas; o baseline exige65 leituras normais no contexto. Apenas treino é amostrado (máximo20mil); teste completo. AE usa P99 das janelas normais da calibração, nunca do teste. Baseline usa contamination0.03 no treino.

| Modelo offline | Precisão | Recall | F1 | ROC AUC | FPR normal |
|---|---:|---:|---:|---:|---:|
| Isolation Forest | 0.7458 | 0.4943 | 0.5946 | 0.6017 | 0.3950 |
| Autoencoder32 | 0.7960 | 0.9958 | 0.8848 | 0.9896 | 0.6500 |

FPRs elevados indicam que os limiares não generalizam bem à trajetória futura: não são resultados de aprovação para produção. O gerador já aumenta desgaste antes da classe `bearing_wear`; os rótulos sintéticos não equivalem a diagnóstico real. Não há `unbalance` no holdout final, portanto recall é null e suporte0. Target do AE: qualquer leitura não normal na janela; métricas por classe usam o rótulo da última leitura (ver nome no JSON). Janelas de teste sobrepostas são correlacionadas, portanto não há intervalo de confiança por leitura independente.

Esta avaliação mede os pipelines offline (20 features, AE32), não os bundles de serving (sensores disponíveis, AE16), nem valida RUL. O classificador fornecido não foi regravado; seu script passou a usar holdout temporal com purga e registra classes futuras ausentes do treino, em vez de split aleatório com janelas compartilhadas. É servido somente em MTR-001. Não há validação de recall de falhas reais. Taxa de sinalização sobre o próprio histórico real não rotulado não é FPR validado.

## Treino explícito protegido

`POST /api/v1/ml/train` agora exige papel engineer e corpo com `asset_tag`, `normal_start`, `normal_end` (timezone explícito), `confirmed_normal: true`. A interface Modelos permite selecionar ativo, período local (convertido a UTC) e atestar operação normal. Sem corpo/atestado/intervalo ordenado a API responde422; intervalo insuficiente também422. Predição nunca aprende automaticamente de histórico recente sem atestado. Artefatos existentes continuam carregáveis; ausentes/corrompidos deixam o detector indisponível até treino explícito. RUL por tendência continua independente.

Consulta de treino usa somente quality0 dentro do intervalo escolhido, limitada às5000 linhas de sensores mais recentes; isso é menos que5000 instantes multivariados. Exige80 instantes com sensores presentes completos. O bundle em memória e o log guardam intervalo e atestado. Não há rótulo saudável inferido ou criado. Atestado humano pode estar errado; não substitui validação operacional. Não há persistência do novo bundle nem registro durável de aprovação nesta alteração; após reinício prevalecem os artefatos offline. Calibração do AE16 de serving continua in-sample, sem alegação de FPR holdout. Irregularidade de amostragem e lacunas em dados reais ainda exigem curadoria antes de atestar a janela. Revisão de artefatos reais antigos e rastreabilidade durável são trabalho posterior.

Testes: três regressões offline verificam purga, janelas sem concatenar falhas e classe ausente; dez testes backend cobrem contrato e predição sem treino implícito. ConvergenceWarning do AE16 em200 iterações permanece e exige validação antes de uso operacional.
