"""Pruebas del servidor MCP cafe-db que no necesitan PostgreSQL ni la API."""
import json

import httpx
import psycopg
import pytest
from mcp.server.mcpserver.exceptions import ToolError

from mcp_servers import db_server


@pytest.fixture(autouse=True)
def auditoria_temporal(tmp_path, monkeypatch):
    ruta = tmp_path / "auditoria.jsonl"
    monkeypatch.setattr(db_server, "AUDITORIA", ruta)
    return ruta


def _lineas(ruta):
    return [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines()]


@pytest.mark.parametrize(
    ("sql", "mensaje"),
    [
        ("SELECT 1; DROP TABLE pedidos", "Solo se permite una sentencia por consulta"),
        ("DELETE FROM pedidos", "Solo se permiten consultas SELECT"),
        ("   ", "Solo se permiten consultas SELECT"),
    ],
)
def test_consulta_sql_bloquea_y_audita(sql, mensaje, auditoria_temporal):
    with pytest.raises(ToolError, match=mensaje):
        db_server.consulta_sql(sql=sql)
    (linea,) = _lineas(auditoria_temporal)
    assert linea["herramienta"] == "consulta_sql"
    assert linea["entrada"] == {"sql": sql}
    assert linea["resultado"] == {"error": mensaje}
    assert linea["fecha"]


def test_sin_conexion_da_mensaje_amigable(monkeypatch):
    def falla(*args, **kwargs):
        raise psycopg.OperationalError("connection refused (detalle interno)")

    monkeypatch.setattr(db_server.psycopg, "connect", falla)
    with pytest.raises(ToolError) as exc:
        db_server.listar_tablas()
    assert str(exc.value) == db_server.MSG_SIN_CONEXION


def test_crear_pedido_ok(monkeypatch, auditoria_temporal):
    def post(url, json, timeout):
        assert url.endswith("/pedidos")
        assert json == {"cliente_id": 1, "items": [{"producto_id": 2, "cantidad": 3}]}
        return httpx.Response(201, json={"id": 9, "cliente_id": 1, "estado": "pendiente", "total": 7.5})

    monkeypatch.setattr(db_server.httpx, "post", post)
    pedido = db_server.crear_pedido(cliente_id=1, producto_id=2, cantidad=3)
    assert pedido["id"] == 9
    (linea,) = _lineas(auditoria_temporal)
    assert linea["resultado"]["id"] == 9


def test_crear_pedido_rechazado(monkeypatch):
    monkeypatch.setattr(
        db_server.httpx, "post",
        lambda *a, **k: httpx.Response(409, json={"detail": "Stock insuficiente para producto 2"}),
    )
    with pytest.raises(ToolError, match=r"La API rechazó el pedido \(409\): Stock insuficiente"):
        db_server.crear_pedido(cliente_id=1, producto_id=2, cantidad=3)


def test_prompt_analizar_ventas():
    texto = db_server.analizar_ventas()
    assert "productos más vendidos" in texto
    assert "1." in texto and "2." in texto and "3." in texto
