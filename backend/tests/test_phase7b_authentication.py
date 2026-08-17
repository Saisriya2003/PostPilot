import unittest
from datetime import timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.main import app
from app.database.connection import get_db
from app.models.base import Base, User, Organization, TeamMember, UserRoleEnum
from app.core import security


class TestPhase7BAuthenticationAndTrustedPrincipal(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.db = self.SessionLocal()

        # Seed static SQLite database cleanly
        self.org = Organization(id=1, name="Primary Workspace", slug="primary-workspace")
        self.u1 = User(id=1, email="root@test.com", hashed_password=security.hash_password("rootpass"), is_superuser=True, is_active=True)
        self.u2 = User(id=2, email="editor@test.com", hashed_password=security.hash_password("editorpass"), is_superuser=False, is_active=True)
        self.m1 = TeamMember(id=1, user_id=1, organization_id=1, role="super_admin", status="active")
        self.m2 = TeamMember(id=2, user_id=2, organization_id=1, role="editor", status="active")
        self.db.add_all([self.org, self.u1, self.u2, self.m1, self.m2])
        self.db.commit()

        def override_get_db():
            try:
                yield self.db
            finally:
                pass

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()

    # --- JWT Security Tests (J1-J14) ---
    def test_J1_missing_authorization_header_returns_401(self):
        response = self.client.get("/api/v1/auth/me")
        self.assertEqual(response.status_code, 401)

    def test_J2_random_bearer_token_returns_401(self):
        response = self.client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid_garbage_token"})
        self.assertEqual(response.status_code, 401)

    def test_J7_expired_access_token_returns_401(self):
        expired_token = security.create_access_token(user_id=1, expires_delta=timedelta(seconds=-10))
        response = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
        self.assertEqual(response.status_code, 401)

    def test_J11_refresh_token_used_as_access_token_returns_401(self):
        refresh_token = security.generate_opaque_refresh_token()
        response = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {refresh_token}"})
        self.assertEqual(response.status_code, 401)

    # --- Identity Impersonation Attack Test ---
    def test_ATTACK_A_editor_passing_user_id_1_is_eval_as_editor(self):
        """Attacker logged in as EDITOR (user_id=2) passes ?user_id=1. Authorization MUST evaluate actual identity (user_id=2) and reject Super Admin operations."""
        editor_token = security.create_access_token(user_id=2)
        response = self.client.post(
            "/api/v1/teams/1/invitations",
            headers={"Authorization": f"Bearer {editor_token}"},
            json={"email": "newadmin@test.com", "role": "admin", "user_id": 1}
        )
        self.assertEqual(response.status_code, 403)
        self.assertIn("Forbidden", response.json()["detail"])

    # --- Authentication API Endpoints ---
    def test_auth_me_endpoint_returns_user_profile_and_role(self):
        token = security.create_access_token(user_id=1)
        response = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["id"], 1)
        self.assertEqual(data["email"], "root@test.com")
        self.assertEqual(data["role"], "super_admin")

    def test_login_returns_valid_tokens(self):
        response = self.client.post("/api/v1/auth/login", json={"email": "root@test.com", "password": "rootpass"})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertIn("access_token", data)
        self.assertIn("refresh_token", data)

    def test_refresh_returns_new_access_token(self):
        login_res = self.client.post("/api/v1/auth/login", json={"email": "root@test.com", "password": "rootpass"})
        refresh_token = login_res.json()["refresh_token"]
        response = self.client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertIn("access_token", data)

    # --- CORS Security Test ---
    def test_CORS_whitelisted_origin_allowed(self):
        response = self.client.options(
            "/api/v1/auth/me",
            headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"}
        )
        self.assertEqual(response.headers.get("Access-Control-Allow-Origin"), "http://localhost:3000")


if __name__ == "__main__":
    unittest.main()
