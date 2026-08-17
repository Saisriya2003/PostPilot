"""Phase 7C.0 Add must_change_password to users table

Revision ID: a7c0_add_must_change_password
Revises: 9999e8798fac
Create Date: 2026-08-07 17:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a7c0_must_change_password'
down_revision = '9999e8798fac'
branch_labels = None
depends_on = None


def upgrade():
    # Check if column already exists before adding
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    columns = [c['name'] for c in inspector.get_columns('users')]
    if 'must_change_password' not in columns:
        op.add_column(
            'users',
            sa.Column('must_change_password', sa.Boolean(), server_default=sa.text('false'), nullable=False)
        )


def downgrade():
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    columns = [c['name'] for c in inspector.get_columns('users')]
    if 'must_change_password' in columns:
        op.drop_column('users', 'must_change_password')
