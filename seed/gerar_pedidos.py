"""Cria e popula o banco transacional (Cloud SQL) com dados fictícios e gera seed/metas.csv.

Uso (na raiz do projeto): .venv\\Scripts\\python seed\\gerar_pedidos.py
"""
import csv
import random
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from comum import conectar_cloud_sql  # noqa: E402

random.seed(42)

INICIO, FIM = date(2026, 1, 1), date(2026, 11, 30)
PAISES = ["US", "US", "US", "CA", "UK", "DE", "MX", "PT", "AR"]
CATEGORIAS = {  # categoria: (peso, valor mínimo USD, valor máximo USD)
    "Eletrônicos": (25, 80, 900),
    "Casa": (25, 20, 300),
    "Moda": (25, 15, 200),
    "Esporte": (15, 25, 400),
    "Livros": (10, 8, 60),
}
DDL = """
DROP TABLE IF EXISTS pedidos;
DROP TABLE IF EXISTS clientes;
CREATE TABLE clientes (
    cliente_id  INTEGER PRIMARY KEY,
    nome        VARCHAR(100) NOT NULL,
    pais        CHAR(2) NOT NULL,
    criado_em   TIMESTAMP NOT NULL
);
CREATE TABLE pedidos (
    pedido_id     INTEGER PRIMARY KEY,
    cliente_id    INTEGER NOT NULL REFERENCES clientes(cliente_id),
    data_pedido   DATE NOT NULL,
    categoria     VARCHAR(50) NOT NULL,
    valor_usd     NUMERIC(10,2) NOT NULL,
    status        VARCHAR(20) NOT NULL,
    atualizado_em TIMESTAMP NOT NULL
);
"""


def sujar(categoria: str) -> str:
    """~3% das categorias vêm 'sujas' (caixa/espaços) para a Silver padronizar."""
    if random.random() < 0.03:
        return random.choice([f" {categoria.lower()}", f"{categoria.upper()} ", categoria.lower()])
    return categoria


def inserir(cur, tabela: str, colunas: list[str], linhas: list[tuple], lote: int = 500) -> None:
    for i in range(0, len(linhas), lote):
        parte = linhas[i : i + lote]
        marcadores = ",".join("(" + ",".join(["%s"] * len(colunas)) + ")" for _ in parte)
        params = [v for linha in parte for v in linha]
        cur.execute(f"INSERT INTO {tabela} ({','.join(colunas)}) VALUES {marcadores}", params)


def main() -> None:
    clientes = [
        (i, f"Cliente {i:03d}", random.choice(PAISES), datetime(2025, 12, 1) + timedelta(days=random.randint(0, 60)))
        for i in range(1, 301)
    ]

    pedidos, receita_mes = [], defaultdict(float)
    nomes, pesos = list(CATEGORIAS), [c[0] for c in CATEGORIAS.values()]
    pedido_id, dia = 1, INICIO
    while dia <= FIM:
        base = random.randint(8, 20)
        if dia.weekday() >= 5:
            base = int(base * 1.3)  # fim de semana vende mais
        if dia.month == 11 and dia.day >= 24:
            base *= 3  # Black Friday
        for _ in range(base):
            cat = random.choices(nomes, pesos)[0]
            _, vmin, vmax = CATEGORIAS[cat]
            valor = round(random.uniform(vmin, vmax), 2)
            status = random.choices(["pago", "cancelado", "devolvido"], [90, 7, 3])[0]
            momento = datetime.combine(dia, datetime.min.time()) + timedelta(minutes=random.randint(0, 1439))
            pedidos.append((pedido_id, random.randint(1, 300), dia, sujar(cat), valor, status, momento))
            if status == "pago":
                receita_mes[(dia.strftime("%Y%m"), cat)] += valor
            pedido_id += 1
        dia += timedelta(days=1)

    connector, conn = conectar_cloud_sql()
    try:
        cur = conn.cursor()
        for comando in [c for c in DDL.split(";") if c.strip()]:
            cur.execute(comando)
        inserir(cur, "clientes", ["cliente_id", "nome", "pais", "criado_em"], clientes)
        inserir(
            cur,
            "pedidos",
            ["pedido_id", "cliente_id", "data_pedido", "categoria", "valor_usd", "status", "atualizado_em"],
            pedidos,
        )
        conn.commit()
    finally:
        conn.close()
        connector.close()
    print(f"OK {len(clientes)} clientes e {len(pedidos)} pedidos no Cloud SQL")

    # Metas em BRL: receita real x câmbio aproximado x variação, arredondada em milhares
    saida = Path(__file__).parent / "metas.csv"
    with saida.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ano_mes", "categoria", "meta_brl"])
        for (ano_mes, cat), receita in sorted(receita_mes.items()):
            meta = round(receita * 5.4 * random.uniform(0.85, 1.15), -3)
            w.writerow([int(ano_mes), cat, int(meta)])
    print(f"OK {saida} gerado (importar no Google Sheets)")


if __name__ == "__main__":
    main()
