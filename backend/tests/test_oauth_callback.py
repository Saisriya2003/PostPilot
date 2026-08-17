import os
import unittest
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database.connection import get_db
from app.models.base import Base, User, Platform, SocialAccount, PlatformTypeEnum
from app.api.v1.social_accounts import make_state_token, oauth_state_store

TEST_DB_FILE = "test_oauth_callback.db"

class TestOAuthCallbackErrorHandling(unittest.TestCase):

    def setUp(self):
        if os.path.exists(TEST_DB_FILE):
            try:
                os.remove(TEST_DB_FILE)
            except Exception:
                pass

        self.engine = create_engine(
            f"sqlite:///{TEST_DB_FILE}",
            connect_args={"check_same_thread": False},
            echo=False
        )

        @event.listens_for(self.engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.db = Session()

        def override_get_db():
            db = Session()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)

        # Seed User & Platforms
        self.user = User(id=1, email="oauth_cb_user@example.com", hashed_password="pw", is_active=True)
        self.fb_platform = Platform(id=1, name="Facebook", platform_type=PlatformTypeEnum.FACEBOOK)
        self.yt_platform = Platform(id=2, name="YouTube", platform_type=PlatformTypeEnum.YOUTUBE)
        self.li_platform = Platform(id=3, name="LinkedIn", platform_type=PlatformTypeEnum.LINKEDIN)
        self.db.add_all([self.user, self.fb_platform, self.yt_platform, self.li_platform])
        self.db.commit()

    def tearDown(self):
        self.db.close()
        app.dependency_overrides.clear()
        if hasattr(self, "engine"):
            self.engine.dispose()
        if os.path.exists(TEST_DB_FILE):
            try:
                os.remove(TEST_DB_FILE)
            except Exception:
                pass

    @patch("app.api.v1.social_accounts.get_platform_client")
    def test_a_successful_callback_executes_code_exchange(self, mock_get_client):
        """A. Successful callback: code=abc, state=valid -> executes code exchange path"""
        mock_client = MagicMock()
        mock_client.exchange_code_for_token = AsyncMock(return_value={
            "access_token": "valid_token_a",
            "refresh_token": "refresh_a",
            "expires_in": 3600
        })
        mock_client.get_user_pages = AsyncMock(return_value=[
            {"id": "page_a1", "name": "Page A1", "access_token": "page_tok_a1"}
        ])
        mock_get_client.return_value = mock_client

        valid_state = make_state_token({"user_id": 1, "provider": "facebook"})
        res = self.client.get(f"/api/v1/social-accounts/connect/callback?code=code_abc&state={valid_state}")
        
        self.assertEqual(res.status_code, 200)
        mock_client.exchange_code_for_token.assert_called_once_with("code_abc")

    @patch("app.api.v1.social_accounts.get_platform_client")
    def test_b_linkedin_unauthorized_scope_error_returns_400_not_422(self, mock_get_client):
        """B. LinkedIn unauthorized scope: error=unauthorized_scope_error -> returns 400, NOT 422, NO token exchange"""
        mock_client = MagicMock()
        mock_client.exchange_code_for_token = AsyncMock()
        mock_get_client.return_value = mock_client

        valid_state = make_state_token({"user_id": 1, "provider": "linkedin"})
        url = (
            f"/api/v1/social-accounts/connect/callback"
            f"?error=unauthorized_scope_error"
            f"&error_description=Scope%20%22r_emailaddress%22%20is%20not%20authorized%20for%20your%20application"
            f"&state={valid_state}"
        )
        res = self.client.get(url)

        self.assertNotEqual(res.status_code, 422)
        self.assertEqual(res.status_code, 400)
        data = res.json()
        self.assertEqual(data["status"], "error")
        self.assertEqual(data["provider"], "linkedin")
        self.assertEqual(data["error"], "unauthorized_scope_error")
        self.assertIn("LinkedIn authorization failed", data["detail"])
        mock_client.exchange_code_for_token.assert_not_called()

    @patch("app.api.v1.social_accounts.get_platform_client")
    def test_c_user_denies_authorization_returns_400(self, mock_get_client):
        """C. User denies authorization: error=access_denied -> returns 400, NO token exchange"""
        mock_client = MagicMock()
        mock_client.exchange_code_for_token = AsyncMock()
        mock_get_client.return_value = mock_client

        valid_state = make_state_token({"user_id": 1, "provider": "linkedin"})
        res = self.client.get(f"/api/v1/social-accounts/connect/callback?error=access_denied&state={valid_state}")

        self.assertEqual(res.status_code, 400)
        self.assertNotEqual(res.status_code, 422)
        mock_client.exchange_code_for_token.assert_not_called()

    @patch("app.api.v1.social_accounts.get_platform_client")
    def test_d_missing_code_and_missing_error_returns_400_not_422(self, mock_get_client):
        """D. Missing code and missing error -> returns controlled 400, NOT 422"""
        mock_client = MagicMock()
        mock_client.exchange_code_for_token = AsyncMock()
        mock_get_client.return_value = mock_client

        valid_state = make_state_token({"user_id": 1, "provider": "facebook"})
        res = self.client.get(f"/api/v1/social-accounts/connect/callback?state={valid_state}")

        self.assertEqual(res.status_code, 400)
        self.assertNotEqual(res.status_code, 422)
        data = res.json()
        self.assertEqual(data["detail"], "OAuth callback did not contain an authorization code.")
        mock_client.exchange_code_for_token.assert_not_called()

    @patch("app.api.v1.social_accounts.get_platform_client")
    def test_e_invalid_state_with_provider_error_fails_state_validation(self, mock_get_client):
        """E. Invalid state with provider error -> fails state validation. Provider error must NOT bypass state security."""
        mock_client = MagicMock()
        mock_client.exchange_code_for_token = AsyncMock()
        mock_get_client.return_value = mock_client

        res = self.client.get("/api/v1/social-accounts/connect/callback?error=access_denied&state=INVALID_TAMPERED_STATE")

        self.assertEqual(res.status_code, 400)
        data = res.json()
        self.assertEqual(data["error"], "Invalid state parameter. Please start the OAuth flow again.")
        mock_client.exchange_code_for_token.assert_not_called()

    @patch("app.api.v1.social_accounts.get_platform_client")
    def test_f_facebook_successful_callback_regression(self, mock_get_client):
        """F. Facebook successful callback regression"""
        mock_client = MagicMock()
        mock_client.exchange_code_for_token = AsyncMock(return_value={
            "access_token": "fb_token_f",
            "expires_in": 5184000
        })
        mock_client.get_user_pages = AsyncMock(return_value=[
            {"id": "page_f1", "name": "FB Page F1", "access_token": "page_tok_f1"}
        ])
        mock_get_client.return_value = mock_client

        valid_state = make_state_token({"user_id": 1, "provider": "facebook"})
        res = self.client.get(f"/api/v1/social-accounts/connect/callback?code=fb_code_f&state={valid_state}")

        self.assertEqual(res.status_code, 200)
        self.assertIn("Connect Facebook", res.text)

    @patch("app.api.v1.social_accounts.get_platform_client")
    def test_g_youtube_successful_callback_regression(self, mock_get_client):
        """G. YouTube successful callback regression"""
        mock_client = MagicMock()
        mock_client.exchange_code_for_token = AsyncMock(return_value={
            "access_token": "yt_token_g",
            "refresh_token": "yt_refresh_g",
            "expires_in": 3600
        })
        mock_client.get_channel_info = AsyncMock(return_value={
            "channel_id": "yt_chan_g1",
            "title": "YouTube Channel G1",
            "subscriber_count": 500
        })
        mock_get_client.return_value = mock_client

        valid_state = make_state_token({"user_id": 1, "provider": "youtube"})
        res = self.client.get(f"/api/v1/social-accounts/connect/callback?code=yt_code_g&state={valid_state}")

        self.assertEqual(res.status_code, 200)
        self.assertIn("Connect Youtube", res.text)

    @patch("app.api.v1.social_accounts.get_platform_client")
    def test_h_linkedin_successful_callback(self, mock_get_client):
        """H. LinkedIn successful callback: code=linkedin_code -> LinkedIn code exchange path executes"""
        mock_client = MagicMock()
        mock_client.exchange_code_for_token = AsyncMock(return_value={
            "access_token": "li_token_h",
            "expires_in": 5184000
        })
        mock_client.get_user_info = AsyncMock(return_value={
            "user_id": "li_user_h1",
            "full_name": "LinkedIn User H1",
            "first_name": "LinkedIn",
            "last_name": "User",
            "profile_url": "https://www.linkedin.com/in/li_user_h1"
        })
        mock_get_client.return_value = mock_client

        valid_state = make_state_token({"user_id": 1, "provider": "linkedin"})
        res = self.client.get(f"/api/v1/social-accounts/connect/callback?code=linkedin_code_h&state={valid_state}")

        self.assertEqual(res.status_code, 200)
        self.assertIn("Connect Linkedin", res.text)
        mock_client.exchange_code_for_token.assert_called_once_with("linkedin_code_h")

    @patch("app.api.v1.social_accounts.get_platform_client")
    def test_i_error_callback_does_not_call_token_endpoint(self, mock_get_client):
        """I. Error callback must not call provider token exchange function"""
        mock_client = MagicMock()
        mock_client.exchange_code_for_token = AsyncMock()
        mock_get_client.return_value = mock_client

        valid_state = make_state_token({"user_id": 1, "provider": "linkedin"})
        res = self.client.get(f"/api/v1/social-accounts/connect/callback?error=invalid_scope&state={valid_state}")

        self.assertEqual(res.status_code, 400)
        mock_client.exchange_code_for_token.assert_not_called()


if __name__ == "__main__":
    unittest.main()
