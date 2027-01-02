"""add configuration, warranty and addons to order_items

Revision ID: 0008
Revises: 0007
Create Date: 2027-01-02 10:22:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0008'
down_revision: Union[str, Sequence[str], None] = '0007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    addons_type = sa.JSON().with_variant(postgresql.JSONB(), 'postgresql')
    op.add_column('order_items', sa.Column('configuration', sa.String(length=120), server_default='', nullable=False))
    op.add_column('order_items', sa.Column('warranty', sa.String(length=40), server_default='', nullable=False))
    op.add_column('order_items', sa.Column('addons', addons_type, server_default=sa.text("'[]'::jsonb"), nullable=False))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('order_items', 'addons')
    op.drop_column('order_items', 'warranty')
    op.drop_column('order_items', 'configuration')
