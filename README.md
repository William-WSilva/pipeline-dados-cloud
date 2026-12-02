# Pipeline de Dados Cloud (GCP)

Pipeline de engenharia de dados que integra 3 fontes, grava o dado bruto num data lake e modela em camadas medalhão no BigQuery, orquestrado pelo GitHub Actions.

**Pergunta de negócio:** um e-commerce vende em dólar. Quanto faturou em reais (pela PTAX do dia) e bateu a meta mensal de cada categoria?

> Os pedidos, clientes e metas são fictícios, gerados por `seed/` (semente fixa). A cotação do dólar é real, da API do Banco Central.

## Arquitetura

![Arquitetura do pipeline](docs/arquitetura.svg)

| Camada | Onde | O que faz |
|---|---|---|
| Raw | Cloud Storage | Dado como veio da fonte, em NDJSON, numa pasta por data de carga (`data_carga=AAAA-MM-DD`) |
| Bronze | BigQuery | Tabelas externas sobre o GCS; a pasta da carga vira a coluna `data_carga` (partição Hive) |
| Silver | BigQuery | Tipagem, padronização de texto, deduplicação (última carga vence), regras de qualidade e calendário de câmbio com fim de semana e feriado herdando o último dia útil |
| Gold | BigQuery | `vendas_diarias` (receita USD e BRL por dia, categoria e país) e `meta_vs_realizado` (mês × categoria) |

## Orquestração

Cada etapa é um job do GitHub Actions. Os 3 extratores rodam em paralelo; bronze, silver e gold esperam o anterior terminar:

![Grafo de execução no GitHub Actions](docs/grafo.png)

## Resultado

| Tabela | Linhas |
|---|---|
| `silver.pedidos` | 5.261 (jan a nov/2026; 4.743 pagos) |
| `silver.clientes` | 300 (7 países) |
| `silver.cotacao_dolar` | 353 dias (113 herdados de fim de semana/feriado) |
| `silver.metas` | 55 (11 meses × 5 categorias) |
| `gold.vendas_diarias` | 3.588 |
| `gold.meta_vs_realizado` | 55: 22 metas batidas e 33 não |

## Stack

GCP (Cloud SQL Postgres, Cloud Storage, BigQuery, IAM) · Python · SQL · Google Sheets API · GitHub Actions

## Estrutura

```
.github/workflows/pipeline.yml   jobs e dependências
.github/actions/setup/           autenticação no GCP + Python (reutilizado pelos jobs)
src/extract_*.py                 extração das 3 fontes para o data lake
src/run_sql.py                   executa um arquivo .sql no BigQuery
sql/01_bronze.sql … 03_gold.sql  modelagem das camadas
seed/                            geração dos dados fictícios (pedidos e metas)
pipeline.py                      roda tudo em sequência localmente
```

## Como rodar

- **GitHub:** Actions → `pipeline-vendas` → *Run workflow*. A instância do Cloud SQL precisa estar ligada.
- **Local:** `python pipeline.py`, com as variáveis no `.env` (modelo em `.env.example`).
- **Agendado (produção):** descomentar o `schedule` em `.github/workflows/pipeline.yml`.

Configuração no GitHub (Settings → Secrets and variables → Actions):

- Secrets: `GCP_SA_KEY` (JSON da service account) e `DB_PASS`
- Variáveis: `PROJECT_ID`, `REGION`, `BUCKET`, `SQL_INSTANCE`, `DB_NAME`, `DB_USER`, `SHEET_ID`

## Simplificações conscientes

- Autenticação por chave de service account no GitHub Secrets. Em produção: Workload Identity Federation (sem chave).
- Carga full a cada execução. Em produção: incremental por `atualizado_em`.
- Orquestração no GitHub Actions. Em produção com mais dependências: Cloud Composer (Airflow) ou Cloud Workflows.
- Cloud SQL desligado fora das demonstrações, para não gerar custo.
