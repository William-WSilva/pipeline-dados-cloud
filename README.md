# Projeto Pipeline de Dados Cloud (GCP)

Pipeline de engenharia de dados que integra 3 fontes, grava o dado bruto num data lake e modela em camadas medalhão no BigQuery.

**Pergunta de negócio:** um e-commerce vende em dólar. Quanto faturou em reais (pela PTAX do dia) e bateu a meta mensal de cada categoria?

## Arquitetura

```
 FONTES                    INGESTÃO (Python)    DATA LAKE (GCS)              BIGQUERY
┌──────────────────┐                          ┌────────────────────┐   ┌────────┐  ┌────────┐  ┌────────┐
│ API Banco Central│──┐                       │ raw/api_ptax/      │   │ BRONZE │→ │ SILVER │→ │  GOLD  │
│ (PTAX dólar)     │  │   ┌───────────────┐   │ raw/sql_clientes/  │──→│externas│  │ tipada │  │ BRL x  │
├──────────────────┤  ├──→│ extract_*.py  │──→│ raw/sql_pedidos/   │   │ no GCS │  │ dedup  │  │ meta   │
│ Cloud SQL (pedid)│──┤   └───────────────┘   │ raw/sheets_metas/  │   └────────┘  └────────┘  └────────┘
├──────────────────┤  │                       │ data_carga=AAAA-MM-DD
│ Google Sheets    │──┘                       └────────────────────┘
│ (metas)          │
└──────────────────┘
        Orquestração: GitHub Actions (jobs com dependência → grafo visual), disparo manual
```

| Camada | O que faz |
|---|---|
| Raw (GCS) | Dado como veio da fonte, em NDJSON, particionado por data de carga |
| Bronze | Tabelas externas do BigQuery sobre o GCS (partição Hive `data_carga`) |
| Silver | Tipagem, padronização de texto, deduplicação (última carga vence), calendário de câmbio com fim de semana herdando o último dia útil |
| Gold | `vendas_diarias` (receita USD/BRL por dia, categoria, país) e `meta_vs_realizado` |

## Stack

GCP (Cloud SQL Postgres, Cloud Storage, BigQuery, IAM) · Python · SQL · Google Sheets API · GitHub Actions

## Como rodar

- **Manual:** GitHub → Actions → `pipeline-vendas` → *Run workflow*
- **Local:** `python pipeline.py` (variáveis em `.env`, modelo em `.env.example`)
- **Agendado (produção):** descomentar o `schedule` em `.github/workflows/pipeline.yml`

## Simplificações conscientes

- Autenticação por chave de service account no GitHub Secrets. Em produção: Workload Identity Federation (sem chave).
- Carga full a cada execução. Em produção: incremental por `atualizado_em`.
- Orquestração no GitHub Actions. Em produção com mais dependências: Cloud Composer (Airflow) ou Cloud Workflows.
