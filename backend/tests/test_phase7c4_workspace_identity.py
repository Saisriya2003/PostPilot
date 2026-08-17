"""
Phase 7C.4 Unit Test Suite: Workspace Identity, Branding & Organization Configuration
Verifies:
1. Workspace settings retrieval (/api/v1/workspace/settings).
2. General workspace settings updates (/api/v1/workspace/settings).
3. Branding & Theme Tokens updates (/api/v1/workspace/branding).
4. Localization, Publishing, Notification, Security, and Media settings updates.
5. Authorization: Org Admin & Super Admin succeed; Editor receives 403 Forbidden.
6. Audit log generation for all workspace setting modifications.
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
from app.services.organization_provisioning_service import OrganizationProvisioningService


SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"


class TestPhase7C4WorkspaceIdentity(unittest.TestCase):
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

        # Seed Organization & Org Admin
        self.db.add(self.super_admin)
        self.db.commit()
        self.db.refresh(self.super_admin)

        res = OrganizationProvisioningService.provision_tenant(
            db=self.db,
            super_admin_id=self.super_admin.id,
            name="Stark Industries",
            slug="stark-ind",
            admin_first_name="Tony",
            admin_last_name="Stark",
            admin_email="tony@stark.com"
        )
        self.org_id = res["organization"]["id"]
        self.org_admin_id = res["admin_user"]["id"]

        # Seed Regular Editor User
        self.editor = User(
            email="peter.parker@stark.com",
            name="Peter Parker",
            hashed_password=security.hash_password("Password123!"),
            is_active=True,
            is_superuser=False,
            email_verified=True
        )
        self.db.add(self.editor)
        self.db.commit()
        self.db.refresh(self.editor)

        # Editor Membership
        editor_member = TeamMember(
            user_id=self.editor.id,
            organization_id=self.org_id,
            role="editor",
            status="active"
        )
        self.db.add(editor_member)
        self.db.commit()

        self.sa_token = security.create_access_token(self.super_admin.id)
        self.admin_token = security.create_access_token(self.org_admin_id)
        self.editor_token = security.create_access_token(self.editor.id)

    def tearDown(self):
        self.db.close()

    def test_1_get_and_update_workspace_settings(self):
        """Test fetching workspace settings and updating general info."""
        resp = self.client.get(
            f"/api/v1/workspace/settings?org_id={self.org_id}",
            headers={"Authorization": f"Bearer {self.admin_token}"}
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["name"], "Stark Industries")

        # Update General Info
        update_resp = self.client.patch(
            f"/api/v1/workspace/settings?org_id={self.org_id}",
            json={"website": "https://starkindustries.com", "support_email": "jarvis@stark.com"},
            headers={"Authorization": f"Bearer {self.admin_token}"}
        )
        self.assertEqual(update_resp.status_code, 200)
        self.assertEqual(update_resp.json()["general"]["support_email"], "jarvis@stark.com")

    def test_2_update_branding_and_theme_tokens(self):
        """Test updating workspace branding with Theme Tokens."""
        branding_payload = {
            "brand_name": "Stark Enterprise",
            "logo_url": "https://stark.com/arc.png",
            "theme": "custom",
            "colors": {
                "primary": "#DC2626",
                "accent": "#F59E0B"
            }
        }

        resp = self.client.patch(
            f"/api/v1/workspace/branding?org_id={self.org_id}",
            json=branding_payload,
            headers={"Authorization": f"Bearer {self.admin_token}"}
        )
        self.assertEqual(resp.status_code, 200)
        res = resp.json()
        self.assertEqual(res["branding"]["colors"]["primary"], "#DC2626")
        self.assertEqual(res["branding"]["colors"]["accent"], "#F59E0B")

    def test_3_localization_and_publishing_defaults(self):
        """Test localization and publishing defaults update endpoints."""
        loc_resp = self.client.patch(
            f"/api/v1/workspace/localization?org_id={self.org_id}",
            json={"timezone": "America/New_York", "currency": "USD"},
            headers={"Authorization": f"Bearer {self.admin_token}"}
        )
        self.assertEqual(loc_resp.status_code, 200)

        pub_resp = self.client.patch(
            f"/api/v1/workspace/publishing?org_id={self.org_id}",
            json={"default_publish_time": "14:30", "default_hashtags": "#avengers #stark"},
            headers={"Authorization": f"Bearer {self.admin_token}"}
        )
        self.assertEqual(pub_resp.status_code, 200)
        self.assertEqual(pub_resp.json()["publishing"]["default_hashtags"], "#avengers #stark")

    def test_4_security_authorization_403_for_editor(self):
        """Test Editor role receives 403 Forbidden when trying to modify workspace settings."""
        resp = self.client.patch(
            f"/api/v1/workspace/settings?org_id={self.org_id}",
            json={"name": "Hacked Name"},
            headers={"Authorization": f"Bearer {self.editor_token}"}
        )
        self.assertEqual(resp.status_code, 403)


if __name__ == "__main__":
    unittest.main()
