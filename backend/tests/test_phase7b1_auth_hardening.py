"""
Phase 7B.1 Security Hardening Automated Test Suite.
Verifies HMAC-SHA256 opaque refresh token hashing, true refresh token rotation,
Gold Standard replay attack detection (family-wide session revocation), logout invalidation,
zero-downtime lazy password migration to PBKDF2, and startup JWT secret validation.
"""
import os
import unittest
import hashlib
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.main import app
from app.database.connection import get_db
from app.models.base import Base, User, Organization, TeamMember, AuthSession
from app.core import security


class TestPhase7B1AuthenticationHardening(unittest.TestCase):
    def setUp(self):
        os.environ["TESTING"] = "true"
        self.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.db = self.SessionLocal()

        # Seed initial workspace and users
        self.org = Organization(id=1, name="Primary Workspace", slug="primary-workspace")
        # Legacy user seeded with raw SHA-256 password hash
        legacy_hash = hashlib.sha256("legacypass123".encode()).hexdigest()
        self.u1 = User(id=1, email="legacy@test.com", hashed_password=legacy_hash, is_superuser=False, is_active=True)
        # Production user seeded with PBKDF2 hash
        pbkdf2_hash = security.hash_password("pbkdf2pass123")
        self.u2 = User(id=2, email="modern@test.com", hashed_password=pbkdf2_hash, is_superuser=False, is_active=True)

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

    # --- 1. OPAQUE REFRESH TOKEN & HMAC HASHING ---
    def test_H1_login_issues_opaque_refresh_token_stored_as_hmac(self):
        response = self.client.post("/api/v1/auth/login", json={"email": "modern@test.com", "password": "pbkdf2pass123"})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        raw_refresh = data["refresh_token"]

        # Opaque token should be urlsafe random string (not JWT)
        self.assertNotIn(".", raw_refresh)
        self.assertTrue(len(raw_refresh) >= 40)

        # Check DB session record
        expected_hash = security.hmac_hash_refresh_token(raw_refresh)
        session = self.db.query(AuthSession).filter(AuthSession.refresh_token_hash == expected_hash).first()
        self.assertIsNotNone(session)
        self.assertEqual(session.user_id, 2)
        self.assertIsNone(session.revoked_at)

    # --- 2. TRUE ROTATION & LINEAGE CHAIN ---
    def test_H2_true_refresh_rotation_and_lineage(self):
        login_res = self.client.post("/api/v1/auth/login", json={"email": "modern@test.com", "password": "pbkdf2pass123"})
        r1_token = login_res.json()["refresh_token"]

        # Perform refresh (R1 -> R2)
        refresh_res = self.client.post("/api/v1/auth/refresh", json={"refresh_token": r1_token})
        self.assertEqual(refresh_res.status_code, 200)
        r2_token = refresh_res.json()["refresh_token"]

        # Verify R1 is marked revoked with reason 'rotated'
        r1_hash = security.hmac_hash_refresh_token(r1_token)
        s1 = self.db.query(AuthSession).filter(AuthSession.refresh_token_hash == r1_hash).first()
        self.assertIsNotNone(s1.revoked_at)
        self.assertEqual(s1.revoked_reason, "rotated")

        # Verify R2 has s1 as parent_session_id and same family_id
        r2_hash = security.hmac_hash_refresh_token(r2_token)
        s2 = self.db.query(AuthSession).filter(AuthSession.refresh_token_hash == r2_hash).first()
        self.assertIsNotNone(s2)
        self.assertIsNone(s2.revoked_at)
        self.assertEqual(s2.parent_session_id, s1.id)
        self.assertEqual(s2.session_family_id, s1.session_family_id)

    # --- 3. GOLD STANDARD REPLAY ATTACK REVOCATION ---
    def test_H3_gold_standard_replay_attack_revokes_entire_family(self):
        # 1. User logs in -> R1 issued
        login_res = self.client.post("/api/v1/auth/login", json={"email": "modern@test.com", "password": "pbkdf2pass123"})
        r1_token = login_res.json()["refresh_token"]

        # 2. Legitimate user refreshes R1 -> R2 issued
        refresh1_res = self.client.post("/api/v1/auth/refresh", json={"refresh_token": r1_token})
        self.assertEqual(refresh1_res.status_code, 200)
        r2_token = refresh1_res.json()["refresh_token"]

        # 3. Attacker uses stolen R1
        replay_res = self.client.post("/api/v1/auth/refresh", json={"refresh_token": r1_token})
        self.assertEqual(replay_res.status_code, 401)
        self.assertIn("already been used", replay_res.json()["detail"])

        # 4. Verify legitimate R2 is NOW ALSO REVOKED family-wide!
        r2_hash = security.hmac_hash_refresh_token(r2_token)
        s2 = self.db.query(AuthSession).filter(AuthSession.refresh_token_hash == r2_hash).first()
        self.assertIsNotNone(s2.revoked_at)
        self.assertIn("family_revoked_due_to_replay", s2.revoked_reason)

        # 5. Legitimate user attempts R2 -> REJECTED 401!
        legit_r2_attempt = self.client.post("/api/v1/auth/refresh", json={"refresh_token": r2_token})
        self.assertEqual(legit_r2_attempt.status_code, 401)

    # --- 4. LOGOUT INVALIDATION (SINGLE & ALL DEVICES) ---
    def test_H4_logout_invalidates_session(self):
        login_res = self.client.post("/api/v1/auth/login", json={"email": "modern@test.com", "password": "pbkdf2pass123"})
        data = login_res.json()
        access = data["access_token"]
        refresh = data["refresh_token"]

        # Logout
        logout_res = self.client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {access}"},
            json={"refresh_token": refresh}
        )
        self.assertEqual(logout_res.status_code, 200)

        # Post-logout refresh MUST fail
        refresh_attempt = self.client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
        self.assertEqual(refresh_attempt.status_code, 401)

    def test_H5_logout_all_devices_revokes_all_sessions(self):
        # Create two logins (two families)
        l1 = self.client.post("/api/v1/auth/login", json={"email": "modern@test.com", "password": "pbkdf2pass123"}).json()
        l2 = self.client.post("/api/v1/auth/login", json={"email": "modern@test.com", "password": "pbkdf2pass123"}).json()

        # Logout all devices using l1 access token
        logout_res = self.client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {l1['access_token']}"},
            json={"all_devices": True}
        )
        self.assertEqual(logout_res.status_code, 200)

        # Both refresh tokens must fail
        self.assertEqual(self.client.post("/api/v1/auth/refresh", json={"refresh_token": l1["refresh_token"]}).status_code, 401)
        self.assertEqual(self.client.post("/api/v1/auth/refresh", json={"refresh_token": l2["refresh_token"]}).status_code, 401)

    # --- 5. ZERO-DOWNTIME LAZY PASSWORD MIGRATION ---
    def test_H6_lazy_password_migration_from_sha256_to_pbkdf2(self):
        user_before = self.db.query(User).filter(User.id == 1).first()
        self.assertEqual(len(user_before.hashed_password), 64)  # Hex SHA-256

        # User 1 logs in with legacy password
        login_res = self.client.post("/api/v1/auth/login", json={"email": "legacy@test.com", "password": "legacypass123"})
        self.assertEqual(login_res.status_code, 200)

        # Verify DB hash was automatically migrated to PBKDF2
        self.db.refresh(user_before)
        self.assertTrue(user_before.hashed_password.startswith("$pbkdf2-sha256$"))

    # --- 6. STARTUP JWT SECRET ENTROPY VALIDATION ---
    def test_H7_startup_validation_rejects_short_secret(self):
        os.environ["TESTING"] = "false"
        os.environ["JWT_SECRET_KEY"] = "short_insecure_key"
        try:
            with self.assertRaises(ValueError) as cm:
                security.validate_jwt_secret()
            self.assertIn("at least 32 bytes", str(cm.exception))
        finally:
            os.environ["TESTING"] = "true"
            os.environ["JWT_SECRET_KEY"] = security.JWT_SECRET_KEY


if __name__ == "__main__":
    unittest.main()
