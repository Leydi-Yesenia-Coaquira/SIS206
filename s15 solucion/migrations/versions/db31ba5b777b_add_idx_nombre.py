"""add_idx_nombre

Revision ID: db31ba5b777b
Revises: d66f3e0f0402
Create Date: 2026-11-23 18:45:37.047554

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'db31ba5b777b'
down_revision: Union[str, Sequence[str], None] = 'd66f3e0f0402'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index('ix_estudiante_nombre', 'estudiante', ['nombre'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_estudiante_nombre', table_name='estudiante')
