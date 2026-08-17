"""
Phase 3 Account-Level API Contract & Validation Tests using standard unittest
"""
import unittest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.base import Base, User, Platform, SocialAccount, Post, PostStatusEnum, PlatformTypeEnum
from app.repositories.social_account_repository import SocialAccountRepository

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"


class TestAccountLevelAPIContracts(unittest.TestCase):

    def setUp(self):
        self.engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        Base.metadata.create_all(bind=self.engine)

        self.db = TestingSessionLocal()

        # Seed platforms
        fb_platform = Platform(id=1, name="Facebook", platform_type=PlatformTypeEnum.FACEBOOK, is_active=True)
        ig_platform = Platform(id=2, name="Instagram", platform_type=PlatformTypeEnum.INSTAGRAM, is_active=True)
        yt_platform = Platform(id=3, name="YouTube", platform_type=PlatformTypeEnum.YOUTUBE, is_active=True)
        li_platform = Platform(id=4, name="LinkedIn", platform_type=PlatformTypeEnum.LINKEDIN, is_active=True)
        self.db.add_all([fb_platform, ig_platform, yt_platform, li_platform])

        # Seed Users
        user_a = User(id=1, email="usera@example.com", hashed_password="pw", name="User A", is_active=True)
        user_b = User(id=2, email="userb@example.com", hashed_password="pw", name="User B", is_active=True)
        self.db.add_all([user_a, user_b])

        # Seed User A accounts
        self.page_a = SocialAccount(id=10, user_id=1, platform_id=1, account_id="fb_page_a", username="FB Page A", access_token="tok_a", is_connected=True, is_active=True)
        self.page_b = SocialAccount(id=11, user_id=1, platform_id=1, account_id="fb_page_b", username="FB Page B", access_token="tok_b", is_connected=True, is_active=True)
        self.yt_channel_a = SocialAccount(id=12, user_id=1, platform_id=3, account_id="yt_chan_a", username="YT Channel A", access_token="tok_yt", is_connected=True, is_active=True)
        self.li_company_a = SocialAccount(id=13, user_id=1, platform_id=4, account_id="urn:li:organization:1", username="LinkedIn Company A", access_token="tok_li", is_connected=True, is_active=True)
        self.disconnected_acc = SocialAccount(id=14, user_id=1, platform_id=1, account_id="fb_disc", username="Disc FB", access_token="tok_disc", is_connected=False, is_active=True)

        # Seed User B account
        self.user_b_acc = SocialAccount(id=20, user_id=2, platform_id=1, account_id="fb_user_b", username="User B FB", access_token="tok_b", is_connected=True, is_active=True)

        self.db.add_all([self.page_a, self.page_b, self.yt_channel_a, self.li_company_a, self.disconnected_acc, self.user_b_acc])

        # Seed Post for User A
        self.post_a = Post(id=100, user_id=1, caption="Test post caption", status=PostStatusEnum.DRAFT)
        self.db.add(self.post_a)

        self.db.commit()

    def tearDown(self):
        self.db.close()
        Base.metadata.drop_all(bind=self.engine)

    def resolve_destination_helper(self, user_id: int, social_account_ids: list | None = None, platform_ids: list | None = None):
        """Helper mirroring backend API contract destination resolution"""
        social_accounts = []
        if social_account_ids:
            # Precedence rule: normalize duplicates and resolve each exact account
            normalized_ids = list(dict.fromkeys(social_account_ids))
            for acc_id in normalized_ids:
                acc = SocialAccountRepository.resolve_user_social_account(
                    db=self.db, user_id=user_id, social_account_id=acc_id
                )
                social_accounts.append(acc)
        elif platform_ids:
            # LEGACY_PLATFORM_ID_COMPATIBILITY
            social_accounts = SocialAccountRepository.get_connected_social_accounts(db=self.db, user_id=user_id)
            social_accounts = [a for a in social_accounts if a.platform_id in platform_ids]
        return social_accounts

    def test_1_multiple_facebook_pages_resolution(self):
        """TEST 1: User has FB Page A & FB Page B -> Request social_account_ids = [10, 11] -> Resolves both exact destinations"""
        resolved = self.resolve_destination_helper(user_id=1, social_account_ids=[10, 11])
        self.assertEqual(len(resolved), 2)
        self.assertEqual([a.id for a in resolved], [10, 11])
        self.assertEqual([a.username for a in resolved], ["FB Page A", "FB Page B"])

    def test_2_cross_platform_exact_accounts_resolution(self):
        """TEST 2: User requests FB Page A, YT Channel A, LinkedIn Company A -> Resolves 3 exact SocialAccounts"""
        resolved = self.resolve_destination_helper(user_id=1, social_account_ids=[10, 12, 13])
        self.assertEqual(len(resolved), 3)
        self.assertEqual([a.id for a in resolved], [10, 12, 13])

    def test_3_cross_user_account_request_rejected(self):
        """TEST 3: User A attempts User B's account (id=20) -> Rejected with Access Denied"""
        with self.assertRaises(ValueError) as ctx:
            self.resolve_destination_helper(user_id=1, social_account_ids=[20])
        self.assertIn("Access denied", str(ctx.exception))

    def test_4_disconnected_account_request_rejected(self):
        """TEST 4: Disconnected account requested (id=14) -> Rejected"""
        with self.assertRaises(ValueError) as ctx:
            self.resolve_destination_helper(user_id=1, social_account_ids=[14])
        self.assertIn("disconnected or inactive", str(ctx.exception))

    def test_5_nonexistent_account_request_rejected(self):
        """TEST 5: Nonexistent social_account_id (id=999) -> Rejected"""
        with self.assertRaises(ValueError) as ctx:
            self.resolve_destination_helper(user_id=1, social_account_ids=[999])
        self.assertIn("not found", str(ctx.exception))

    def test_6_duplicate_social_account_ids_normalized(self):
        """TEST 6: Duplicate social_account_ids [10, 10, 11] -> Deterministically normalized to [10, 11]"""
        resolved = self.resolve_destination_helper(user_id=1, social_account_ids=[10, 10, 11])
        self.assertEqual(len(resolved), 2)
        self.assertEqual([a.id for a in resolved], [10, 11])

    def test_7_legacy_platform_ids_fallback(self):
        """TEST 7: Legacy platform_ids request [1] -> Resolves active connected FB accounts"""
        resolved = self.resolve_destination_helper(user_id=1, platform_ids=[1])
        self.assertEqual(len(resolved), 2)
        self.assertEqual([a.id for a in resolved], [10, 11])

    def test_8_social_account_ids_precedence_over_platform_ids(self):
        """TEST 8: Both social_account_ids AND platform_ids supplied -> social_account_ids take precedence"""
        resolved = self.resolve_destination_helper(user_id=1, social_account_ids=[10], platform_ids=[1, 3, 4])
        self.assertEqual(len(resolved), 1)
        self.assertEqual(resolved[0].id, 10)


if __name__ == "__main__":
    unittest.main()
