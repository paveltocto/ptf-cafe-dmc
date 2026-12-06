"""Base de pruebas cafe_test: misma instancia de PostgreSQL, base separada.

Se crea una vez por sesión de pytest aplicando las migraciones (igual que en
producción) y se vuelve a sembrar antes de cada prueba. Nunca toca la base cafe.
"""
import os

import psycopg
import pytest
from alembic.config import Config
from fastapi.testclient import TestClient

from alembic import command
from app.db import url_db
from app.main import app
from scripts.sembrar_datos import sembrar


@pytest.fixture(scope="session")
def alembic_cfg():
    return Config("alembic.ini")


@pytest.fixture(scope="session")
def base_test(alembic_cfg):
    url_principal = url_db()
    url_test = url_principal.rsplit("/", 1)[0] + "/cafe_test"
    # CREATE DATABASE no puede ir dentro de una transacción: autocommit
    with psycopg.connect(url_principal, autocommit=True) as con:
        con.execute("DROP DATABASE IF EXISTS cafe_test WITH (FORCE)")
        con.execute("CREATE DATABASE cafe_test")
    os.environ["CAFE_DB_URL"] = url_test  # desde aquí la API y Alembic usan cafe_test
    command.upgrade(alembic_cfg, "head")
    yield url_test
    os.environ["CAFE_DB_URL"] = url_principal


@pytest.fixture()
def cliente(base_test):
    sembrar(base_test, reset=True)  # datos frescos: IDs 1..8, stock original
    return TestClient(app)