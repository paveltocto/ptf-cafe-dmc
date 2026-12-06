"""rol de solo lectura

Crea el rol cafe_lector (si no existe) con permisos de solo lectura sobre las
tablas de negocio. La clave sale de CAFE_LECTOR_PASSWORD (por defecto lector_dev).

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-06 10:56:29.343609

"""
import os
import re
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '0004'
down_revision: str | Sequence[str] | None = '0003'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PATRON_CLAVE = re.compile(r"[A-Za-z0-9_]{8,64}")


def _clave_lector() -> str:
    clave = os.environ.get("CAFE_LECTOR_PASSWORD", "lector_dev")
    if not PATRON_CLAVE.fullmatch(clave):
        raise ValueError(
            "CAFE_LECTOR_PASSWORD debe tener entre 8 y 64 caracteres [A-Za-z0-9_]"
        )
    return clave


def upgrade() -> None:
    # CREATE ROLE no admite parámetros enlazados: la clave viaja como parámetro
    # a una variable de sesión local a la transacción y el bloque DO la lee con
    # current_setting() y la cita con format('%L').
    op.execute(
        sa.text("SELECT set_config('cafe.lector_password', :clave, true)").bindparams(
            clave=_clave_lector()
        )
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cafe_lector') THEN
                EXECUTE format(
                    'CREATE ROLE cafe_lector LOGIN PASSWORD %L',
                    current_setting('cafe.lector_password')
                );
            END IF;
        END
        $$
        """
    )
    op.execute("SELECT set_config('cafe.lector_password', '', true)")

    op.execute("ALTER ROLE cafe_lector SET default_transaction_read_only = on")
    op.execute(
        """
        DO $$
        BEGIN
            EXECUTE format('GRANT CONNECT ON DATABASE %I TO cafe_lector', current_database());
        END
        $$
        """
    )
    op.execute("GRANT USAGE ON SCHEMA public TO cafe_lector")
    # Solo las tablas de negocio; alembic_version queda fuera a propósito.
    op.execute(
        "GRANT SELECT ON TABLE categorias, productos, clientes, pedidos, detalle_pedido "
        "TO cafe_lector"
    )


def downgrade() -> None:
    # El rol es de toda la instancia (otras bases pueden usarlo): no se borra,
    # solo se le retira lo que concedió esta migración.
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cafe_lector') THEN
                REVOKE SELECT ON TABLE categorias, productos, clientes, pedidos, detalle_pedido
                    FROM cafe_lector;
                REVOKE USAGE ON SCHEMA public FROM cafe_lector;
                EXECUTE format('REVOKE CONNECT ON DATABASE %I FROM cafe_lector', current_database());
                ALTER ROLE cafe_lector RESET default_transaction_read_only;
            END IF;
        END
        $$
        """
    )
