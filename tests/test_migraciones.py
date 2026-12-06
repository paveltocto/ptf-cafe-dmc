"""Cada migración debe poder aplicarse y revertirse."""
from alembic import command


def test_migraciones_ida_y_vuelta(base_test, alembic_cfg):
    command.downgrade(alembic_cfg, "base")  # deshace todas (ejecuta cada downgrade)
    command.upgrade(alembic_cfg, "head")    # y las vuelve a aplicar