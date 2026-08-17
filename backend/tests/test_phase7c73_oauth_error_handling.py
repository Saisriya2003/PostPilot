"""
Phase 7C.7.3: Facebook OAuth Callback Error-Handling & Isolation Regression Tests
Verifies exception propagation, provider error handling, safe 500 masking, and successful flow.
"""
import unittest
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi.testclient import TestClient
import httpx

from app.main import app
from app.database.connection import init_session_factory, get_engine
init_session_factory()
engine = get_engine()
from app.database.connection import SessionLocal
from app.models.base import Base, User, Organization, TeamMember, Platform, PlatformTypeEnum, SocialAccount, UserRoleEnum
from app.api.v1.social_accounts import make_state_token


class TestPhase7C73OAuthErrorHandling(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        cls.db = SessionLocal()

        # Clean tenant test data
        cls.db.query(SocialAccount).delete()
        cls.db.query(TeamMember).delete()
        cls.db.query(Organization).delete()
        cls.db.query(User).delete()
        cls.db.commit()

        # Seed system platforms
        from app.database.init_db import seed_default_platforms
        seed_default_platforms()
        cls.fb_platform = cls.db.query(Platform).filter(Platform.platform_type == PlatformTypeEnum.FACEBOOK).first()

        # Seed Test User & Organization
        cls.user = User(
            email="test_oauth_err@postpilot.local",
            hashed_password="hashed_pwd",
            name="OAuth Test User",
            is_active=True,
            email_verified=True
        )
        cls.db.add(cls.user)
        cls.db.commit()
        cls.db.refresh(cls.user)

        cls.org = Organization(
            name="Test Org OAuth",
            slug="test-org-oauth",
            status="active"
        )
        cls.db.add(cls.org)
        cls.db.commit()
        cls.db.refresh(cls.org)

        cls.member = TeamMember(
            user_id=cls.user.id,
            organization_id=cls.org.id,
            role=UserRoleEnum.ADMIN,
            status="active"
        )
        cls.db.add(cls.member)
        cls.db.commit()

        cls.client = TestClient(app)
        cls.valid_state = make_state_token({
            "user_id": cls.user.id,
            "organization_id": cls.org.id,
            "provider": "facebook",
            "nonce": "test_nonce_123"
        })

    @classmethod
    def tearDownClass(cls):
        cls.db.query(SocialAccount).delete()
        cls.db.query(TeamMember).delete()
        cls.db.query(Organization).delete()
        cls.db.query(User).delete()
        cls.db.commit()
        cls.db.close()

    def test_1_http_exception_preserved_as_400(self):
        """TEST 1: Preserves intentional HTTPException status and detail (e.g. 400, not 500)"""
        with patch("app.api.v1.social_accounts.get_platform_client") as mock_get_client:
            mock_client = MagicMock()
            mock_client.exchange_code_for_token = AsyncMock(return_value={"access_token": "valid_token"})
            mock_client.get_user_pages = AsyncMock(return_value=[])  # Empty pages list -> HTTPException(400)
            mock_get_client.return_value = mock_client

            res = self.client.get(f"/api/v1/social-accounts/connect/callback?code=valid_code&state={self.valid_state}")
            self.assertEqual(res.status_code, 400)
            data = res.json()
            self.assertEqual(data.get("detail"), "No Facebook pages found.")

    def test_2_httpx_status_error_returns_controlled_400(self):
        """TEST 2: httpx.HTTPStatusError from Facebook Graph API returns controlled 400 response, not 500"""
        with patch("app.api.v1.social_accounts.get_platform_client") as mock_get_client:
            mock_client = MagicMock()
            request = httpx.Request("GET", "https://graph.facebook.com/v18.0/oauth/access_token")
            response = httpx.Response(400, request=request, text='{"error": "Invalid verification code format"}')
            mock_client.exchange_code_for_token = AsyncMock(side_effect=httpx.HTTPStatusError("Client Error", request=request, response=response))
            mock_get_client.return_value = mock_client

            res = self.client.get(f"/api/v1/social-accounts/connect/callback?code=bad_code&state={self.valid_state}")
            self.assertEqual(res.status_code, 400)
            data = res.json()
            self.assertEqual(data.get("status"), "error")
            self.assertEqual(data.get("error"), "oauth_provider_error")
            self.assertIn("authorization could not be completed", data.get("detail", ""))

    def test_3_httpx_request_error_returns_controlled_400(self):
        """TEST 3: httpx.RequestError returns controlled 400 response without exposing raw exception internals"""
        with patch("app.api.v1.social_accounts.get_platform_client") as mock_get_client:
            mock_client = MagicMock()
            request = httpx.Request("GET", "https://graph.facebook.com/v18.0/oauth/access_token")
            mock_client.exchange_code_for_token = AsyncMock(side_effect=httpx.RequestError("Connection timeout", request=request))
            mock_get_client.return_value = mock_client

            res = self.client.get(f"/api/v1/social-accounts/connect/callback?code=code_123&state={self.valid_state}")
            self.assertEqual(res.status_code, 400)
            data = res.json()
            self.assertEqual(data.get("status"), "error")
            self.assertEqual(data.get("error"), "oauth_provider_error")
            self.assertNotIn("Connection timeout", data.get("detail", ""))

    def test_4_unexpected_exception_returns_safe_500(self):
        """TEST 4: Unexpected exception returns safe 500 without leaking raw internal exception strings"""
        with patch("app.api.v1.social_accounts.get_platform_client") as mock_get_client:
            mock_get_client.side_effect = RuntimeError("Database connection lost or internal system crash")

            res = self.client.get(f"/api/v1/social-accounts/connect/callback?code=code_123&state={self.valid_state}")
            self.assertEqual(res.status_code, 500)
            data = res.json()
            self.assertEqual(data.get("status"), "error")
            self.assertEqual(data.get("error"), "oauth_callback_failed")
            self.assertNotIn("Database connection lost", data.get("detail", ""))
            self.assertIn("Unable to complete", data.get("detail", ""))

    def test_5_successful_facebook_oauth_flow(self):
        """TEST 5: Successful Facebook OAuth flow renders destination selector with correct tenant context"""
        with patch("app.api.v1.social_accounts.get_platform_client") as mock_get_client:
            mock_client = MagicMock()
            mock_client.exchange_code_for_token = AsyncMock(return_value={
                "access_token": "fb_token_xyz",
                "expires_in": 5184000
            })
            mock_client.get_user_pages = AsyncMock(return_value=[
                {
                    "id": "page_fb_123",
                    "name": "PostPilot Official Page",
                    "access_token": "page_token_abc",
                    "followers_count": 1250,
                    "picture": {"data": {"url": "https://example.com/avatar.jpg"}}
                }
            ])
            mock_get_client.return_value = mock_client

            res = self.client.get(f"/api/v1/social-accounts/connect/callback?code=valid_code&state={self.valid_state}")
            self.assertEqual(res.status_code, 200)
            self.assertIn("Connect Facebook - PostPilot", res.text)
            self.assertIn("PostPilot Official Page", res.text)

    def test_6_no_facebook_pages_returns_400(self):
        """TEST 6: 'No Facebook pages found' returns HTTP 400 with intentional error message, not 500"""
        with patch("app.api.v1.social_accounts.get_platform_client") as mock_get_client:
            mock_client = MagicMock()
            mock_client.exchange_code_for_token = AsyncMock(return_value={"access_token": "fb_token_no_pages"})
            mock_client.get_user_pages = AsyncMock(return_value=[])
            mock_get_client.return_value = mock_client

            res = self.client.get(f"/api/v1/social-accounts/connect/callback?code=valid_code&state={self.valid_state}")
            self.assertEqual(res.status_code, 400)
            self.assertEqual(res.json().get("detail"), "No Facebook pages found.")


if __name__ == "__main__":
    unittest.main()
