import unittest
import os
from sqlalchemy import text
from app.database.connection import get_db, init_session_factory, SessionLocal
from app.models.base import User, Organization, TeamMember, SocialAccount, Post, Media, Notification, Schedule, AuditLog, Platform
from scripts.reset_development_database import reset_development_database, verify_development_environment


class TestPhase7C71Reset(unittest.TestCase):
    def setUp(self):
        SessionFactory = init_session_factory()
        self.db = SessionFactory()
        os.environ["APP_ENV"] = "development"

    def tearDown(self):
        self.db.close()

    def test_1_development_safety_check(self):
        """Verify safety check aborts if APP_ENV is production."""
        os.environ["APP_ENV"] = "production"
        with self.assertRaises(SystemExit):
            verify_development_environment()
        os.environ["APP_ENV"] = "development"

    def test_2_reset_database_clears_tenant_data(self):
        """Verify reset clears organizations, team members, social accounts, and posts."""
        res = reset_development_database(preserve_super_admin=False, db=self.db)
        self.assertEqual(res["org_count"], 0)
        self.assertEqual(res["team_count"], 0)
        self.assertEqual(res["account_count"], 0)
        self.assertEqual(res["post_count"], 0)
        self.assertEqual(res["media_count"], 0)
        self.assertEqual(res["notif_count"], 0)
        self.assertEqual(res["sched_count"], 0)
        self.assertEqual(res["user_count"], 1)

    def test_3_super_admin_uniqueness_and_invariant(self):
        """Verify root invariant: exactly ONE Super Admin exists after reset."""
        reset_development_database(preserve_super_admin=False, db=self.db)
        sa_count = self.db.query(User).filter(User.is_superuser == True).count()
        self.assertEqual(sa_count, 1)

    def test_4_lookup_tables_preserved(self):
        """Verify platforms lookup table and alembic_version are preserved."""
        reset_development_database(preserve_super_admin=False, db=self.db)
        platform_count = self.db.query(Platform).count()
        self.assertGreater(platform_count, 0)

        alembic_res = self.db.execute(text("SELECT version_num FROM alembic_version")).fetchone()
        self.assertIsNotNone(alembic_res)

    def test_5_preserve_super_admin_mode(self):
        """Verify Mode B (--preserve-super-admin) preserves existing Super Admin."""
        res1 = reset_development_database(preserve_super_admin=False, db=self.db)
        initial_sa_id = res1["super_admin"].id

        res2 = reset_development_database(preserve_super_admin=True, db=self.db)
        self.assertEqual(res2["super_admin"].id, initial_sa_id)
        self.assertEqual(res2["org_count"], 0)


if __name__ == "__main__":
    unittest.main()
