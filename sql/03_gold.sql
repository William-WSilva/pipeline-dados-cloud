-- GOLD: regras de negócio prontas para consumo.

-- Vendas pagas por dia, categoria e país, convertidas para BRL pela PTAX do dia
CREATE OR REPLACE TABLE `__PROJECT__.gold.vendas_diarias` AS
SELECT
  p.data_pedido AS dia,
  p.categoria,
  c.pais,
  COUNT(*) AS qtd_pedidos,
  SUM(p.valor_usd) AS receita_usd,
  ANY_VALUE(cd.ptax_venda) AS ptax_venda,
  ROUND(SUM(p.valor_usd * cd.ptax_venda), 2) AS receita_brl
FROM `__PROJECT__.silver.pedidos` AS p
JOIN `__PROJECT__.silver.clientes` AS c USING (cliente_id)
LEFT JOIN `__PROJECT__.silver.cotacao_dolar` AS cd ON cd.dia = p.data_pedido
WHERE p.status = 'pago'
GROUP BY 1, 2, 3;

-- Meta x realizado por mês e categoria
CREATE OR REPLACE TABLE `__PROJECT__.gold.meta_vs_realizado` AS
WITH realizado AS (
  SELECT DATE_TRUNC(dia, MONTH) AS mes, categoria, SUM(receita_brl) AS realizado_brl
  FROM `__PROJECT__.gold.vendas_diarias`
  GROUP BY 1, 2
)
SELECT
  COALESCE(m.mes, r.mes) AS mes,
  COALESCE(m.categoria, r.categoria) AS categoria,
  m.meta_brl,
  ROUND(r.realizado_brl, 2) AS realizado_brl,
  ROUND(SAFE_DIVIDE(r.realizado_brl, m.meta_brl) * 100, 1) AS atingimento_pct,
  CASE
    WHEN m.meta_brl IS NULL THEN 'sem meta'
    WHEN r.realizado_brl IS NULL THEN 'sem venda'
    WHEN r.realizado_brl >= m.meta_brl THEN 'bateu'
    ELSE 'não bateu'
  END AS status_meta
FROM `__PROJECT__.silver.metas` AS m
FULL OUTER JOIN realizado AS r
  ON m.mes = r.mes AND m.categoria = r.categoria;
