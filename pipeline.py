"""Roda o pipeline completo localmente, em sequência (no GitHub Actions cada etapa é um job)."""
import subprocess
import sys

ETAPAS = [
    ["src/extract_api.py"],
    ["src/extract_sql.py"],
    ["src/extract_sheets.py"],
    ["src/run_sql.py", "sql/01_bronze.sql"],
    ["src/run_sql.py", "sql/02_silver.sql"],
    ["src/run_sql.py", "sql/03_gold.sql"],
]

for etapa in ETAPAS:
    print(f"\n=== {' '.join(etapa)} ===")
    subprocess.run([sys.executable, *etapa], check=True)
print("\nPipeline concluído.")
