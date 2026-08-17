"""
Phase 7C Test Suite: Stabilization, Team Management Refactor & Analytics Recovery
Verifies:
1. Direct team member creation without invitation tokens.
2. Role creation hierarchy enforcement (Super Admin -> all, Admin -> operational only).
3. Temporary password generation & force password change on first login.
4. Password reset endpoint.
5. Soft member deletion.
6. Resilient analytics response formatting.
"""
import unittest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database.connection import get_db
from app.models.base import Base, User, Organization, TeamMember, UserRoleEnum
from app.core import security


SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"


class TestPhase7CTeamAndAnalytics(unittest.TestCase):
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
        self.db.query(TeamMember).delete()
        self.db.query(User).delete()
        self.db.query(Organization).delete()
        self.db.commit()

        # Seed Organization
        org = Organization(id=1, name="Default Workspace", slug="default-workspace")
        self.db.add(org)

        # Seed Super Admin
        super_admin = User(
            id=1,
            email="super@postpilot.com",
            hashed_password=security.hash_password("superpass123"),
            name="Super Admin",
            is_active=True,
            must_change_password=False
        )
        self.db.add(super_admin)
        self.db.flush()

        sa_member = TeamMember(
            user_id=super_admin.id,
            organization_id=1,
            role="super_admin",
            status="active"
        )
        self.db.add(sa_member)

        # Seed Admin
        admin = User(
            id=2,
            email="admin@postpilot.com",
            hashed_password=security.hash_password("adminpass123"),
            name="Workspace Admin",
            is_active=True,
            must_change_password=False
        )
        self.db.add(admin)
        self.db.flush()

        admin_member = TeamMember(
            user_id=admin.id,
            organization_id=1,
            role="admin",
            status="active"
        )
        self.db.add(admin_member)

        self.db.commit()

        # Create JWT Tokens
        self.sa_token = security.create_access_token(user_id=1)
        self.admin_token = security.create_access_token(user_id=2)
        self.sa_headers = {"Authorization": f"Bearer {self.sa_token}"}
        self.admin_headers = {"Authorization": f"Bearer {self.admin_token}"}

    def tearDown(self):
        self.db.close()

    def test_direct_team_member_creation(self):
        """Test direct team member creation by Super Admin without invitation tokens."""
        payload = {
            "first_name": "Jane",
            "last_name": "Doe",
            "email": "jane.doe@company.com",
            "role": "editor",
            "generate_password": True
        }
        res = self.client.post("/api/v1/teams/1/members", json=payload, headers=self.sa_headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["email"], "jane.doe@company.com")
        self.assertEqual(data["role"], "editor")
        self.assertTrue(data["must_change_password"])
        self.assertEqual(len(data["temporary_password"]), 16)

    def test_role_creation_hierarchy_admin_blocked(self):
        """Test Admin is blocked from creating another Admin or Super Admin."""
        # Admin trying to create another Admin -> Forbidden
        payload_admin = {
            "first_name": "Second",
            "last_name": "Admin",
            "email": "second.admin@company.com",
            "role": "admin",
            "generate_password": True
        }
        res = self.client.post("/api/v1/teams/1/members", json=payload_admin, headers=self.admin_headers)
        self.assertEqual(res.status_code, 403)

        # Admin creating Editor -> Allowed
        payload_editor = {
            "first_name": "Ed",
            "last_name": "Itor",
            "email": "editor.user@company.com",
            "role": "editor",
            "generate_password": True
        }
        res2 = self.client.post("/api/v1/teams/1/members", json=payload_editor, headers=self.admin_headers)
        self.assertEqual(res2.status_code, 200)

    def test_admin_password_reset(self):
        """Test Admin resetting a member's password generates temporary password and sets must_change_password=True."""
        # Create an operational user first
        payload = {
            "first_name": "Target",
            "last_name": "User",
            "email": "target@company.com",
            "role": "publisher",
            "generate_password": True
        }
        create_res = self.client.post("/api/v1/teams/1/members", json=payload, headers=self.sa_headers)
        member_id = create_res.json()["member_id"]

        # Reset password
        reset_res = self.client.post(f"/api/v1/teams/1/members/{member_id}/password/reset", headers=self.sa_headers)
        self.assertEqual(reset_res.status_code, 200)
        reset_data = reset_res.json()
        self.assertTrue(reset_data["success"])
        self.assertEqual(len(reset_data["temporary_password"]), 16)

    def test_first_login_password_change(self):
        """Test user with must_change_password=True changing password via /api/v1/auth/change-password."""
        # Create user
        payload = {
            "first_name": "New",
            "last_name": "Hire",
            "email": "newhire@company.com",
            "role": "editor",
            "generate_password": True
        }
        create_res = self.client.post("/api/v1/teams/1/members", json=payload, headers=self.sa_headers)
        user_id = create_res.json()["user_id"]
        temp_pw = create_res.json()["temporary_password"]

        # Login with temp password
        login_res = self.client.post("/api/v1/auth/login", json={"email": "newhire@company.com", "password": temp_pw})
        self.assertEqual(login_res.status_code, 200)
        login_data = login_res.json()
        self.assertTrue(login_data["must_change_password"])

        # Change password
        token = login_data["access_token"]
        change_res = self.client.post(
            "/api/v1/auth/change-password",
            json={"current_password": temp_pw, "new_password": "NewSecretPassword123!"},
            headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(change_res.status_code, 200)

        # Verify /auth/me shows must_change_password=False
        me_res = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(me_res.status_code, 200)
        self.assertFalse(me_res.json()["must_change_password"])

    def test_soft_member_deletion(self):
        """Test soft deletion sets status='removed' and preserves referential integrity."""
        # Create member
        payload = {
            "first_name": "To",
            "last_name": "Remove",
            "email": "toremove@company.com",
            "role": "analyst",
            "generate_password": True
        }
        create_res = self.client.post("/api/v1/teams/1/members", json=payload, headers=self.sa_headers)
        member_id = create_res.json()["member_id"]

        # Delete member
        del_res = self.client.delete(f"/api/v1/teams/1/members/{member_id}", headers=self.sa_headers)
        self.assertEqual(del_res.status_code, 200)

        # Verify member is soft-deleted (not in list)
        list_res = self.client.get("/api/v1/teams/1/members", headers=self.sa_headers)
        member_ids = [m["id"] for m in list_res.json()]
        self.assertNotIn(member_id, member_ids)

    def test_resilient_analytics_overview(self):
        """Test analytics overview returns valid JSON even when user has 0 connected accounts."""
        res = self.client.get("/api/v1/analytics-v2/overview", headers=self.sa_headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total_followers"], 0)
        self.assertEqual(data["total_posts"], 0)
        self.assertIn("platforms", data)


if __name__ == "__main__":
    unittest.main()
