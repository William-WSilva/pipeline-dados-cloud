"""Extrai a cotação PTAX do dólar (venda) da API SGS do Banco Central -> data lake."""
import time
from datetime import date

import requests

from comum import salvar_ndjson

URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados"
DATA_INICIAL = "15/12/2025"  # um pouco antes dos pedidos, para cobrir 01/01 (feriado)


def main() -> None:
    params = {
        "formato": "json",
        "dataInicial": DATA_INICIAL,
        "dataFinal": date.today().strftime("%d/%m/%Y"),
    }
    headers = {"Accept": "application/json", "User-Agent": "pipeline-dados-cloud/1.0"}
    for tentativa in range(1, 4):
        try:
            r = requests.get(URL, params=params, headers=headers, timeout=60)
            r.raise_for_status()
            dados = r.json()  # [{"data": "02/01/2026", "valor": "5.4321"}, ...]
            break
        except Exception as erro:  # noqa: BLE001
            print(f"Tentativa {tentativa} falhou: {erro}")
            if tentativa == 3:
                raise
            time.sleep(5 * tentativa)
    salvar_ndjson("api_ptax", dados)


if __name__ == "__main__":
    main()
