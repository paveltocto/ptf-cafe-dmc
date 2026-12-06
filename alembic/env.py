"""Entorno de Alembic: usa la misma URL que la API (variable CAFE_DB_URL)."""
from logging.config import fileConfig

from dotenv import load_dotenv  # ← nueva
from sqlalchemy import create_engine

from alembic import context
from app.db import url_db

load_dotenv()  # ← nueva: lee .env (CAFE_LECTOR_PASSWORD); no pisa variables ya definidas

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)


def url_sqlalchemy() -> str:
    # SQLAlchemy necesita el driver en la URL: postgresql+psycopg://
    return url_db().replace("postgresql://", "postgresql+psycopg://", 1)


def run_migrations_offline() -> None:
    """--sql: genera el SQL sin conectarse (útil para revisarlo)."""
    context.configure(url=url_sqlalchemy(), literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Se conecta a la base y aplica las migraciones en una transacción."""
    engine = create_engine(url_sqlalchemy())
    with engine.connect() as conexion:
        context.configure(connection=conexion)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
