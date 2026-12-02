"""Configuração e funções comuns a todas as etapas do pipeline."""
import json
import os
from datetime import date

from dotenv import load_dotenv

load_dotenv()

PROJECT_ID = os.environ["PROJECT_ID"]
REGION = os.getenv("REGION", "us-central1")
BUCKET = os.environ["BUCKET"]
SQL_INSTANCE = os.getenv("SQL_INSTANCE", "vendas-pg")
DB_NAME = os.getenv("DB_NAME", "vendas")
DB_USER = os.getenv("DB_USER", "app")
DB_PASS = os.getenv("DB_PASS", "")
SHEET_ID = os.getenv("SHEET_ID", "")
DATA_CARGA = os.getenv("DATA_CARGA") or date.today().isoformat()


def salvar_ndjson(fonte: str, registros: list[dict], nome: str = "dados.json") -> None:
    """Grava os registros no data lake: gs://BUCKET/raw/<fonte>/data_carga=AAAA-MM-DD/<nome>."""
    from google.cloud import storage

    if not registros:
        raise RuntimeError(f"{fonte}: nenhum registro extraído")
    conteudo = "\n".join(json.dumps(r, ensure_ascii=False, default=str) for r in registros)
    caminho = f"raw/{fonte}/data_carga={DATA_CARGA}/{nome}"
    storage.Client(project=PROJECT_ID).bucket(BUCKET).blob(caminho).upload_from_string(
        conteudo, content_type="application/x-ndjson"
    )
    print(f"OK gs://{BUCKET}/{caminho} ({len(registros)} linhas)")


def conectar_cloud_sql():
    """Conecta no Cloud SQL pelo Cloud SQL Python Connector (IAM, sem liberar IP)."""
    from google.cloud.sql.connector import Connector

    connector = Connector()
    conn = connector.connect(
        f"{PROJECT_ID}:{REGION}:{SQL_INSTANCE}",
        "pg8000",
        user=DB_USER,
        password=DB_PASS,
        db=DB_NAME,
    )
    return connector, conn
