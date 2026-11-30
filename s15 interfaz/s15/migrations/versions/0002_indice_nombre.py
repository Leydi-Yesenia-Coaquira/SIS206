"""Crear índice ix_estudiante_nombre para búsquedas por nombre

Revision ID: 0002_indice
Revises: 0001_email
Create Date: 2026-11-30
"""
from alembic import op

revision = "0002_indice"
down_revision = "0001_email"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_estudiante_nombre", "estudiante", ["nombre"])


def downgrade() -> None:
    op.drop_index("ix_estudiante_nombre", table_name="estudiante")
