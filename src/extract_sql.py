"""Extrai as tabelas do banco transacional (Cloud SQL Postgres) -> data lake (carga full)."""
from comum import conectar_cloud_sql, salvar_ndjson

TABELAS = {"sql_clientes": "SELECT * FROM clientes", "sql_pedidos": "SELECT * FROM pedidos"}


def main() -> None:
    connector, conn = conectar_cloud_sql()
    try:
        cur = conn.cursor()
        for fonte, consulta in TABELAS.items():
            cur.execute(consulta)
            colunas = [c[0] for c in cur.description]
            registros = [dict(zip(colunas, linha)) for linha in cur.fetchall()]
            salvar_ndjson(fonte, registros)
    finally:
        conn.close()
        connector.close()


if __name__ == "__main__":
    main()
