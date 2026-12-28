"""baseline database schema

Revision ID: bafc0b5fab33
Revises: 
Create Date: 2026-12-28 20:26:26.096457
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'bafc0b5fab33'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
