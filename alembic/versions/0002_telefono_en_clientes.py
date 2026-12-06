"""telefono en clientes

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-05 23:46:13.471390

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '0002'
down_revision: str | Sequence[str] | None = '0001'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("clientes", sa.Column("telefono", sa.Text, nullable=True))



def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("clientes", "telefono")
