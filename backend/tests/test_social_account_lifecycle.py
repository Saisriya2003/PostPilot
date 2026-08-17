import os
import unittest
import asyncio
from datetime import datetime
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database.connection import get_db
from app.core import security
from app.models.base import Base, User, Organization, TeamMember, Platform, SocialAccount, Post, PostPlatform, Schedule, PlatformTypeEnum, PostStatusEnum
from app.repositories.social_account_repository import SocialAccountRepository
from app.services.social_account_service import SocialAccountService
from app.services.scheduler_service import publish_due_schedule
from app.api.v1.social_accounts import oauth_temp_store

TEST_DB_FILE = "test_lifecycle.db"

class TestSocialAccountLifecycle(unittest.TestCase):

    def setUp(self):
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

        Base.metadata.drop_all(self.engine)
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.db = Session()

        def override_get_db():
            db = Session()
            try:
                yield db
            finally:
                db.close()

        # Seed Users
        self.user1 = User(id=1, email="user1@example.com", hashed_password="pw", name="User One", is_superuser=True)
        self.user2 = User(id=2, email="user2@example.com", hashed_password="pw", name="User Two", is_superuser=False)
        self.org1 = Organization(id=1, name="Org 1", slug="org-1")
        self.tm1 = TeamMember(user_id=1, organization_id=1, role="admin", status="active")
        self.tm2 = TeamMember(user_id=2, organization_id=1, role="editor", status="active")
        self.db.add_all([self.user1, self.user2, self.org1, self.tm1, self.tm2])

        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[security.get_current_user] = lambda: self.user1
        app.dependency_overrides[security.get_optional_current_user] = lambda: self.user1
        self.client = TestClient(app)

        # Seed Platforms
        self.fb_platform = Platform(id=1, name="Facebook", platform_type=PlatformTypeEnum.FACEBOOK)
        self.db.add(self.fb_platform)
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

    def test_a_connected_account_appears_in_connected_query(self):
        """A. Connected account appears in connected query"""
        acc = SocialAccount(user_id=1, platform_id=1, account_id="fb_a1", username="Page A1", access_token="tok_a1", is_connected=True, is_active=True, deleted_at=None)
        self.db.add(acc)
        self.db.commit()

        res = self.client.get("/api/v1/social-accounts/?user_id=1")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["account_id"], "fb_a1")

    def test_b_disconnect_account_behaviour(self):
        """B. Disconnect: is_connected=False, deleted_at=None, disappears from default connected query"""
        acc = SocialAccount(user_id=1, platform_id=1, account_id="fb_b1", username="Page B1", access_token="tok_b1", is_connected=True, is_active=True, deleted_at=None)
        self.db.add(acc)
        self.db.commit()

        res = self.client.post(f"/api/v1/social-accounts/{acc.id}/disconnect")
        self.assertEqual(res.status_code, 200)

        self.db.refresh(acc)
        self.assertFalse(acc.is_connected)
        self.assertFalse(acc.is_active)
        self.assertIsNone(acc.deleted_at)

        # Disappears from default connected list
        res_list = self.client.get("/api/v1/social-accounts/?user_id=1")
        self.assertEqual(len(res_list.json()), 0)

    def test_c_disconnected_account_retrievable_for_reconnect_ui(self):
        """C. Disconnected account remains retrievable for reconnect UI"""
        acc = SocialAccount(user_id=1, platform_id=1, account_id="fb_c1", username="Page C1", access_token="tok_c1", is_connected=False, is_active=False, deleted_at=None)
        self.db.add(acc)
        self.db.commit()

        res = self.client.get("/api/v1/social-accounts/?user_id=1&include_disconnected=true")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data), 1)
        self.assertFalse(data[0]["is_connected"])
        self.assertIsNone(data[0]["deleted_at"])

    def test_d_remove_performs_soft_delete(self):
        """D. Remove: deleted_at != None, is_connected=False, is_active=False. Row is NOT physically deleted."""
        acc = SocialAccount(user_id=1, platform_id=1, account_id="fb_d1", username="Page D1", access_token="tok_d1", is_connected=True, is_active=True, deleted_at=None)
        self.db.add(acc)
        self.db.commit()
        acc_id = acc.id

        res = self.client.delete(f"/api/v1/social-accounts/{acc_id}?user_id=1")
        self.assertEqual(res.status_code, 200)

        # Expire session cache to read latest database state
        self.db.expire_all()
        db_acc = self.db.query(SocialAccount).filter(SocialAccount.id == acc_id).first()
        self.assertIsNotNone(db_acc)
        self.assertIsNotNone(db_acc.deleted_at)
        self.assertFalse(db_acc.is_connected)
        self.assertFalse(db_acc.is_active)

    def test_e_removed_account_excluded_from_normal_queries(self):
        """E. Removed account excluded from normal queries"""
        acc = SocialAccount(user_id=1, platform_id=1, account_id="fb_e1", username="Page E1", access_token="tok_e1", is_connected=False, is_active=False, deleted_at=datetime.utcnow())
        self.db.add(acc)
        self.db.commit()

        # Query via repository
        user_accs = SocialAccountRepository.get_user_social_accounts(self.db, 1)
        self.assertEqual(len(user_accs), 0)

        # Query via API
        res = self.client.get("/api/v1/social-accounts/?user_id=1&include_disconnected=true")
        self.assertEqual(len(res.json()), 0)

    def test_f_removed_account_rejected_by_resolution(self):
        """F. Removed account rejected by ownership/publishing resolution"""
        acc = SocialAccount(user_id=1, platform_id=1, account_id="fb_f1", username="Page F1", access_token="tok_f1", is_connected=False, is_active=False, deleted_at=datetime.utcnow())
        self.db.add(acc)
        self.db.commit()

        service = SocialAccountService(self.db)
        with self.assertRaises(ValueError) as ctx:
            service.resolve_account_ownership(user_id=1, social_account_id=acc.id)
        self.assertIn("has been removed", str(ctx.exception))

    def test_g_cross_user_remove_attempt_rejected(self):
        """G. Cross-user remove attempt rejected with 403"""
        acc = SocialAccount(user_id=1, platform_id=1, account_id="fb_g1", username="Page G1", access_token="tok_g1", is_connected=True, is_active=True, deleted_at=None)
        self.db.add(acc)
        self.db.commit()

        app.dependency_overrides[security.get_current_user] = lambda: self.user2
        app.dependency_overrides[security.get_optional_current_user] = lambda: self.user2
        res = self.client.delete(f"/api/v1/social-accounts/{acc.id}?user_id=2")
        self.assertEqual(res.status_code, 403)

    def test_h_historical_post_platform_survives_remove(self):
        """H. Historical PostPlatform reference survives remove"""
        acc = SocialAccount(user_id=1, platform_id=1, account_id="fb_h1", username="Page H1", access_token="tok_h1", is_connected=True, is_active=True)
        self.db.add(acc)
        self.db.commit()

        post = Post(user_id=1, content="Test Post", caption="Test Caption")
        self.db.add(post)
        self.db.commit()

        pp = PostPlatform(post_id=post.id, platform_id=1, social_account_id=acc.id, status=PostStatusEnum.PUBLISHED)
        self.db.add(pp)
        self.db.commit()

        # Remove account
        self.client.delete(f"/api/v1/social-accounts/{acc.id}?user_id=1")

        self.db.expire_all()
        db_pp = self.db.query(PostPlatform).filter(PostPlatform.id == pp.id).first()
        self.assertIsNotNone(db_pp)
        self.assertEqual(db_pp.social_account_id, acc.id)

    def test_i_historical_schedule_survives_remove(self):
        """I. Historical Schedule reference survives remove"""
        acc = SocialAccount(user_id=1, platform_id=1, account_id="fb_i1", username="Page I1", access_token="tok_i1", is_connected=True, is_active=True)
        self.db.add(acc)
        self.db.commit()

        post = Post(user_id=1, content="Scheduled Post", caption="Test Caption")
        self.db.add(post)
        self.db.commit()

        sch = Schedule(post_id=post.id, social_account_id=acc.id, scheduled_at=datetime.utcnow(), is_sent=True)
        self.db.add(sch)
        self.db.commit()

        # Remove account
        self.client.delete(f"/api/v1/social-accounts/{acc.id}?user_id=1")

        self.db.expire_all()
        db_sch = self.db.query(Schedule).filter(Schedule.id == sch.id).first()
        self.assertIsNotNone(db_sch)
        self.assertEqual(db_sch.social_account_id, acc.id)

    def test_j_oauth_reconnect_disconnected_account_restores_same_id(self):
        """J. OAuth reconnect of disconnected account restores same SocialAccount.id"""
        acc = SocialAccount(user_id=1, platform_id=1, account_id="fb_j1", username="Page J1", access_token="tok_j1", is_connected=False, is_active=False, deleted_at=None)
        self.db.add(acc)
        self.db.commit()
        original_id = acc.id

        temp_id = "temp_session_j"
        oauth_temp_store[temp_id] = {
            "user_id": 1,
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "new_tok_j",
            "refresh_token": None,
            "expires_in": 3600,
            "destinations": [
                {"provider": "facebook", "external_id": "fb_j1", "id": "fb_j1", "name": "Page J1", "username": "Page J1", "extra_data": {}}
            ]
        }
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": temp_id, "selected_ids": "fb_j1"}, follow_redirects=False)
        self.assertEqual(res.status_code, 303)

        self.db.expire_all()
        accounts = self.db.query(SocialAccount).filter(SocialAccount.account_id == "fb_j1").all()
        self.assertEqual(len(accounts), 1)
        self.assertEqual(accounts[0].id, original_id)
        self.assertTrue(accounts[0].is_connected)

    def test_k_oauth_readd_removed_account_restores_same_id(self):
        """K. OAuth re-add of REMOVED account restores same SocialAccount.id"""
        acc = SocialAccount(user_id=1, platform_id=1, account_id="fb_k1", username="Page K1", access_token="old_tok_k", is_connected=False, is_active=False, deleted_at=datetime.utcnow())
        self.db.add(acc)
        self.db.commit()
        original_id = acc.id

        temp_id = "temp_session_k"
        oauth_temp_store[temp_id] = {
            "user_id": 1,
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "restored_tok_k",
            "refresh_token": None,
            "expires_in": 3600,
            "destinations": [
                {"provider": "facebook", "external_id": "fb_k1", "id": "fb_k1", "name": "Page K1 Restored", "username": "Page K1 Restored", "extra_data": {}}
            ]
        }
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": temp_id, "selected_ids": "fb_k1"}, follow_redirects=False)
        self.assertEqual(res.status_code, 303)

        self.db.expire_all()
        accounts = self.db.query(SocialAccount).filter(SocialAccount.account_id == "fb_k1").all()
        self.assertEqual(len(accounts), 1)
        self.assertEqual(accounts[0].id, original_id)
        self.assertTrue(accounts[0].is_connected)
        self.assertTrue(accounts[0].is_active)
        self.assertIsNone(accounts[0].deleted_at)
        self.assertEqual(accounts[0].access_token, "restored_tok_k")

    def test_l_oauth_readd_does_not_violate_unique_platform_account(self):
        """L. OAuth re-add does not violate unique_platform_account"""
        acc = SocialAccount(user_id=1, platform_id=1, account_id="fb_l1", username="Page L1", access_token="tok_l1", is_connected=False, is_active=False, deleted_at=datetime.utcnow())
        self.db.add(acc)
        self.db.commit()

        temp_id = "temp_session_l"
        oauth_temp_store[temp_id] = {
            "user_id": 1,
            "provider": "facebook",
            "platform_id": 1,
            "access_token": "tok_l1_new",
            "refresh_token": None,
            "expires_in": 3600,
            "destinations": [
                {"provider": "facebook", "external_id": "fb_l1", "id": "fb_l1", "name": "Page L1", "username": "Page L1", "extra_data": {}}
            ]
        }
        res = self.client.post("/api/v1/social-accounts/connect/save-selected", data={"temp_id": temp_id, "selected_ids": "fb_l1"}, follow_redirects=False)
        self.assertEqual(res.status_code, 303)

    def test_m_removing_page_a_does_not_affect_page_b(self):
        """M. Removing FB Page A does not affect FB Page B"""
        acc_a = SocialAccount(user_id=1, platform_id=1, account_id="fb_m_a", username="Page A", access_token="tok_a", is_connected=True, is_active=True)
        acc_b = SocialAccount(user_id=1, platform_id=1, account_id="fb_m_b", username="Page B", access_token="tok_b", is_connected=True, is_active=True)
        self.db.add_all([acc_a, acc_b])
        self.db.commit()

        # Remove Page A
        self.client.delete(f"/api/v1/social-accounts/{acc_a.id}?user_id=1")

        self.db.expire_all()
        self.assertIsNotNone(acc_a.deleted_at)
        self.assertIsNone(acc_b.deleted_at)
        self.assertTrue(acc_b.is_connected)

    def test_n_disconnecting_page_a_does_not_affect_page_b(self):
        """N. Disconnecting FB Page A does not affect FB Page B"""
        acc_a = SocialAccount(user_id=1, platform_id=1, account_id="fb_n_a", username="Page A", access_token="tok_a", is_connected=True, is_active=True)
        acc_b = SocialAccount(user_id=1, platform_id=1, account_id="fb_n_b", username="Page B", access_token="tok_b", is_connected=True, is_active=True)
        self.db.add_all([acc_a, acc_b])
        self.db.commit()

        # Disconnect Page A
        self.client.post(f"/api/v1/social-accounts/{acc_a.id}/disconnect")

        self.db.expire_all()
        self.assertFalse(acc_a.is_connected)
        self.assertTrue(acc_b.is_connected)

    def test_o_removed_scheduled_destination_fails(self):
        """O. Removed scheduled destination fails without substituting another account"""
        acc = SocialAccount(user_id=1, platform_id=1, account_id="fb_o1", username="Page O1", access_token="tok_o1", is_connected=False, is_active=False, deleted_at=datetime.utcnow())
        self.db.add(acc)
        self.db.commit()

        post = Post(id=100, user_id=1, content="Scheduled Post Test O", caption="Caption O")
        self.db.add(post)
        self.db.commit()

        sch = Schedule(id=200, post_id=100, social_account_id=acc.id, scheduled_at=datetime.utcnow(), is_sent=False)
        self.db.add(sch)
        self.db.commit()

        result = asyncio.run(publish_due_schedule(self.db, 200))
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "account_removed")


if __name__ == "__main__":
    unittest.main()
