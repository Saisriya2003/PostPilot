"""repair_userroleenum

Revision ID: c7a_repair_userroleenum
Revises: b7c3_org_provisioning
Create Date: 2026-08-07 22:35:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c7a_repair_userroleenum'
down_revision: Union[str, Sequence[str], None] = 'b7c3_org_provisioning'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Safely migrate userroleenum in PostgreSQL from legacy labels to application standard."""
    conn = op.get_bind()
    if conn.dialect.name == 'postgresql':
        # 1. Rename old enum type
        op.execute("ALTER TYPE userroleenum RENAME TO userroleenum_old;")

        # 2. Create new enum type
        op.execute("CREATE TYPE userroleenum AS ENUM ('super_admin', 'admin', 'editor', 'publisher', 'analyst');")

        # 3. Alter team_members.role column with value mapping
        op.execute("""
            ALTER TABLE team_members
            ALTER COLUMN role TYPE userroleenum
            USING (
                CASE role::text
                    WHEN 'ADMIN' THEN 'admin'
                    WHEN 'admin' THEN 'admin'
                    WHEN 'EDITOR' THEN 'editor'
                    WHEN 'editor' THEN 'editor'
                    WHEN 'VIEWER' THEN 'analyst'
                    WHEN 'analyst' THEN 'analyst'
                    WHEN 'MANAGER' THEN 'publisher'
                    WHEN 'publisher' THEN 'publisher'
                    WHEN 'super_admin' THEN 'super_admin'
                    WHEN 'owner' THEN 'admin'
                    ELSE 'admin'
                END
            )::userroleenum;
        """)

        # 4. Alter invitations.role column with value mapping (if invitations table exists)
        op.execute("""
            ALTER TABLE invitations
            ALTER COLUMN role TYPE userroleenum
            USING (
                CASE role::text
                    WHEN 'ADMIN' THEN 'admin'
                    WHEN 'admin' THEN 'admin'
                    WHEN 'EDITOR' THEN 'editor'
                    WHEN 'editor' THEN 'editor'
                    WHEN 'VIEWER' THEN 'analyst'
                    WHEN 'analyst' THEN 'analyst'
                    WHEN 'MANAGER' THEN 'publisher'
                    WHEN 'publisher' THEN 'publisher'
                    WHEN 'super_admin' THEN 'super_admin'
                    WHEN 'owner' THEN 'admin'
                    ELSE 'admin'
                END
            )::userroleenum;
        """)

        # 5. Drop old enum type
        op.execute("DROP TYPE userroleenum_old;")


def downgrade() -> None:
    """Revert userroleenum back to legacy labels."""
    conn = op.get_bind()
    if conn.dialect.name == 'postgresql':
        op.execute("ALTER TYPE userroleenum RENAME TO userroleenum_new;")
        op.execute("CREATE TYPE userroleenum AS ENUM ('ADMIN', 'MANAGER', 'EDITOR', 'VIEWER');")

        op.execute("""
            ALTER TABLE team_members
            ALTER COLUMN role TYPE userroleenum
            USING (
                CASE role::text
                    WHEN 'admin' THEN 'ADMIN'
                    WHEN 'editor' THEN 'EDITOR'
                    WHEN 'publisher' THEN 'MANAGER'
                    WHEN 'analyst' THEN 'VIEWER'
                    WHEN 'super_admin' THEN 'ADMIN'
                    ELSE 'ADMIN'
                END
            )::userroleenum;
        """)

        op.execute("""
            ALTER TABLE invitations
            ALTER COLUMN role TYPE userroleenum
            USING (
                CASE role::text
                    WHEN 'admin' THEN 'ADMIN'
                    WHEN 'editor' THEN 'EDITOR'
                    WHEN 'publisher' THEN 'MANAGER'
                    WHEN 'analyst' THEN 'VIEWER'
                    WHEN 'super_admin' THEN 'ADMIN'
                    ELSE 'ADMIN'
                END
            )::userroleenum;
        """)

        op.execute("DROP TYPE userroleenum_new;")
