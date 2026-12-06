"""Servidor MCP "cafe-db": consultas de solo lectura sobre PostgreSQL y alta de pedidos.

- Se conecta con el rol cafe_lector (CAFE_LECTOR_URL) en una sesión read_only.
- Los pedidos NO se insertan aquí: se crean por la API (CAFE_API), que valida stock.
- Cada llamada (incluidos los bloqueos) se audita en logs/auditoria.jsonl.

IMPORTANTE: stdout es el canal del protocolo MCP (stdio). Nunca uses print();
todo el logging va a stderr.
"""

import functools
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
import psycopg
from dotenv import load_dotenv
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from psycopg.rows import dict_row

logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("cafe-db")

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

URL_LECTOR = os.environ.get(
    "CAFE_LECTOR_URL", "postgresql://cafe_lector:lector_dev@localhost:5433/cafe"
)
API = os.environ.get("CAFE_API", "http://127.0.0.1:8000").rstrip("/")
AUDITORIA = RAIZ / "logs" / "auditoria.jsonl"
MAX_FILAS = 50
MAX_AUDITORIA = 2000  # caracteres del resultado que se guardan en la auditoría

MSG_SIN_CONEXION = "No hay conexión con PostgreSQL. ¿Corriste 'docker compose up -d'?"

mcp = MCPServer("cafe-db")


# --- Auditoría --------------------------------------------------------------


def _a_texto(valor: Any) -> Any:
    """NUMERIC, fechas y horas como texto; el resto tal cual si es JSON nativo."""
    if valor is None or isinstance(valor, (bool, int, float, str)):
        return valor
    return str(valor)  # Decimal, date, datetime, time, timedelta, UUID...


def _auditar(herramienta: str, entrada: dict, resultado: Any) -> None:
    resumen = json.dumps(resultado, ensure_ascii=False, default=str)
    if len(resumen) > MAX_AUDITORIA:
        resultado = resumen[:MAX_AUDITORIA] + "…(truncado)"
    linea = {
        "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
        "herramienta": herramienta,
        "entrada": entrada,
        "resultado": resultado,
    }
    try:
        AUDITORIA.parent.mkdir(parents=True, exist_ok=True)
        with AUDITORIA.open("a", encoding="utf-8") as f:
            f.write(json.dumps(linea, ensure_ascii=False, default=str) + "\n")
    except OSError:
        log.exception("No se pudo escribir la auditoría en %s", AUDITORIA)


def _auditado(func):
    """Registra entrada y resultado (o el error) de cada llamada a la herramienta."""

    @functools.wraps(func)
    def envoltura(*args, **kwargs):
        entrada = dict(kwargs)
        if args:
            nombres = func.__code__.co_varnames[: func.__code__.co_argcount]
            entrada.update(zip(nombres, args, strict=False))
        try:
            resultado = func(*args, **kwargs)
        except ToolError as e:
            _auditar(func.__name__, entrada, {"error": str(e)})
            raise
        except Exception as e:
            _auditar(func.__name__, entrada, {"error": f"{type(e).__name__}: {e}"})
            raise
        _auditar(func.__name__, entrada, resultado)
        return resultado

    return envoltura


# --- Base de datos ----------------------------------------------------------


def _conectar() -> psycopg.Connection:
    try:
        con = psycopg.connect(
            URL_LECTOR,
            row_factory=dict_row,
            connect_timeout=5,
            options="-c statement_timeout=5000",
        )
    except psycopg.OperationalError as e:
        log.error("Fallo al conectar con PostgreSQL: %s", e)  # el detalle solo al log
        raise ToolError(MSG_SIN_CONEXION) from None
    con.read_only = True
    return con


def _consultar(sql: str, params: tuple = ()) -> list[dict]:
    """Ejecuta una consulta interna (parametrizada) y devuelve todas las filas."""
    with _conectar() as con:
        try:
            return con.execute(sql, params).fetchall()
        except psycopg.Error as e:
            log.error("Error en consulta interna: %s", e)
            raise ToolError(f"La base rechazó la consulta: {_mensaje(e)}") from None


def _mensaje(e: psycopg.Error) -> str:
    return (e.diag.message_primary if e.diag else None) or str(e).strip()


# --- Herramientas -----------------------------------------------------------


@mcp.tool()
@_auditado
def listar_tablas() -> list[str]:
    """Lista las tablas del esquema public de la base CaféDMC, ordenadas por nombre."""
    filas = _consultar(
        "SELECT table_name FROM information_schema.tables"
        " WHERE table_schema = 'public' AND table_type = 'BASE TABLE'"
        " ORDER BY table_name"
    )
    return [f["table_name"] for f in filas]


@mcp.tool()
@_auditado
def describir_tabla(tabla: str) -> list[dict]:
    """Describe las columnas de una tabla del esquema public.

    Args:
        tabla: Nombre de la tabla, por ejemplo "productos".

    Devuelve, por columna: nombre, tipo, si admite nulos y valor por defecto.
    """
    filas = _consultar(
        "SELECT column_name AS columna, data_type AS tipo,"
        " is_nullable = 'YES' AS admite_nulos, column_default AS por_defecto"
        " FROM information_schema.columns"
        " WHERE table_schema = 'public' AND table_name = %s"
        " ORDER BY ordinal_position",
        (tabla,),
    )
    if not filas:
        raise ToolError(f"La tabla '{tabla}' no existe o no tiene columnas visibles")
    return filas


@mcp.tool()
@_auditado
def consulta_sql(sql: str) -> dict:
    """Ejecuta UNA consulta SELECT (o WITH ... SELECT) de solo lectura.

    Args:
        sql: La consulta. Una sola sentencia; se admite un ";" final.

    Devuelve {"columnas", "filas", "truncado"} con como máximo 50 filas.
    NUMERIC y fechas se devuelven como texto. La sesión es de solo lectura y
    cada sentencia tiene un límite de 5 segundos.
    """
    limpia = sql.strip().rstrip(";").strip()
    if ";" in limpia:
        raise ToolError("Solo se permite una sentencia por consulta")
    primera = limpia.split(None, 1)[0].upper() if limpia else ""
    if primera not in ("SELECT", "WITH"):
        raise ToolError("Solo se permiten consultas SELECT")

    with _conectar() as con:
        try:
            cur = con.execute(limpia)
            filas = cur.fetchmany(MAX_FILAS + 1)
        except psycopg.Error as e:
            log.info("Consulta rechazada por la base: %s", e)
            raise ToolError(f"La base rechazó la consulta: {_mensaje(e)}") from None
        columnas = [c.name for c in cur.description] if cur.description else []

    truncado = len(filas) > MAX_FILAS
    filas = [{k: _a_texto(v) for k, v in f.items()} for f in filas[:MAX_FILAS]]
    return {"columnas": columnas, "filas": filas, "truncado": truncado}


@mcp.tool()
@_auditado
def crear_pedido(cliente_id: int, producto_id: int, cantidad: int) -> dict:
    """Crea un pedido de un producto a través de la API de CaféDMC (valida stock).

    Args:
        cliente_id: ID del cliente.
        producto_id: ID del producto.
        cantidad: Unidades (1 a 20).

    Devuelve el pedido creado: id, cliente_id, estado y total.
    """
    cuerpo = {"cliente_id": cliente_id, "items": [{"producto_id": producto_id, "cantidad": cantidad}]}
    try:
        r = httpx.post(f"{API}/pedidos", json=cuerpo, timeout=10)
    except httpx.HTTPError as e:
        log.error("Fallo al llamar a la API %s: %s", API, e)
        raise ToolError(f"No hay conexión con la API en {API}. ¿Está levantada?") from None
    if r.status_code != 201:
        try:
            detalle = r.json().get("detail", r.text)
        except ValueError:
            detalle = r.text
        if not isinstance(detalle, str):
            detalle = json.dumps(detalle, ensure_ascii=False)
        raise ToolError(f"La API rechazó el pedido ({r.status_code}): {detalle}")
    return r.json()


# --- Resource y prompt ------------------------------------------------------


@mcp.resource(
    "esquema://cafe",
    name="esquema",
    description="Tablas, columnas, claves foráneas y CHECK de la base CaféDMC",
    mime_type="text/markdown",
)
def esquema() -> str:
    columnas = _consultar(
        "SELECT c.table_name, c.column_name, c.data_type, c.is_nullable"
        " FROM information_schema.columns c"
        " JOIN information_schema.tables t"
        "   ON t.table_schema = c.table_schema AND t.table_name = c.table_name"
        " WHERE c.table_schema = 'public' AND t.table_type = 'BASE TABLE'"
        " ORDER BY c.table_name, c.ordinal_position"
    )
    restricciones = _consultar(
        "SELECT rel.relname AS tabla, con.conname AS nombre, con.contype AS tipo,"
        " pg_get_constraintdef(con.oid) AS definicion"
        " FROM pg_constraint con"
        " JOIN pg_class rel ON rel.oid = con.conrelid"
        " JOIN pg_namespace ns ON ns.oid = rel.relnamespace"
        " WHERE ns.nspname = 'public' AND con.contype IN ('f', 'c')"
        " ORDER BY rel.relname, con.contype, con.conname"
    )
    tablas: dict[str, list[str]] = {}
    for c in columnas:
        nulo = "" if c["is_nullable"] == "YES" else " NOT NULL"
        tablas.setdefault(c["table_name"], []).append(
            f"- {c['column_name']}: {c['data_type']}{nulo}"
        )
    for r in restricciones:
        etiqueta = "FK" if r["tipo"] == "f" else "CHECK"
        tablas.setdefault(r["tabla"], []).append(
            f"- {etiqueta} {r['nombre']}: {r['definicion']}"
        )
    partes = ["# Esquema de la base CaféDMC"]
    for tabla, lineas in tablas.items():
        partes.append(f"\n## {tabla}\n" + "\n".join(lineas))
    texto = "\n".join(partes) + "\n"
    _auditar("esquema://cafe", {}, {"tablas": list(tablas), "caracteres": len(texto)})
    return texto


@mcp.prompt()
def analizar_ventas(enfoque: str = "productos más vendidos") -> str:
    """Guía de 3 pasos para analizar las ventas de CaféDMC con las herramientas de cafe-db."""
    return (
        f"Analiza las ventas de CaféDMC con este enfoque: {enfoque}.\n\n"
        "1. Lee el recurso esquema://cafe (o usa listar_tablas y describir_tabla) para "
        "entender las tablas pedidos, detalle_pedido, productos, categorias y clientes.\n"
        "2. Con consulta_sql, escribe consultas SELECT (máximo 50 filas) que respondan al "
        "enfoque; excluye los pedidos con estado 'anulado' y agrega con SUM/COUNT.\n"
        "3. Resume los hallazgos en una tabla breve con 3 conclusiones accionables y "
        "muestra las consultas que usaste."
    )


if __name__ == "__main__":
    log.info("cafe-db por stdio (API: %s)", API)
    mcp.run()
