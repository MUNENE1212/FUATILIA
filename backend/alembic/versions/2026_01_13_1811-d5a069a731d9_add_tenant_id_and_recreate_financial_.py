"""Add tenant_id and recreate financial tables

Revision ID: d5a069a731d9
Revises: add_financial_tracking
Create Date: 2026-01-13 18:11:56.146083

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd5a069a731d9'
down_revision: Union[str, None] = 'add_financial_tracking'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
