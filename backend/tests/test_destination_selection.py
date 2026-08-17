import unittest
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.base import Base, User, Platform, SocialAccount, PlatformTypeEnum, Post, PostPlatform, Schedule
from app.repositories.social_account_repository import SocialAccountRepository
from app.api.v1.social_accounts import list_accounts
from app.api.v1.posts import create_post, PostIn


class TestDestinationSelectionSourceOfTruth(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.db = self.SessionLocal()

        # Seed test users
        self.user1 = User(id=1, email="user1@example.com", hashed_password="pw", name="user1", is_superuser=True)
        self.user2 = User(id=2, email="user2@example.com", hashed_password="pw", name="user2", is_superuser=False)
        self.db.add_all([self.user1, self.user2])

        # Seed platforms (1=Instagram, 2=Facebook, 3=Twitter, 4=LinkedIn, 5=YouTube)
        self.p_ig = Platform(id=1, name="Instagram", platform_type=PlatformTypeEnum.INSTAGRAM)
        self.p_fb = Platform(id=2, name="Facebook", platform_type=PlatformTypeEnum.FACEBOOK)
        self.p_tw = Platform(id=3, name="Twitter", platform_type=PlatformTypeEnum.TWITTER)
        self.p_li = Platform(id=4, name="LinkedIn", platform_type=PlatformTypeEnum.LINKEDIN)
        self.p_yt = Platform(id=5, name="YouTube", platform_type=PlatformTypeEnum.YOUTUBE)
        self.db.add_all([self.p_ig, self.p_fb, self.p_tw, self.p_li, self.p_yt])
        self.db.commit()

        # Account A: User 1 Connected Facebook Account
        self.acc_conn_fb = SocialAccount(
            id=101, user_id=1, platform_id=2, account_id="fb_101",
            username="FB Page 101", display_name="FB Page 101",
            access_token="tok_101", is_connected=True, is_active=True, deleted_at=None
        )
        # Account B: User 1 Disconnected Facebook Account
        self.acc_disc_fb = SocialAccount(
            id=102, user_id=1, platform_id=2, account_id="fb_102",
            username="FB Page 102", display_name="FB Page 102",
            access_token="tok_102", is_connected=False, is_active=False, deleted_at=None
        )
        # Account C: User 1 Removed (Archived) Instagram Account
        self.acc_rem_ig = SocialAccount(
            id=103, user_id=1, platform_id=1, account_id="ig_103",
            username="IG Page 103", display_name="IG Page 103",
            access_token="tok_103", is_connected=False, is_active=False, deleted_at=datetime.now(timezone.utc)
        )
        # Account D: User 1 Inactive Instagram Account
        self.acc_inact_ig = SocialAccount(
            id=104, user_id=1, platform_id=1, account_id="ig_104",
            username="IG Page 104", display_name="IG Page 104",
            access_token="tok_104", is_connected=True, is_active=False, deleted_at=None
        )
        # Account E: User 2 Connected Facebook Account (Other User)
        self.acc_user2_fb = SocialAccount(
            id=105, user_id=2, platform_id=2, account_id="fb_105",
            username="User2 FB Page", display_name="User2 FB Page",
            access_token="tok_105", is_connected=True, is_active=True, deleted_at=None
        )
        self.db.add_all([self.acc_conn_fb, self.acc_disc_fb, self.acc_rem_ig, self.acc_inact_ig, self.acc_user2_fb])
        self.db.commit()

    def tearDown(self):
        self.db.close()
        Base.metadata.drop_all(self.engine)

    def test_A_canonical_repo_query_connected_accounts_only(self):
        """Test A: Connected accounts returned, disconnected/removed/inactive/other user excluded."""
        accounts = SocialAccountRepository.get_connected_social_accounts(self.db, user_id=1)
        account_ids = [a.id for a in accounts]
        self.assertEqual(account_ids, [101])

    def test_B_endpoint_default_excludes_disconnected(self):
        """Test B: GET /social-accounts defaults to returning connected active accounts only."""
        res = list_accounts(db=self.db, user_id=1, include_disconnected=False, status=None)
        res_ids = [a["id"] for a in res]
        self.assertEqual(res_ids, [101])
        self.assertNotIn(102, res_ids)

    def test_C_endpoint_excludes_removed_accounts(self):
        """Test C: Removed accounts (deleted_at is not null) are excluded even when include_disconnected=True."""
        res = list_accounts(db=self.db, user_id=1, include_disconnected=True, status="all")
        res_ids = [a["id"] for a in res]
        self.assertIn(101, res_ids)
        self.assertIn(102, res_ids)
        self.assertNotIn(103, res_ids)  # Removed account 103 excluded

    def test_D_create_post_with_connected_account_succeeds(self):
        """Test F: Post creation with connected selected account succeeds."""
        payload = PostIn(
            caption="Test post for destination selection",
            user_id=1,
            social_account_ids=[101]
        )
        result = create_post(payload=payload, current_user=self.user1, db=self.db)
        self.assertIsNotNone(result)
        self.assertEqual(result["user_id"], 1)

    def test_E_create_post_with_disconnected_account_rejected(self):
        """Test G: Post creation with disconnected selected account is rejected (400 Bad Request)."""
        from fastapi import HTTPException
        payload = PostIn(
            caption="Test post for disconnected account",
            user_id=1,
            social_account_ids=[102]
        )
        with self.assertRaises(HTTPException) as ctx:
            create_post(payload=payload, current_user=self.user1, db=self.db)
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("disconnected", ctx.exception.detail)

    def test_F_create_post_with_other_user_account_rejected(self):
        """Test I: Post creation with another user's selected account is rejected (403 Forbidden)."""
        from fastapi import HTTPException
        payload = PostIn(
            caption="Test post for unauthorized account",
            user_id=1,
            social_account_ids=[105]  # Belongs to user 2
        )
        with self.assertRaises(HTTPException) as ctx:
            create_post(payload=payload, current_user=self.user1, db=self.db)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("Not authorized", ctx.exception.detail)


if __name__ == "__main__":
    unittest.main()
