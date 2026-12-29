"""add review fields to applications

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-29 15:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '0004'
down_revision: Union[str, Sequence[str], None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('applications', sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('applications', sa.Column('reviewed_by', sa.Integer(), nullable=True))
    op.add_column('applications', sa.Column('review_note', sa.Text(), nullable=True))
    op.create_foreign_key(
        'fk_applications_reviewed_by_users',
        'applications',
        'users',
        ['reviewed_by'],
        ['id'],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('fk_applications_reviewed_by_users', 'applications', type_='foreignkey')
    op.drop_column('applications', 'review_note')
    op.drop_column('applications', 'reviewed_by')
    op.drop_column('applications', 'reviewed_at')
