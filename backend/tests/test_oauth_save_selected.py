import unittest
import os
from datetime import datetime
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database.connection import get_db
from app.models.base import Base, User, Platform, SocialAccount, PlatformTypeEnum
from app.api.v1.social_accounts import oauth_temp_store

class TestOAuthSaveSelectedPersistence(unittest.TestCase):
    def setUp(self):
        # Use file-backed SQLite database with check_same_thread=False for thread safety
        self.engine = create_engine(
            "sqlite:///test_oauth_save_selected.db",
            connect_args={"check_same_thread": False},
            echo=False
        )
        from sqlalchemy import event
        @event.listens_for(self.engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.db = Session()

        # Seed initial test User and Platform
        self.user = User(id=1, email="oauth_user@example.com", hashed_password="pw", is_active=True)
        self.platform_fb = Platform(id=1, name="Facebook", platform_type=PlatformTypeEnum.FACEBOOK)
        self.db.add_all([self.user, self.platform_fb])
        self.db.commit()

        # Override get_db dependency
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
        Base.metadata.drop_all(self.engine)
        if os.path.exists("test_oauth_save_selected.db"):
            try:
                os.remove("test_oauth_save_selected.db")
            except Exception:
                pass

    def test_a_username_none_uses_page_name(self):
        """A. Facebook Page with username=None uses page name as fallback"""
        temp_id = "temp_session_test_a"
        oauth_temp_store[temp_id] = {
            "user_id": 1,
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "user_tok_a",
            "refresh_token": None,
            "expires_in": 3600,
            "destinations": [
                {
                    "provider": "facebook",
                    "destination_type": "page",
                    "external_id": "page_id_100",
                    "id": "page_id_100",
                    "name": "My Awesome Business Page",
                    "username": None,
                    "avatar_url": "https://example.com/pic.jpg",
                    "followers_count": 50,
                    "parent_id": None,
                    "type": "page",
                    "extra_data": {"id": "page_id_100", "name": "My Awesome Business Page", "access_token": "page_tok_100"}
                }
            ]
        }
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": temp_id, "selected_ids": "page_id_100"}, follow_redirects=False)
        self.assertEqual(res.status_code, 303)
        acc = self.db.query(SocialAccount).filter(SocialAccount.account_id == "page_id_100").first()
        self.assertIsNotNone(acc)
        self.assertEqual(acc.username, "My Awesome Business Page")

    def test_b_username_and_name_none_uses_external_id(self):
        """B. Facebook Page with username and name both None uses external_id as fallback"""
        temp_id = "temp_session_test_b"
        oauth_temp_store[temp_id] = {
            "user_id": 1,
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "user_tok_b",
            "refresh_token": None,
            "expires_in": 3600,
            "destinations": [
                {
                    "provider": "facebook",
                    "destination_type": "page",
                    "external_id": "999888777",
                    "id": "999888777",
                    "name": None,
                    "username": None,
                    "avatar_url": None,
                    "followers_count": 0,
                    "parent_id": None,
                    "type": "page",
                    "extra_data": {"id": "999888777", "access_token": "page_tok_b"}
                }
            ]
        }
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": temp_id, "selected_ids": "999888777"}, follow_redirects=False)
        self.assertEqual(res.status_code, 303)
        acc = self.db.query(SocialAccount).filter(SocialAccount.account_id == "999888777").first()
        self.assertIsNotNone(acc)
        self.assertEqual(acc.username, "999888777")

    def test_c_multiple_pages_persist_atomically(self):
        """C. Multiple Facebook Pages selected persist atomically"""
        temp_id = "temp_session_test_c"
        oauth_temp_store[temp_id] = {
            "user_id": 1,
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "user_tok_c",
            "refresh_token": None,
            "expires_in": 3600,
            "destinations": [
                {"provider": "facebook", "external_id": "page_c1", "id": "page_c1", "name": "Page C1", "username": "page_c1_user", "avatar_url": None, "extra_data": {"access_token": "tok_c1"}},
                {"provider": "facebook", "external_id": "page_c2", "id": "page_c2", "name": "Page C2", "username": "page_c2_user", "avatar_url": None, "extra_data": {"access_token": "tok_c2"}}
            ]
        }
        res = self.client.post(
            "/api/v1/social-accounts/connect/save-selected",
            data="temp_id=" + temp_id + "&selected_ids=page_c1&selected_ids=page_c2",
            headers={"content-type": "application/x-www-form-urlencoded"},
            follow_redirects=False
        )
        self.assertEqual(res.status_code, 303)
        accs = self.db.query(SocialAccount).filter(SocialAccount.platform_id == 1).all()
        self.assertEqual(len(accs), 2)

    def test_d_reconnect_existing_page_updates_row(self):
        """D. Existing Facebook Page reconnect updates row without duplicate"""
        existing = SocialAccount(user_id=1, platform_id=1, account_id="page_d1", username="Old Name", access_token="old_tok", is_connected=True)
        self.db.add(existing)
        self.db.commit()

        temp_id = "temp_session_test_d"
        oauth_temp_store[temp_id] = {
            "user_id": 1,
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "new_user_tok",
            "refresh_token": None,
            "expires_in": 3600,
            "destinations": [
                {"provider": "facebook", "external_id": "page_d1", "id": "page_d1", "name": "Updated Name", "username": "Updated Name", "avatar_url": None, "extra_data": {"access_token": "new_page_tok"}}
            ]
        }
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": temp_id, "selected_ids": "page_d1"}, follow_redirects=False)
        self.assertEqual(res.status_code, 303)
        accs = self.db.query(SocialAccount).filter(SocialAccount.account_id == "page_d1").all()
        self.assertEqual(len(accs), 1)
        self.assertEqual(accs[0].username, "Updated Name")
        self.assertEqual(accs[0].access_token, "new_page_tok")

    def test_e_integrity_error_rolls_back_entire_transaction(self):
        """E. Second selected destination causing error triggers db.rollback and zero partial persistence"""
        temp_id = "temp_session_test_e"
        oauth_temp_store[temp_id] = {
            "user_id": 99999,  # invalid user_id triggers FK IntegrityError
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "user_tok_e",
            "refresh_token": None,
            "expires_in": 3600,
            "destinations": [
                {"provider": "facebook", "external_id": "page_e1", "id": "page_e1", "name": "Page E1", "username": "e1", "avatar_url": None, "extra_data": {}},
                {"provider": "facebook", "external_id": "page_e2", "id": "page_e2", "name": "Page E2", "username": "e2", "avatar_url": None, "extra_data": {}}
            ]
        }
        res = self.client.post(
            "/api/v1/social-accounts/connect/save-selected",
            data="temp_id=" + temp_id + "&selected_ids=page_e1&selected_ids=page_e2",
            headers={"content-type": "application/x-www-form-urlencoded"},
            follow_redirects=False
        )
        self.assertEqual(res.status_code, 500)
        accs = self.db.query(SocialAccount).filter(SocialAccount.account_id.in_(["page_e1", "page_e2"])).all()
        self.assertEqual(len(accs), 0)

    def test_f_commit_failure_preserves_temp_session(self):
        """F. On commit failure, temp_id remains available in oauth_temp_store"""
        temp_id = "temp_session_test_f"
        oauth_temp_store[temp_id] = {
            "user_id": 99999,  # invalid user_id triggers FK IntegrityError
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "user_tok_f",
            "refresh_token": None,
            "expires_in": 3600,
            "destinations": [
                {"provider": "facebook", "external_id": "page_f1", "id": "page_f1", "name": "Page F1", "username": "f1", "avatar_url": None, "extra_data": {}}
            ]
        }
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": temp_id, "selected_ids": "page_f1"}, follow_redirects=False)
        self.assertEqual(res.status_code, 500)
        self.assertIn(temp_id, oauth_temp_store)

    def test_g_successful_commit_removes_temp_session(self):
        """G. On successful commit, temp_id is removed from oauth_temp_store"""
        temp_id = "temp_session_test_g"
        oauth_temp_store[temp_id] = {
            "user_id": 1,
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "user_tok_g",
            "refresh_token": None,
            "expires_in": 3600,
            "destinations": [
                {"provider": "facebook", "external_id": "page_g1", "id": "page_g1", "name": "Page G1", "username": "g1", "avatar_url": None, "extra_data": {}}
            ]
        }
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": temp_id, "selected_ids": "page_g1"}, follow_redirects=False)
        self.assertEqual(res.status_code, 303)
        self.assertNotIn(temp_id, oauth_temp_store)

    def test_h_page_access_token_is_stored(self):
        """H. Facebook Page specific access token stored in SocialAccount.access_token"""
        temp_id = "temp_session_test_h"
        oauth_temp_store[temp_id] = {
            "user_id": 1,
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "PARENT_USER_ACCESS_TOKEN",
            "refresh_token": "PARENT_REFRESH_TOKEN",
            "expires_in": 3600,
            "destinations": [
                {
                    "provider": "facebook",
                    "destination_type": "page",
                    "external_id": "page_h1",
                    "id": "page_h1",
                    "name": "Page H1",
                    "username": "h1",
                    "avatar_url": None,
                    "extra_data": {"access_token": "PAGE_SPECIFIC_ACCESS_TOKEN"}
                }
            ]
        }
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": temp_id, "selected_ids": "page_h1"}, follow_redirects=False)
        self.assertEqual(res.status_code, 303)
        acc = self.db.query(SocialAccount).filter(SocialAccount.account_id == "page_h1").first()
        self.assertEqual(acc.access_token, "PAGE_SPECIFIC_ACCESS_TOKEN")
        self.assertIsNone(acc.refresh_token)

    def test_i_invalid_selected_id_returns_400_without_mutation(self):
        """I. Invalid selected_id returns 400 and causes no database mutation"""
        temp_id = "temp_session_test_i"
        oauth_temp_store[temp_id] = {
            "user_id": 1,
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "user_tok_i",
            "refresh_token": None,
            "expires_in": 3600,
            "destinations": [
                {"provider": "facebook", "external_id": "page_i1", "id": "page_i1", "name": "Page I1", "username": "i1", "avatar_url": None, "extra_data": {}}
            ]
        }
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": temp_id, "selected_ids": "INVALID_ID"}, follow_redirects=False)
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["detail"], "No valid destinations selected for this OAuth session.")
        accs = self.db.query(SocialAccount).filter(SocialAccount.account_id == "page_i1").all()
        self.assertEqual(len(accs), 0)

    def test_j_existing_http_exception_preserves_status_code(self):
        """J. Invalid temp_id raises HTTPException 400, preserved rather than converted to 500"""
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": "NON_EXISTENT_TEMP_ID", "selected_ids": "123"}, follow_redirects=False)
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["detail"], "Invalid or expired selection session.")

    def test_k_avatar_url_exceeding_500_chars_persists_untruncated(self):
        """Test A: Persist avatar_url with length > 500 characters without truncation"""
        long_avatar_url = "https://scontent-iad3-1.xx.fbcdn.net/v/t39.30808-1/image.jpg?" + ("x" * 600)
        temp_id = "temp_session_test_k"
        oauth_temp_store[temp_id] = {
            "user_id": 1,
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "user_tok_k",
            "refresh_token": None,
            "expires_in": 3600,
            "destinations": [
                {
                    "provider": "facebook",
                    "destination_type": "page",
                    "external_id": "page_k1",
                    "id": "page_k1",
                    "name": "Long Avatar Page",
                    "username": "long_avatar",
                    "avatar_url": long_avatar_url,
                    "extra_data": {"access_token": "page_tok_k"}
                }
            ]
        }
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": temp_id, "selected_ids": "page_k1"}, follow_redirects=False)
        self.assertEqual(res.status_code, 303)
        acc = self.db.query(SocialAccount).filter(SocialAccount.account_id == "page_k1").first()
        self.assertIsNotNone(acc)
        self.assertEqual(acc.avatar_url, long_avatar_url)
        self.assertGreater(len(acc.avatar_url), 500)

    def test_l_reconnect_existing_account_with_long_avatar_url(self):
        """Test B: Reconnect/update existing SocialAccount using a >500 char avatar URL"""
        existing = SocialAccount(user_id=1, platform_id=1, account_id="page_l1", username="Page L1", access_token="tok_l1", avatar_url="https://example.com/short.jpg", is_connected=True)
        self.db.add(existing)
        self.db.commit()

        updated_long_avatar_url = "https://scontent-iad3-1.xx.fbcdn.net/v/t39.30808-1/updated.jpg?" + ("y" * 550)
        temp_id = "temp_session_test_l"
        oauth_temp_store[temp_id] = {
            "user_id": 1,
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "user_tok_l",
            "refresh_token": None,
            "expires_in": 3600,
            "destinations": [
                {
                    "provider": "facebook",
                    "external_id": "page_l1",
                    "id": "page_l1",
                    "name": "Page L1",
                    "username": "Page L1",
                    "avatar_url": updated_long_avatar_url,
                    "extra_data": {"access_token": "new_page_tok_l"}
                }
            ]
        }
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": temp_id, "selected_ids": "page_l1"}, follow_redirects=False)
        self.assertEqual(res.status_code, 303)
        acc = self.db.query(SocialAccount).filter(SocialAccount.account_id == "page_l1").first()
        self.assertEqual(acc.avatar_url, updated_long_avatar_url)
        self.assertGreater(len(acc.avatar_url), 500)

    def test_m_normal_short_avatar_url_works(self):
        """Test C: Normal short avatar URL continues working"""
        temp_id = "temp_session_test_m"
        short_url = "https://example.com/avatar.png"
        oauth_temp_store[temp_id] = {
            "user_id": 1,
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "user_tok_m",
            "refresh_token": None,
            "expires_in": 3600,
            "destinations": [
                {"provider": "facebook", "external_id": "page_m1", "id": "page_m1", "name": "Page M1", "username": "m1", "avatar_url": short_url, "extra_data": {}}
            ]
        }
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": temp_id, "selected_ids": "page_m1"}, follow_redirects=False)
        self.assertEqual(res.status_code, 303)
        acc = self.db.query(SocialAccount).filter(SocialAccount.account_id == "page_m1").first()
        self.assertEqual(acc.avatar_url, short_url)

    def test_n_null_avatar_url_works(self):
        """Test D: avatar_url=None continues working"""
        temp_id = "temp_session_test_n"
        oauth_temp_store[temp_id] = {
            "user_id": 1,
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "user_tok_n",
            "refresh_token": None,
            "expires_in": 3600,
            "destinations": [
                {"provider": "facebook", "external_id": "page_n1", "id": "page_n1", "name": "Page N1", "username": "n1", "avatar_url": None, "extra_data": {}}
            ]
        }
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": temp_id, "selected_ids": "page_n1"}, follow_redirects=False)
        self.assertEqual(res.status_code, 303)
        acc = self.db.query(SocialAccount).filter(SocialAccount.account_id == "page_n1").first()
        self.assertIsNone(acc.avatar_url)

if __name__ == "__main__":
    unittest.main()
