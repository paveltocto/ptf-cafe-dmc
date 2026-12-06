"""Acceso a PostgreSQL compartido por los dos contextos (catálogo y pedidos)."""
import os
from collections.abc import Iterator
from typing import Annotated

import psycopg
from fastapi import Depends
from psycopg.rows import dict_row

URL_POR_DEFECTO = "postgresql://cafe:cafe@localhost:5433/cafe"


def url_db() -> str:
    """La URL se cambia con CAFE_DB_URL (las pruebas usan la base cafe_test)."""
    return os.environ.get("CAFE_DB_URL", URL_POR_DEFECTO)


def get_conexion() -> Iterator[psycopg.Connection]:
    """Dependencia de FastAPI: una conexión por petición; se cierra al final."""
    with psycopg.connect(url_db(), row_factory=dict_row) as con:
        yield con


# Tipo reutilizable para inyectar la conexión en los endpoints
Conexion = Annotated[psycopg.Connection, Depends(get_conexion)]