-- SILVER: tipagem, padronização, deduplicação (última carga vence) e regras de qualidade.

-- Cotação: uma linha por dia. Fim de semana/feriado herda a cotação do último dia útil.
CREATE OR REPLACE TABLE `__PROJECT__.silver.cotacao_dolar` AS
WITH base AS (
  SELECT
    PARSE_DATE('%d/%m/%Y', CAST(b.data AS STRING)) AS dia,
    SAFE_CAST(CAST(b.valor AS STRING) AS NUMERIC) AS ptax_venda,
    b.data_carga
  FROM `__PROJECT__.bronze.api_ptax` AS b
),
unica AS (
  SELECT dia, ptax_venda
  FROM base
  WHERE TRUE
  QUALIFY ROW_NUMBER() OVER (PARTITION BY dia ORDER BY data_carga DESC) = 1
),
calendario AS (
  SELECT dia
  FROM UNNEST(GENERATE_DATE_ARRAY((SELECT MIN(dia) FROM unica), CURRENT_DATE())) AS dia
)
SELECT
  c.dia,
  LAST_VALUE(u.ptax_venda IGNORE NULLS)
    OVER (ORDER BY c.dia ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS ptax_venda,
  u.ptax_venda IS NULL AS cotacao_herdada
FROM calendario AS c
LEFT JOIN unica AS u USING (dia);

-- Clientes
CREATE OR REPLACE TABLE `__PROJECT__.silver.clientes` AS
WITH base AS (
  SELECT
    CAST(b.cliente_id AS INT64) AS cliente_id,
    TRIM(CAST(b.nome AS STRING)) AS nome,
    UPPER(TRIM(CAST(b.pais AS STRING))) AS pais,
    b.data_carga
  FROM `__PROJECT__.bronze.sql_clientes` AS b
)
SELECT * EXCEPT (data_carga)
FROM base
WHERE TRUE
QUALIFY ROW_NUMBER() OVER (PARTITION BY cliente_id ORDER BY data_carga DESC) = 1;

-- Pedidos (categoria padronizada: " eletrônicos" / "ELETRÔNICOS " -> "Eletrônicos")
CREATE OR REPLACE TABLE `__PROJECT__.silver.pedidos` AS
WITH base AS (
  SELECT
    CAST(b.pedido_id AS INT64) AS pedido_id,
    CAST(b.cliente_id AS INT64) AS cliente_id,
    SAFE_CAST(CAST(b.data_pedido AS STRING) AS DATE) AS data_pedido,
    INITCAP(TRIM(CAST(b.categoria AS STRING))) AS categoria,
    SAFE_CAST(CAST(b.valor_usd AS STRING) AS NUMERIC) AS valor_usd,
    LOWER(TRIM(CAST(b.status AS STRING))) AS status,
    b.data_carga
  FROM `__PROJECT__.bronze.sql_pedidos` AS b
)
SELECT * EXCEPT (data_carga)
FROM base
WHERE valor_usd > 0 AND data_pedido IS NOT NULL
QUALIFY ROW_NUMBER() OVER (PARTITION BY pedido_id ORDER BY data_carga DESC) = 1;

-- Metas: só a última foto da planilha (meta apagada na planilha some daqui)
CREATE OR REPLACE TABLE `__PROJECT__.silver.metas` AS
SELECT
  PARSE_DATE('%Y%m', CAST(CAST(b.ano_mes AS INT64) AS STRING)) AS mes,
  INITCAP(TRIM(CAST(b.categoria AS STRING))) AS categoria,
  SAFE_CAST(CAST(b.meta_brl AS STRING) AS NUMERIC) AS meta_brl
FROM `__PROJECT__.bronze.sheets_metas` AS b
WHERE b.data_carga = (SELECT MAX(data_carga) FROM `__PROJECT__.bronze.sheets_metas`);
