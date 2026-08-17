"""change_avatar_url_to_text

Revision ID: 821b7ec87faa
Revises: 
Create Date: 2026-08-05 17:24:20.838147

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '821b7ec87faa'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema: Change social_accounts.avatar_url from VARCHAR(500) to TEXT."""
    op.alter_column(
        'social_accounts',
        'avatar_url',
        type_=sa.Text(),
        existing_type=sa.String(length=500),
        existing_nullable=True
    )


def downgrade() -> None:
    """
    Downgrade schema: Change social_accounts.avatar_url from TEXT back to VARCHAR(500).
    
    IMPORTANT DOWNGRADE SAFETY NOTE:
    Values in avatar_url longer than 500 characters will prevent database downgrade or fail
    unless explicitly truncated beforehand. Production data is NOT automatically truncated here.
    """
    op.alter_column(
        'social_accounts',
        'avatar_url',
        type_=sa.String(length=500),
        existing_type=sa.Text(),
        existing_nullable=True
    )
