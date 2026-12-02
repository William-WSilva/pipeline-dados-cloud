"""Executa um arquivo .sql no BigQuery. Uso: python src/run_sql.py sql/02_silver.sql"""
import sys
from pathlib import Path

from google.cloud import bigquery

from comum import BUCKET, PROJECT_ID


def main(arquivo: str) -> None:
    sql = Path(arquivo).read_text(encoding="utf-8")
    sql = sql.replace("__PROJECT__", PROJECT_ID).replace("__BUCKET__", BUCKET)
    job = bigquery.Client(project=PROJECT_ID).query(sql)
    job.result()
    print(f"OK {arquivo} (job {job.job_id})")


if __name__ == "__main__":
    main(sys.argv[1])
