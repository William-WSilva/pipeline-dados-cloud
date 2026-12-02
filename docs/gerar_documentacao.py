"""Gera docs/documentacao.html (arquivo único) a partir do modelo, embutindo o diagrama e o print do grafo.

Uso, na raiz do projeto: python docs/gerar_documentacao.py
"""
import base64
from pathlib import Path

DOCS = Path(__file__).parent

modelo = (DOCS / "documentacao_modelo.html").read_text(encoding="utf-8")
svg = (DOCS / "arquitetura.svg").read_text(encoding="utf-8")
grafo = base64.b64encode((DOCS / "grafo.png").read_bytes()).decode()
cambio = (DOCS / "cambio_dia_vs_fixo.svg").read_text(encoding="utf-8")

html = modelo.replace("{{SVG}}", svg).replace("{{GRAFO}}", grafo).replace("{{CAMBIO}}", cambio)
assert "{{" not in html, "placeholder sem substituir"
(DOCS / "documentacao.html").write_text(html, encoding="utf-8", newline="\n")
print(f"OK docs/documentacao.html ({len(html) // 1024} KB)")
