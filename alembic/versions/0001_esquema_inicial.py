"""esquema inicial

Revision ID: 0001
Revises: 
Create Date: 2026-12-05 22:57:54.397262

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '0001'
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "categorias",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("nombre", sa.Text, nullable=False, unique=True),
    )
    op.create_table(
        "productos",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("nombre", sa.Text, nullable=False, unique=True),
        sa.Column("categoria_id", sa.Integer, sa.ForeignKey("categorias.id"), nullable=False),
        sa.Column("precio", sa.Numeric(10, 2), nullable=False),
        sa.Column("stock", sa.Integer, nullable=False, server_default="0"),
        sa.Column("activo", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.CheckConstraint("precio > 0", name="ck_productos_precio"),
        sa.CheckConstraint("stock >= 0", name="ck_productos_stock"),
    )
    # --- Contexto PEDIDOS ---
    op.create_table(
        "clientes",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("nombre", sa.Text, nullable=False),
        sa.Column("email", sa.Text, nullable=False, unique=True),
    )
    op.create_table(
        "pedidos",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("cliente_id", sa.Integer, sa.ForeignKey("clientes.id"), nullable=False),
        sa.Column("fecha", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("estado", sa.Text, nullable=False, server_default="pendiente"),
        sa.Column("total", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.CheckConstraint("estado IN ('pendiente', 'pagado', 'entregado', 'anulado')",
                           name="ck_pedidos_estado"),
    )
    op.create_table(
        "detalle_pedido",
        sa.Column("id", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("pedido_id", sa.Integer,
                  sa.ForeignKey("pedidos.id", ondelete="CASCADE"), nullable=False),
        sa.Column("producto_id", sa.Integer, sa.ForeignKey("productos.id"), nullable=False),
        sa.Column("cantidad", sa.Integer, nullable=False),
        sa.Column("precio_unitario", sa.Numeric(10, 2), nullable=False),
        sa.CheckConstraint("cantidad > 0", name="ck_detalle_cantidad"),
    )
    op.create_index("idx_productos_categoria", "productos", ["categoria_id"])
    op.create_index("idx_pedidos_cliente", "pedidos", ["cliente_id"])
    op.create_index("idx_detalle_pedido", "detalle_pedido", ["pedido_id"])


def downgrade() -> None:
    """Downgrade schema."""
    # Orden inverso: primero las tablas que dependen de otras (los índices caen con su tabla)
    for tabla in ["detalle_pedido", "pedidos", "clientes", "productos", "categorias"]:
        op.drop_table(tabla)
