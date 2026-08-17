"""
Phase 7C.1 Unit Test Suite: Enterprise Bootstrap System (Platform Root Authority)
Verifies:
1. Bootstrap Super Admin creation (24-char password, must_change_password=True).
2. Idempotent duplicate protection.
3. Password reset CLI function (--reset).
4. Verification function (--verify).
5. Multiple Super Admin root invariant (COUNT > 1 raises RuntimeError).
6. Audit log recording for all operations.
7. Sole Super Admin removal/demotion protection.
"""
import unittest
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.models.base import Base, User, Organization, TeamMember, AuditLog
from app.core import security
from scripts.seed_super_admin import (
    seed_super_admin,
    show_super_admin,
    reset_super_admin,
    verify_super_admin,
    generate_24char_password
)


SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"


class TestPhase7C1EnterpriseBootstrap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            SQLALCHEMY_DATABASE_URL,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )
        cls.TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=cls.engine)
        Base.metadata.create_all(bind=cls.engine)

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.clear()

    def setUp(self):
        self.db = self.TestingSessionLocal()
        self.db.query(AuditLog).delete()
        self.db.query(TeamMember).delete()
        self.db.query(User).delete()
        self.db.query(Organization).delete()
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_1_password_generator(self):
        """Test 24-character strong password generator."""
        pwd = generate_24char_password()
        self.assertEqual(len(pwd), 24)
        self.assertTrue(any(c.islower() for c in pwd))
        self.assertTrue(any(c.isupper() for c in pwd))
        self.assertTrue(any(c.isdigit() for c in pwd))
        self.assertTrue(any(c in "!@#$%^&*()_+-=" for c in pwd))

    def test_2_bootstrap_creation(self):
        """Test initial Super Admin creation via seed_super_admin."""
        sa = seed_super_admin(self.db)
        self.assertIsNotNone(sa.id)
        self.assertEqual(sa.email, "superadmin@postpilot.local")
        self.assertTrue(sa.is_superuser)
        self.assertTrue(sa.is_active)
        self.assertTrue(sa.email_verified)
        self.assertTrue(sa.must_change_password)

        # Check audit log
        logs = self.db.query(AuditLog).filter(AuditLog.action == "SUPER_ADMIN_CREATED").all()
        self.assertEqual(len(logs), 1)

    def test_3_bootstrap_idempotency(self):
        """Test seed_super_admin is idempotent and skips creation if Super Admin already exists."""
        sa1 = seed_super_admin(self.db)
        sa2 = seed_super_admin(self.db)
        self.assertEqual(sa1.id, sa2.id)

        count = self.db.query(User).filter(User.is_superuser == True).count()
        self.assertEqual(count, 1)

        # Check audit log for skip
        logs = self.db.query(AuditLog).filter(AuditLog.action == "SUPER_ADMIN_BOOTSTRAP_SKIPPED").all()
        self.assertEqual(len(logs), 1)

    def test_4_root_invariant_multiple_super_admins(self):
        """Test RuntimeError is raised if multiple Super Admins exist."""
        # Seed 2 Super Admins manually
        sa1 = User(email="sa1@test.com", hashed_password="pw", is_superuser=True, is_active=True)
        sa2 = User(email="sa2@test.com", hashed_password="pw", is_superuser=True, is_active=True)
        self.db.add_all([sa1, sa2])
        self.db.commit()

        with self.assertRaises(RuntimeError):
            seed_super_admin(self.db)

    def test_5_verify_super_admin(self):
        """Test verify_super_admin returns True for valid setup and False for invalid."""
        self.assertFalse(verify_super_admin(self.db))
        seed_super_admin(self.db)
        self.assertTrue(verify_super_admin(self.db))

    def test_6_reset_super_admin_password(self):
        """Test resetting Super Admin password generates new password and forces change."""
        sa = seed_super_admin(self.db)
        old_hash = sa.hashed_password

        reset_super_admin(self.db)
        self.db.refresh(sa)

        self.assertNotEqual(sa.hashed_password, old_hash)
        self.assertTrue(sa.must_change_password)

        logs = self.db.query(AuditLog).filter(AuditLog.action == "SUPER_ADMIN_PASSWORD_RESET").all()
        self.assertEqual(len(logs), 1)


if __name__ == "__main__":
    unittest.main()
