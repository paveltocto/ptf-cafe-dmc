"""Pruebas del servidor MCP cafe-contexto (sin Chroma ni modelo de embeddings)."""

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from mcp_servers import rag_server


@pytest.mark.parametrize(("pedida", "usada"), [(4, 4), (0, 1), (-3, 1), (8, 8), (50, 8)])
def test_buscar_codigo_limita_cantidad(monkeypatch, pedida, usada):
    llamadas = []

    def falso(consulta, n):
        llamadas.append((consulta, n))
        return [{"ruta": "app/api.py", "inicio": 1, "fin": 5, "fragmento": "..."}]

    monkeypatch.setattr(rag_server, "buscar", falso)
    res = rag_server.buscar_codigo("pedidos", cantidad=pedida)
    assert llamadas == [("pedidos", usada)]
    assert res[0]["ruta"] == "app/api.py"


def test_buscar_codigo_cantidad_por_defecto(monkeypatch):
    monkeypatch.setattr(rag_server, "buscar", lambda consulta, n: [{"n": n}])
    assert rag_server.buscar_codigo("x") == [{"n": 4}]


def test_runtimeerror_se_convierte_en_toolerror(monkeypatch):
    def falla(consulta, n):
        raise RuntimeError("No hay índice. Ejecuta: poetry run python rag/indexar.py")

    monkeypatch.setattr(rag_server, "buscar", falla)
    with pytest.raises(ToolError, match="No hay índice"):
        rag_server.buscar_codigo("x")
