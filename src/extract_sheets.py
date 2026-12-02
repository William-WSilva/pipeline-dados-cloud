"""Extrai as metas mensais por categoria do Google Sheets -> data lake."""
import os

import gspread

from comum import SHEET_ID, salvar_ndjson


def main() -> None:
    if not SHEET_ID:
        raise RuntimeError("SHEET_ID não configurado")
    gc = gspread.service_account(filename=os.environ["GOOGLE_APPLICATION_CREDENTIALS"])
    aba = gc.open_by_key(SHEET_ID).sheet1
    registros = aba.get_all_records(value_render_option="UNFORMATTED_VALUE")
    salvar_ndjson("sheets_metas", registros)


if __name__ == "__main__":
    main()
