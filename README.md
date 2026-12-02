# Pipeline de Dados Cloud (GCP)

Pipeline de engenharia de dados ponta a ponta no Google Cloud: do banco transacional até tabelas prontas para análise, executado na nuvem pelo GitHub Actions.

### O que foi construído

- **Infraestrutura cloud:** instância Cloud SQL (PostgreSQL), bucket no Cloud Storage, datasets no BigQuery e service account com permissões mínimas
- **Ingestão:** 3 fontes de naturezas diferentes (banco relacional, API REST e planilha), extraídas em Python
- **Data lake:** dado bruto guardado por dia de carga no Cloud Storage
- **Modelagem:** camadas medalhão (bronze, silver e gold) em SQL no BigQuery
- **Orquestração:** GitHub Actions com 6 jobs e dependências entre eles, com disparo manual ou agendado
- **Caso de negócio:** vendas em dólar convertidas para reais pela cotação do dia e comparadas com a meta mensal

### Stack

| Área | Tecnologias |
|---|---|
| **Google Cloud** | Cloud SQL (PostgreSQL 16) · Cloud Storage · BigQuery · IAM |
| **Linguagens** | Python 3.12 · SQL (BigQuery) |
| **Orquestração** | GitHub Actions (workflow com dependências + action composta de setup) |
| **Fontes** | PostgreSQL · API do Banco Central (SGS) · Google Sheets API |
| **Bibliotecas** | `google-cloud-storage` · `google-cloud-bigquery` · `cloud-sql-python-connector` · `gspread` · `requests` |

## Arquitetura

<p align="center"><img src="docs/arquitetura.svg" width="760" alt="Arquitetura: GitHub e GitHub Actions orquestram a ingestão de 3 fontes para o Cloud Storage e a modelagem bronze, silver e gold no BigQuery"></p>

## Infraestrutura no Google Cloud

| Serviço | Recurso | Configuração | Papel no pipeline |
|---|---|---|---|
| **Cloud SQL** | instância `vendas-pg`, banco `vendas` | PostgreSQL 16, `db-f1-micro`, us-central1 | Fonte transacional: clientes e pedidos da loja |
| **Cloud Storage** | bucket `<projeto>-lake` | região US | Data lake: camada raw, dado bruto por dia de carga |
| **BigQuery** | datasets `bronze`, `silver`, `gold` | região US | Data warehouse com as camadas medalhão |
| **IAM** | service account `sa-pipeline` | papéis abaixo | Identidade única usada pelo pipeline |

Papéis da service account, só o necessário:

- `roles/storage.objectAdmin`: gravar e ler arquivos no bucket
- `roles/bigquery.dataEditor`: criar e substituir tabelas nos datasets
- `roles/bigquery.jobUser`: executar consultas
- `roles/cloudsql.client`: conectar na instância pelo Cloud SQL Connector

A planilha de metas do Google Sheets é compartilhada com o e-mail da service account, que lê pela Sheets API.

## Pipeline

### 1. Ingestão (Python)

| Script | Fonte | Como conecta |
|---|---|---|
| `src/extract_api.py` | API SGS do Banco Central (cotação PTAX do dólar) | `requests`, com 3 tentativas em caso de falha |
| `src/extract_sql.py` | Cloud SQL: tabelas `clientes` e `pedidos` | Cloud SQL Python Connector (`pg8000`), autenticado pela service account, sem liberar IP |
| `src/extract_sheets.py` | Google Sheets: metas mensais por categoria | `gspread` com a chave da service account |

Os três gravam no bucket no mesmo formato: `raw/<fonte>/data_carga=AAAA-MM-DD/dados.json` (NDJSON). Uma pasta por dia de carga guarda o histórico e permite reprocessar sem consultar a fonte de novo.

### 2. Modelagem no BigQuery (medalhão)

| Camada | Arquivo | O que faz |
|---|---|---|
| **Bronze** | `sql/01_bronze.sql` | Tabelas externas lendo o bucket direto, sem transformar. A pasta `data_carga` vira coluna (partição Hive) |
| **Silver** | `sql/02_silver.sql` | Tipagem, padronização de texto, deduplicação (última carga vence), descarte de pedido sem data ou com valor ≤ 0, calendário de câmbio com fim de semana e feriado herdando o último dia útil |
| **Gold** | `sql/03_gold.sql` | `vendas_diarias` (receita em US$ e R$ por dia, categoria e país, só pedidos pagos) e `meta_vs_realizado` (mês × categoria) |

`src/run_sql.py` executa cada arquivo `.sql` no BigQuery, trocando `__PROJECT__` e `__BUCKET__` pelos valores do ambiente.

| Tabela | Linhas |
|---|--:|
| `bronze.*` (4 tabelas externas) | 11.712 |
| `silver.pedidos` | 5.261 |
| `silver.clientes` | 300 |
| `silver.cotacao_dolar` | 353 |
| `silver.metas` | 55 |
| `gold.vendas_diarias` | 3.588 |
| `gold.meta_vs_realizado` | 55 |

## Orquestração (GitHub Actions)

O workflow `.github/workflows/pipeline.yml` tem 6 jobs. Cada job roda numa máquina Linux nova, baixa o código, autentica no Google Cloud com a chave guardada em GitHub Secrets (`.github/actions/setup`) e executa uma etapa.

**Como alguns rodam em paralelo e outros esperam?** Pela chave `needs`:

```yaml
extract_api:      # sem "needs": começa assim que o workflow é disparado
extract_sql:      # idem, em paralelo com os outros dois
extract_sheets:   # idem
bronze:
  needs: [extract_api, extract_sql, extract_sheets]   # espera os 3 terminarem com sucesso
silver:
  needs: bronze
gold:
  needs: silver
```

- Os 3 extratores não dependem um do outro, então começam juntos, cada um na sua máquina.
- O `bronze` só começa quando os 3 terminam. Se algum falhar, o `bronze` e os seguintes não rodam.
- `silver` e `gold` seguem em fila, cada um esperando o anterior.

O GitHub desenha essas dependências como um grafo em cada execução:

![Grafo de execução no GitHub Actions](docs/grafo.png)

**Gatilhos:**

- **Manual:** Actions → `pipeline-vendas` → *Run workflow*.
- **Agendado:** o bloco `schedule` (cron `0 9 * * *`, 06h de Brasília) está pronto no workflow, comentado. Para ligar, basta descomentar.

**Secrets e variáveis** (Settings → Secrets and variables → Actions):

- Secrets: `GCP_SA_KEY` (JSON da service account) e `DB_PASS`
- Variáveis: `PROJECT_ID`, `REGION`, `BUCKET`, `SQL_INSTANCE`, `DB_NAME`, `DB_USER`, `SHEET_ID`

## Estrutura do repositório

```
.github/workflows/pipeline.yml   jobs, dependências e gatilhos
.github/actions/setup/           autenticação no GCP + Python (reutilizado pelos jobs)
src/comum.py                     configuração, gravação no data lake e conexão no Cloud SQL
src/extract_*.py                 extração das 3 fontes
src/run_sql.py                   executa um arquivo .sql no BigQuery
sql/01_bronze.sql … 03_gold.sql  modelagem das camadas
seed/                            geração dos dados de exemplo (pedidos e metas)
pipeline.py                      roda tudo em sequência localmente
docs/                            diagrama, grafo e documentação em HTML
```

## Como rodar

- **GitHub:** Actions → `pipeline-vendas` → *Run workflow*. A instância do Cloud SQL precisa estar ligada.
- **Local:** `python pipeline.py`, com as variáveis no `.env` (modelo em `.env.example`).

## Caso de negócio: conversão de câmbio

**A pergunta:** o time comercial bateu a meta do mês em cada categoria?

A loja vende em **dólar** (os pedidos no Cloud SQL têm `valor_usd`), mas as **metas do comercial são em reais** (planilha). Para comparar as duas coisas, cada venda precisa ser convertida para reais.

### Onde o dólar entra no pipeline

1. `extract_api.py` busca a cotação oficial do dólar (PTAX de venda) de cada dia na API do Banco Central.
2. A silver `cotacao_dolar` tem um valor para cada dia do ano. Em fim de semana e feriado, quando o Banco Central não publica, vale a cotação do último dia útil.
3. A gold `vendas_diarias` converte cada pedido pago pela cotação **do dia em que o pedido foi feito**:
   ```sql
   SUM(p.valor_usd * cd.ptax_venda) AS receita_brl   -- junção: cd.dia = p.data_pedido
   ```
4. A gold `meta_vs_realizado` soma a receita em R$ por mês e categoria e compara com a meta.

### E se usasse uma cotação fixa?

Um atalho comum é converter tudo por uma cotação só, por exemplo a do primeiro dia útil do ano (02/01: R$ 5,44). Mas o dólar não fica parado:

![Dólar do dia x cotação fixa em 2026](docs/cambio_dia_vs_fixo.svg)

O erro aparece todo mês, e não sempre para o mesmo lado:

| Mês (2026) | Vendido (US$) | Dólar médio | Receita correta (R$) | Com cotação fixa (R$) | Erro (R$) |
|---|--:|--:|--:|--:|--:|
| jan | 85.798,27 | 5,35 | 459.296,70 | 466.502,35 | 🔺 +7.205,65 |
| fev | 87.253,95 | 5,21 | 454.127,64 | 474.417,18 | 🔺 +20.289,54 |
| mar | 98.923,86 | 5,24 | 518.350,98 | 537.868,81 | 🔺 +19.517,83 |
| abr | 93.704,15 | 5,04 | 471.904,06 | 509.488,20 | 🔺 +37.584,14 |
| mai | 95.370,91 | 4,99 | 477.532,58 | 518.550,71 | 🔺 +41.018,13 |
| jun | 102.931,52 | 5,13 | 527.873,43 | 559.659,26 | 🔺 +31.785,83 |
| jul | 88.780,29 | 5,11 | 453.831,74 | 482.716,19 | 🔺 +28.884,45 |
| ago | 98.524,74 | 5,15 | 507.795,57 | 535.698,72 | 🔺 +27.903,15 |
| set | 88.603,52 | 5,14 | 455.879,71 | 481.755,06 | 🔺 +25.875,35 |
| out | 91.361,66 | 5,12 | 467.119,06 | 496.751,62 | 🔺 +29.632,56 |
| nov | 146.816,92 | 5,65 | 828.953,96 | 798.272,96 | 🔻 −30.681,00 |
| **total** | **1.078.069,79** | | **5.622.665,43** | **5.861.681,06** | **🔺 +239.015,63** |

De fevereiro a outubro, o dólar ficou abaixo de R$ 5,44 e a cotação fixa **infla** a receita. Em novembro, o dólar subiu e o erro se inverte: a receita fica **R$ 30,7 mil abaixo** do real.

### O erro muda a resposta

Com a cotação fixa, 7 metas que **não** foram batidas aparecem como batidas:

| Mês | Categoria | Meta (R$) | Dólar do dia (correto) | Cotação fixa |
|---|---|--:|--:|--:|
| jan | Moda | 56.000,00 | 55.615,23 ❌ | 56.450,86 ✅ |
| abr | Eletrônicos | 260.000,00 | 256.449,61 ❌ | 276.917,52 ✅ |
| abr | Moda | 60.000,00 | 59.159,99 ❌ | 63.776,18 ✅ |
| mai | Casa | 92.000,00 | 87.827,89 ❌ | 95.620,28 ✅ |
| jun | Casa | 86.000,00 | 85.590,01 ❌ | 90.708,43 ✅ |
| jul | Casa | 84.000,00 | 83.409,39 ❌ | 88.619,29 ✅ |
| out | Livros | 6.000,00 | 5.706,42 ❌ | 6.009,57 ✅ |

| | Dólar do dia | Cotação fixa |
|---|--:|--:|
| Receita de jan a nov (R$) | 5.622.665,43 | 5.861.681,06 |
| Metas batidas | **22 de 55** | 29 de 55 |
