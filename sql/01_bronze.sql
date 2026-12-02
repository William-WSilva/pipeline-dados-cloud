-- BRONZE: tabelas externas lendo o dado bruto do data lake (GCS), sem transformação.
-- A pasta data_carga=AAAA-MM-DD vira a coluna data_carga (particionamento Hive).

-- Schema explícito em texto: sem isso o autodetect lê "02/01/2026" como data e pode trocar dia/mês.
CREATE OR REPLACE EXTERNAL TABLE `__PROJECT__.bronze.api_ptax` (
  data STRING,
  valor STRING
)
WITH PARTITION COLUMNS
OPTIONS (
  format = 'NEWLINE_DELIMITED_JSON',
  uris = ['gs://__BUCKET__/raw/api_ptax/*'],
  hive_partition_uri_prefix = 'gs://__BUCKET__/raw/api_ptax'
);

CREATE OR REPLACE EXTERNAL TABLE `__PROJECT__.bronze.sql_clientes`
WITH PARTITION COLUMNS
OPTIONS (
  format = 'NEWLINE_DELIMITED_JSON',
  uris = ['gs://__BUCKET__/raw/sql_clientes/*'],
  hive_partition_uri_prefix = 'gs://__BUCKET__/raw/sql_clientes'
);

CREATE OR REPLACE EXTERNAL TABLE `__PROJECT__.bronze.sql_pedidos`
WITH PARTITION COLUMNS
OPTIONS (
  format = 'NEWLINE_DELIMITED_JSON',
  uris = ['gs://__BUCKET__/raw/sql_pedidos/*'],
  hive_partition_uri_prefix = 'gs://__BUCKET__/raw/sql_pedidos'
);

CREATE OR REPLACE EXTERNAL TABLE `__PROJECT__.bronze.sheets_metas`
WITH PARTITION COLUMNS
OPTIONS (
  format = 'NEWLINE_DELIMITED_JSON',
  uris = ['gs://__BUCKET__/raw/sheets_metas/*'],
  hive_partition_uri_prefix = 'gs://__BUCKET__/raw/sheets_metas'
);
