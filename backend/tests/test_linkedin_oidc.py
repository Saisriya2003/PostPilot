import os
import unittest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
import httpx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database.connection import get_db
from app.models.base import Base, User, Platform, SocialAccount, PlatformTypeEnum
from app.integrations.linkedin_client import LinkedInClient
from app.api.v1.social_accounts import make_state_token, oauth_temp_store

TEST_DB_FILE = "test_linkedin_oidc.db"

class TestLinkedInOIDCUserinfo(unittest.TestCase):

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
        self.user = User(id=1, email="li_oidc_user@example.com", hashed_password="pw", is_active=True)
        self.li_platform = Platform(id=3, name="LinkedIn", platform_type=PlatformTypeEnum.LINKEDIN)
        self.fb_platform = Platform(id=1, name="Facebook", platform_type=PlatformTypeEnum.FACEBOOK)
        self.yt_platform = Platform(id=2, name="YouTube", platform_type=PlatformTypeEnum.YOUTUBE)
        self.db.add_all([self.user, self.li_platform, self.fb_platform, self.yt_platform])
        self.db.commit()

        self.linkedin_client = LinkedInClient()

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

    @patch("httpx.AsyncClient.get")
    def test_a_successful_userinfo_mapping(self, mock_get):
        """A. Successful UserInfo response mapping"""
        userinfo_data = {
            "sub": "linkedin-user-123",
            "name": "Test User",
            "given_name": "Test",
            "family_name": "User",
            "picture": "https://example.com/avatar.jpg",
            "email": "test@example.com",
            "email_verified": True
        }
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = userinfo_data
        mock_get.return_value = mock_response

        res = asyncio.run(self.linkedin_client.get_user_info("mock_access_token"))

        self.assertEqual(res["user_id"], "linkedin-user-123")
        self.assertEqual(res["full_name"], "Test User")
        self.assertEqual(res["email"], "test@example.com")
        self.assertEqual(res["username"], "test@example.com")
        self.assertEqual(res["avatar_url"], "https://example.com/avatar.jpg")

    @patch("httpx.AsyncClient.get")
    def test_b_userinfo_without_email(self, mock_get):
        """B. UserInfo without email must still work"""
        userinfo_data = {
            "sub": "linkedin-no-email-456",
            "name": "No Email User",
            "given_name": "No",
            "family_name": "Email",
            "picture": "https://example.com/pic.jpg"
        }
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = userinfo_data
        mock_get.return_value = mock_response

        res = asyncio.run(self.linkedin_client.get_user_info("mock_token"))

        self.assertEqual(res["user_id"], "linkedin-no-email-456")
        self.assertIsNone(res["email"])
        self.assertEqual(res["username"], "No Email User")

    @patch("httpx.AsyncClient.get")
    def test_c_userinfo_without_picture(self, mock_get):
        """C. UserInfo without picture: avatar_url=None and mapping succeeds"""
        userinfo_data = {
            "sub": "linkedin-no-pic-789",
            "name": "No Pic User",
            "email": "nopic@example.com"
        }
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = userinfo_data
        mock_get.return_value = mock_response

        res = asyncio.run(self.linkedin_client.get_user_info("mock_token"))

        self.assertEqual(res["user_id"], "linkedin-no-pic-789")
        self.assertIsNone(res["avatar_url"])

    @patch("httpx.AsyncClient.get")
    def test_d_userinfo_without_name(self, mock_get):
        """D. UserInfo without name: Fallback identity must be non-null ('LinkedIn Member')"""
        userinfo_data = {
            "sub": "linkedin-no-name-999",
            "email": "noname@example.com"
        }
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = userinfo_data
        mock_get.return_value = mock_response

        res = asyncio.run(self.linkedin_client.get_user_info("mock_token"))

        self.assertEqual(res["full_name"], "LinkedIn Member")
        self.assertEqual(res["username"], "noname@example.com")

    @patch("httpx.AsyncClient.get")
    def test_e_missing_sub_fails_cleanly(self, mock_get):
        """E. Missing sub claim must fail cleanly"""
        userinfo_data = {
            "name": "Invalid Userinfo"
        }
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = userinfo_data
        mock_get.return_value = mock_response

        with self.assertRaises(ValueError) as ctx:
            asyncio.run(self.linkedin_client.get_user_info("mock_token"))
        self.assertIn("missing required 'sub' claim", str(ctx.exception))

    @patch("httpx.AsyncClient.get")
    def test_f_userinfo_403_raises_http_status_error(self, mock_get):
        """F. UserInfo 403 raises HTTPStatusError, controlled error handling"""
        mock_response = MagicMock()
        mock_response.status_code = 403
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError("403 Forbidden", request=MagicMock(), response=mock_response)
        mock_get.return_value = mock_response

        with self.assertRaises(httpx.HTTPStatusError):
            asyncio.run(self.linkedin_client.get_user_info("mock_token"))

    @patch("httpx.AsyncClient.get")
    def test_g_verify_v2_me_is_not_called(self, mock_get):
        """G. Verify /v2/me is NOT called during OIDC account discovery"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "sub": "li_sub_g",
            "name": "LinkedIn User G",
            "email": "user_g@example.com"
        }
        mock_get.return_value = mock_response

        with patch("app.api.v1.social_accounts.get_platform_client") as mock_get_client:
            mock_client = MagicMock()
            mock_client.exchange_code_for_token = AsyncMock(return_value={"access_token": "tok_g", "expires_in": 3600})
            mock_client.get_user_info = AsyncMock(return_value={
                "user_id": "li_sub_g",
                "full_name": "LinkedIn User G",
                "username": "user_g@example.com",
                "avatar_url": None,
                "profile_url": None
            })
            mock_client.get_organizations = AsyncMock(return_value=[])
            mock_get_client.return_value = mock_client

            valid_state = make_state_token({"user_id": 1, "provider": "linkedin"})
            res = self.client.get(f"/api/v1/social-accounts/connect/callback?code=li_code_g&state={valid_state}")
            self.assertEqual(res.status_code, 200)

            # Ensure /v2/me was never passed to any request
            for call_args in mock_get.call_args_list:
                url_arg = call_args[0][0] if call_args[0] else ""
                self.assertNotIn("/v2/me", url_arg)

    @patch("app.api.v1.social_accounts.get_platform_client")
    def test_h_facebook_oauth_regression(self, mock_get_client):
        """H. Facebook OAuth regression check"""
        mock_client = MagicMock()
        mock_client.exchange_code_for_token = AsyncMock(return_value={"access_token": "fb_tok_h", "expires_in": 5184000})
        mock_client.get_user_pages = AsyncMock(return_value=[{"id": "fb_p_h", "name": "FB Page H", "access_token": "fb_p_tok"}])
        mock_get_client.return_value = mock_client

        valid_state = make_state_token({"user_id": 1, "provider": "facebook"})
        res = self.client.get(f"/api/v1/social-accounts/connect/callback?code=fb_code_h&state={valid_state}")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Connect Facebook", res.text)

    @patch("app.api.v1.social_accounts.get_platform_client")
    def test_i_youtube_oauth_regression(self, mock_get_client):
        """I. YouTube OAuth regression check"""
        mock_client = MagicMock()
        mock_client.exchange_code_for_token = AsyncMock(return_value={"access_token": "yt_tok_i", "expires_in": 3600})
        mock_client.get_channel_info = AsyncMock(return_value={"channel_id": "yt_c_i", "title": "YT Channel I", "subscriber_count": 100})
        mock_get_client.return_value = mock_client

        valid_state = make_state_token({"user_id": 1, "provider": "youtube"})
        res = self.client.get(f"/api/v1/social-accounts/connect/callback?code=yt_code_i&state={valid_state}")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Connect Youtube", res.text)

    def test_j_callback_error_and_persistence_integration(self):
        """J. OAuth destination selection persistence retains exact OIDC SocialAccount identity"""
        temp_id = "temp_li_j"
        oauth_temp_store[temp_id] = {
            "user_id": 1,
            "provider": "linkedin",
            "platform_id": 3,
            "access_token": "li_access_tok_j",
            "expires_in": 5184000,
            "destinations": [
                {
                    "provider": "linkedin",
                    "destination_type": "person",
                    "external_id": "li_sub_j123",
                    "id": "li_sub_j123",
                    "name": "LinkedIn Person J",
                    "username": "person_j@example.com",
                    "avatar_url": "https://example.com/j.jpg",
                    "type": "person",
                    "extra_data": {}
                }
            ]
        }
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": temp_id, "selected_ids": "li_sub_j123"}, follow_redirects=False)
        self.assertEqual(res.status_code, 303)

        acc = self.db.query(SocialAccount).filter(SocialAccount.account_id == "li_sub_j123").first()
        self.assertIsNotNone(acc)
        self.assertEqual(acc.username, "person_j@example.com")
        self.assertEqual(acc.display_name, "LinkedIn Person J")
        self.assertEqual(acc.avatar_url, "https://example.com/j.jpg")
        self.assertTrue(acc.is_connected)


if __name__ == "__main__":
    unittest.main()
