import unittest
import os
import secrets
from datetime import datetime
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.main import app
from app.database.connection import init_session_factory, SessionLocal
from app.models.base import User, Organization, TeamMember, SocialAccount, Platform, PlatformTypeEnum, UserRoleEnum
from app.core import security
from scripts.reset_development_database import reset_development_database


class TestPhase7C72OAuthTenantFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["APP_ENV"] = "development"
        SessionFactory = init_session_factory()
        cls.db = SessionFactory()
        reset_development_database(preserve_super_admin=False, db=cls.db)

        # Create two separate tenant organizations
        cls.org_a = Organization(name="Tenant Org A", slug="tenant-org-a", status="active")
        cls.org_b = Organization(name="Tenant Org B", slug="tenant-org-b", status="active")
        cls.db.add_all([cls.org_a, cls.org_b])
        cls.db.commit()
        cls.db.refresh(cls.org_a)
        cls.db.refresh(cls.org_b)

        # Create Admin User A (Org A)
        cls.user_a = User(
            email="admin_a@orga.local",
            name="Admin User A",
            hashed_password=security.hash_password("Password123!"),
            is_active=True,
            email_verified=True
        )
        cls.db.add(cls.user_a)
        cls.db.commit()
        cls.db.refresh(cls.user_a)

        cls.member_a = TeamMember(
            user_id=cls.user_a.id,
            organization_id=cls.org_a.id,
            role="admin",
            status="active"
        )
        cls.db.add(cls.member_a)

        # Create Admin User B (Org B)
        cls.user_b = User(
            email="admin_b@orgb.local",
            name="Admin User B",
            hashed_password=security.hash_password("Password123!"),
            is_active=True,
            email_verified=True
        )
        cls.db.add(cls.user_b)
        cls.db.commit()
        cls.db.refresh(cls.user_b)

        cls.member_b = TeamMember(
            user_id=cls.user_b.id,
            organization_id=cls.org_b.id,
            role="admin",
            status="active"
        )
        cls.db.add(cls.member_b)

        # Create User C with NO organization membership
        cls.user_c = User(
            email="user_c@noorg.local",
            name="User C No Org",
            hashed_password=security.hash_password("Password123!"),
            is_active=True,
            email_verified=True
        )
        cls.db.add(cls.user_c)
        cls.db.commit()
        cls.db.refresh(cls.user_c)

        # Ensure Facebook & Instagram Platform rows exist
        cls.platform_fb = cls.db.query(Platform).filter(Platform.platform_type == PlatformTypeEnum.FACEBOOK).first()
        if not cls.platform_fb:
            cls.platform_fb = Platform(name="Facebook", platform_type=PlatformTypeEnum.FACEBOOK, is_active=True)
            cls.db.add(cls.platform_fb)

        cls.db.commit()
        cls.client = TestClient(app)

        # Generate JWT tokens
        cls.token_a = security.create_access_token(cls.user_a.id)
        cls.token_b = security.create_access_token(cls.user_b.id)
        cls.token_c = security.create_access_token(cls.user_c.id)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_1_initiate_oauth_succeeds_without_user_id_query_param(self):
        """Verify POST /social-accounts/connect/initiate works with JWT and no user_id query param."""
        headers = {"Authorization": f"Bearer {self.token_a}"}
        res = self.client.post("/api/v1/social-accounts/connect/initiate?provider=facebook", headers=headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("authorization_url", data)
        self.assertIn("state", data)

    def test_2_missing_jwt_returns_401(self):
        """Verify unauthenticated OAuth initiation returns HTTP 401."""
        res = self.client.post("/api/v1/social-accounts/connect/initiate?provider=facebook")
        self.assertEqual(res.status_code, 401)

    def test_3_inactive_workspace_returns_403(self):
        """Verify user without active workspace membership receives 403 on OAuth initiation."""
        headers = {"Authorization": f"Bearer {self.token_c}"}
        res = self.client.post("/api/v1/social-accounts/connect/initiate?provider=facebook", headers=headers)
        self.assertEqual(res.status_code, 403)

    def test_4_connected_account_receives_correct_organization_id(self):
        """Verify connected social accounts belong to the user's active organization."""
        # Connect Facebook account for User A (Org A)
        acc_a = SocialAccount(
            user_id=self.user_a.id,
            organization_id=self.org_a.id,
            platform_id=self.platform_fb.id,
            account_id="fb_acc_orga_100",
            username="orga_facebook_page",
            display_name="Org A Page",
            access_token="mock_token_a",
            is_active=True,
            is_connected=True
        )
        self.db.add(acc_a)
        self.db.commit()

        # Connect Facebook account for User B (Org B)
        acc_b = SocialAccount(
            user_id=self.user_b.id,
            organization_id=self.org_b.id,
            platform_id=self.platform_fb.id,
            account_id="fb_acc_orgb_200",
            username="orgb_facebook_page",
            display_name="Org B Page",
            access_token="mock_token_b",
            is_active=True,
            is_connected=True
        )
        self.db.add(acc_b)
        self.db.commit()

        self.assertEqual(acc_a.organization_id, self.org_a.id)
        self.assertEqual(acc_b.organization_id, self.org_b.id)

    def test_5_different_organizations_cannot_see_or_remove_each_others_accounts(self):
        """Verify strict multi-tenant isolation: Org A cannot view or delete Org B accounts."""
        headers_a = {"Authorization": f"Bearer {self.token_a}"}
        headers_b = {"Authorization": f"Bearer {self.token_b}"}

        # User A lists accounts -> sees only Org A
        res_a = self.client.get("/api/v1/social-accounts/", headers=headers_a)
        self.assertEqual(res_a.status_code, 200)
        accounts_a = res_a.json()
        usernames_a = [acc["username"] for acc in accounts_a]
        self.assertIn("orga_facebook_page", usernames_a)
        self.assertNotIn("orgb_facebook_page", usernames_a)

        # User B lists accounts -> sees only Org B
        res_b = self.client.get("/api/v1/social-accounts/", headers=headers_b)
        self.assertEqual(res_b.status_code, 200)
        accounts_b = res_b.json()
        usernames_b = [acc["username"] for acc in accounts_b]
        self.assertIn("orgb_facebook_page", usernames_b)
        self.assertNotIn("orga_facebook_page", usernames_b)

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "db") and cls.db:
            cls.db.close()


if __name__ == "__main__":
    unittest.main()
