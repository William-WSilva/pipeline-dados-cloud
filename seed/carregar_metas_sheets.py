"""Escreve seed/metas.csv na planilha de metas (simula o time comercial preenchendo).

Uso (na pasta do projeto): python seed/carregar_metas_sheets.py
Requer a service account como Editor da planilha.
"""
import csv
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from comum import SHEET_ID  # noqa: E402

import gspread  # noqa: E402


def main() -> None:
    arquivo = Path(__file__).parent / "metas.csv"
    with arquivo.open(encoding="utf-8") as f:
        linhas = list(csv.reader(f))
    valores = [linhas[0]] + [[int(a), c, int(m)] for a, c, m in linhas[1:]]

    gc = gspread.service_account(filename=os.environ["GOOGLE_APPLICATION_CREDENTIALS"])
    aba = gc.open_by_key(SHEET_ID).sheet1
    aba.clear()
    aba.update(valores, "A1", value_input_option="RAW")
    aba.update_title("metas")
    aba.freeze(rows=1)
    print(f"OK {len(valores) - 1} metas gravadas na planilha")


if __name__ == "__main__":
    main()
