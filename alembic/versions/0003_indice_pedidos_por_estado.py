"""indice pedidos por estado

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-06 10:29:21.063693

"""
from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '0003'
down_revision: str | Sequence[str] | None = '0002'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index("idx_pedidos_estado", "pedidos", ["estado"])


def downgrade() -> None:
    op.drop_index("idx_pedidos_estado", table_name="pedidos")