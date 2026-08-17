"""Phase 7A Super Admin RBAC invitations and enum update

Revision ID: 9999e8798fac
Revises: 821b7ec87faa
Create Date: 2026-08-06 22:50:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '9999e8798fac'
down_revision = '821b7ec87faa'
branch_labels = None
depends_on = None


def upgrade():
    # 1. Update Enum type userroleenum in PostgreSQL if it exists
    conn = op.get_bind()
    if conn.dialect.name == 'postgresql':
        for role_val in ['super_admin', 'admin', 'editor', 'publisher', 'analyst', 'owner']:
            conn.execute(sa.text(f"ALTER TYPE userroleenum ADD VALUE IF NOT EXISTS '{role_val}'"))

    # 2. Create invitations table if not exists
    op.create_table(
        'invitations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('organization_id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('role', sa.Enum('super_admin', 'admin', 'editor', 'publisher', 'analyst', 'manager', 'viewer', 'owner', name='userroleenum'), nullable=False),
        sa.Column('token_hash', sa.String(length=255), nullable=False),
        sa.Column('invited_by_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=50), server_default='pending', nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['invited_by_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_invitation_org_email', 'invitations', ['organization_id', 'email'], unique=False)
    op.create_index(op.f('ix_invitations_email'), 'invitations', ['email'], unique=False)
    op.create_index(op.f('ix_invitations_id'), 'invitations', ['id'], unique=False)
    op.create_index(op.f('ix_invitations_token_hash'), 'invitations', ['token_hash'], unique=True)


def downgrade():
    op.drop_index(op.f('ix_invitations_token_hash'), table_name='invitations')
    op.drop_index(op.f('ix_invitations_id'), table_name='invitations')
    op.drop_index(op.f('ix_invitations_email'), table_name='invitations')
    op.drop_index('idx_invitation_org_email', table_name='invitations')
    op.drop_table('invitations')
