"""add_organization_provisioning_columns

Revision ID: b7c3_org_provisioning
Revises: 4631e76716b9
Create Date: 2026-08-07 20:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7c3_org_provisioning'
down_revision: Union[str, Sequence[str], None] = '4631e76716b9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add status, settings, quotas, created_by_id columns to organizations table."""
    # 1. Add status column with server_default='active' to backfill existing rows
    op.add_column(
        'organizations',
        sa.Column('status', sa.String(50), nullable=False, server_default='active')
    )

    # 2. Add settings column
    op.add_column(
        'organizations',
        sa.Column('settings', sa.JSON(), nullable=True)
    )

    # 3. Add quotas column
    op.add_column(
        'organizations',
        sa.Column('quotas', sa.JSON(), nullable=True)
    )

    # 4. Add created_by_id column and foreign key constraint
    op.add_column(
        'organizations',
        sa.Column('created_by_id', sa.Integer(), nullable=True)
    )
    op.create_foreign_key(
        'fk_organizations_created_by_id_users',
        'organizations', 'users',
        ['created_by_id'], ['id'],
        ondelete='SET NULL'
    )


def downgrade() -> None:
    """Remove created_by_id, quotas, settings, status columns from organizations table."""
    op.drop_constraint('fk_organizations_created_by_id_users', 'organizations', type_='foreignkey')
    op.drop_column('organizations', 'created_by_id')
    op.drop_column('organizations', 'quotas')
    op.drop_column('organizations', 'settings')
    op.drop_column('organizations', 'status')
