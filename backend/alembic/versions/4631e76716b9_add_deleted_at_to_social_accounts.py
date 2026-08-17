"""add_deleted_at_to_social_accounts

Revision ID: 4631e76716b9
Revises: 821b7ec87faa
Create Date: 2026-08-05 17:49:17.904077

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4631e76716b9'
down_revision: Union[str, Sequence[str], None] = 'a7c0_must_change_password'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add deleted_at column to social_accounts table."""
    op.add_column('social_accounts', sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))
    op.create_index(op.f('ix_social_accounts_deleted_at'), 'social_accounts', ['deleted_at'], unique=False)


def downgrade() -> None:
    """Remove deleted_at column from social_accounts table."""
    op.drop_index(op.f('ix_social_accounts_deleted_at'), table_name='social_accounts')
    op.drop_column('social_accounts', 'deleted_at')
