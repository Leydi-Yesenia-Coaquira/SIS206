"""Agregar columna email opcional a estudiante

Revision ID: 0001_email
Revises:
Create Date: 2026-11-30
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_email"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # nullable=True: los estudiantes que ya existen quedan con email NULL, sin perder datos.
    op.add_column("estudiante", sa.Column("email", sa.String(150), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("estudiante") as batch:
        batch.drop_column("email")
