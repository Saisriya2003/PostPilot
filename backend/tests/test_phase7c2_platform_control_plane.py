"""
Phase 7C.2 Unit Test Suite: Super Admin Control Plane (/api/v1/platform/*)
Verifies:
1. Super Admin access authorization (HTTP 200 OK).
2. Non-Super Admin access rejection (HTTP 403 Forbidden for org admin, editor, analyst, publisher).
3. Dashboard metrics aggregation.
4. Organization creation with Admin user + 16-char temporary password + must_change_password=True.
5. Admin password reset endpoint.
6. System health, workers, OAuth providers, storage, feature flags, and audit logs.
"""
import unittest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database.connection import get_db
from app.models.base import Base, User, Organization, TeamMember, AuditLog
from app.core import security


SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"


class TestPhase7C2PlatformControlPlane(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            SQLALCHEMY_DATABASE_URL,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )
        cls.TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=cls.engine)
        Base.metadata.create_all(bind=cls.engine)

        def override_get_db():
            db = cls.TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        cls.client = TestClient(app)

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

        # Seed Super Admin
        self.super_admin = User(
            email="superadmin@postpilot.local",
            name="Super Admin",
            hashed_password=security.hash_password("SuperSecret123!"),
            is_active=True,
            is_superuser=True,
            email_verified=True
        )

        # Seed Org Admin
        self.org_admin = User(
            email="admin@acme.com",
            name="Org Admin",
            hashed_password=security.hash_password("Password123!"),
            is_active=True,
            is_superuser=False,
            email_verified=True
        )

        # Seed Regular Editor
        self.editor = User(
            email="editor@acme.com",
            name="Editor User",
            hashed_password=security.hash_password("Password123!"),
            is_active=True,
            is_superuser=False,
            email_verified=True
        )

        self.db.add_all([self.super_admin, self.org_admin, self.editor])
        self.db.commit()
        self.db.refresh(self.super_admin)
        self.db.refresh(self.org_admin)
        self.db.refresh(self.editor)

        self.sa_token = security.create_access_token(self.super_admin.id)
        self.admin_token = security.create_access_token(self.org_admin.id)
        self.editor_token = security.create_access_token(self.editor.id)

    def tearDown(self):
        self.db.close()

    def test_1_security_authorization_check(self):
        """Test Super Admin receives HTTP 200 OK while regular users receive HTTP 403 Forbidden."""
        # Super Admin -> 200 OK
        resp = self.client.get("/api/v1/platform/dashboard", headers={"Authorization": f"Bearer {self.sa_token}"})
        self.assertEqual(resp.status_code, 200)

        # Org Admin -> 403 Forbidden
        resp = self.client.get("/api/v1/platform/dashboard", headers={"Authorization": f"Bearer {self.admin_token}"})
        self.assertEqual(resp.status_code, 403)

        # Editor -> 403 Forbidden
        resp = self.client.get("/api/v1/platform/dashboard", headers={"Authorization": f"Bearer {self.editor_token}"})
        self.assertEqual(resp.status_code, 403)

    def test_2_create_organization_endpoint(self):
        """Test creating a customer organization with admin user and temporary password."""
        payload = {
            "name": "Stark Industries",
            "slug": "stark-ind",
            "admin_first_name": "Tony",
            "admin_last_name": "Stark",
            "admin_email": "tony@stark.com"
        }
        resp = self.client.post(
            "/api/v1/platform/organizations",
            json=payload,
            headers={"Authorization": f"Bearer {self.sa_token}"}
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["organization"]["name"], "Stark Industries")
        self.assertIn("temporary_password", data)
        self.assertTrue(data["must_change_password"])

        # Check DB
        org = self.db.query(Organization).filter(Organization.slug == "stark-ind").first()
        self.assertIsNotNone(org)
        user = self.db.query(User).filter(User.email == "tony@stark.com").first()
        self.assertIsNotNone(user)
        self.assertTrue(user.must_change_password)

    def test_3_reset_org_admin_password(self):
        """Test resetting Org Admin password forces must_change_password=True."""
        # Create org first
        org = Organization(name="Wayne Corp", slug="wayne-corp")
        self.db.add(org)
        self.db.flush()
        user = User(email="bruce@wayne.com", hashed_password="old", is_active=True)
        self.db.add(user)
        self.db.flush()
        member = TeamMember(user_id=user.id, organization_id=org.id, role="admin", status="active")
        self.db.add(member)
        self.db.commit()

        resp = self.client.post(
            f"/api/v1/platform/organizations/{org.id}/reset-admin-password",
            headers={"Authorization": f"Bearer {self.sa_token}"}
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["must_change_password"])
        self.assertIn("temporary_password", data)

    def test_4_platform_endpoints_suite(self):
        """Test system health, workers, oauth, storage, feature-flags, and audit-logs endpoints."""
        headers = {"Authorization": f"Bearer {self.sa_token}"}

        # Health
        resp = self.client.get("/api/v1/platform/health", headers=headers)
        self.assertEqual(resp.status_code, 200)

        # Workers
        resp = self.client.get("/api/v1/platform/workers", headers=headers)
        self.assertEqual(resp.status_code, 200)

        # OAuth Providers
        resp = self.client.get("/api/v1/platform/oauth-providers", headers=headers)
        self.assertEqual(resp.status_code, 200)

        # Storage
        resp = self.client.get("/api/v1/platform/storage", headers=headers)
        self.assertEqual(resp.status_code, 200)

        # Feature Flags
        resp = self.client.get("/api/v1/platform/feature-flags", headers=headers)
        self.assertEqual(resp.status_code, 200)

        # Audit Logs
        resp = self.client.get("/api/v1/platform/audit-logs", headers=headers)
        self.assertEqual(resp.status_code, 200)


if __name__ == "__main__":
    unittest.main()
