"""
Phase 2 Multi-Account Resolution & Ownership Tests using standard unittest
"""
import unittest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.base import Base, User, Platform, SocialAccount, PlatformTypeEnum
from app.repositories.social_account_repository import SocialAccountRepository
from app.services.social_account_service import SocialAccountService

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"


class TestSocialAccountResolution(unittest.TestCase):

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
        user1 = User(id=1, email="user1@example.com", hashed_password="pw", name="User One", is_active=True)
        user2 = User(id=2, email="user2@example.com", hashed_password="pw", name="User Two", is_active=True)
        self.db.add_all([user1, user2])

        self.db.commit()
        self.service = SocialAccountService(self.db)

    def tearDown(self):
        self.db.close()
        Base.metadata.drop_all(bind=self.engine)

    def test_user_with_zero_accounts(self):
        accounts = self.service.get_user_accounts(user_id=1)
        self.assertEqual(accounts, [])

        connected = self.service.get_connected_accounts(user_id=1)
        self.assertEqual(connected, [])

    def test_user_with_one_facebook_account(self):
        acc1 = SocialAccount(
            user_id=1, platform_id=1, account_id="fb_page_1", username="FB Page 1",
            access_token="token_fb_1", is_connected=True, is_active=True
        )
        self.db.add(acc1)
        self.db.commit()

        accounts = self.service.get_user_accounts_by_platform(user_id=1, platform_id=1)
        self.assertEqual(len(accounts), 1)
        self.assertEqual(accounts[0].account_id, "fb_page_1")

    def test_user_with_three_facebook_accounts(self):
        for i in range(1, 4):
            self.db.add(SocialAccount(
                user_id=1, platform_id=1, account_id=f"fb_page_{i}", username=f"FB Page {i}",
                access_token=f"token_fb_{i}", is_connected=True, is_active=True
            ))
        self.db.commit()

        accounts = self.service.get_user_accounts_by_platform(user_id=1, platform_id=1)
        self.assertEqual(len(accounts), 3)
        self.assertEqual([a.account_id for a in accounts], ["fb_page_1", "fb_page_2", "fb_page_3"])

    def test_user_with_multi_accounts_across_platforms(self):
        # 2 FB, 2 IG, 2 YT, 2 LI = 8 accounts total for User 1
        platforms = [(1, "fb"), (2, "ig"), (3, "yt"), (4, "li")]
        for p_id, prefix in platforms:
            for idx in (1, 2):
                self.db.add(SocialAccount(
                    user_id=1, platform_id=p_id, account_id=f"{prefix}_acc_{idx}", username=f"{prefix.upper()} Acc {idx}",
                    access_token=f"token_{prefix}_{idx}", is_connected=True, is_active=True
                ))
        self.db.commit()

        all_accounts = self.service.get_connected_accounts(user_id=1)
        self.assertEqual(len(all_accounts), 8)

        fb_accounts = self.service.get_connected_accounts_by_platform(user_id=1, platform_id=1)
        self.assertEqual(len(fb_accounts), 2)

        ig_accounts = self.service.get_connected_accounts_by_platform(user_id=1, platform_id=2)
        self.assertEqual(len(ig_accounts), 2)

    def test_exact_account_resolution_and_cross_user_isolation(self):
        acc1 = SocialAccount(
            id=101, user_id=1, platform_id=1, account_id="fb_user1", username="User1 FB",
            access_token="tok1", is_connected=True, is_active=True
        )
        acc2 = SocialAccount(
            id=102, user_id=2, platform_id=1, account_id="fb_user2", username="User2 FB",
            access_token="tok2", is_connected=True, is_active=True
        )
        self.db.add_all([acc1, acc2])
        self.db.commit()

        # User 1 resolves their own account -> Success
        resolved = self.service.resolve_account_ownership(user_id=1, social_account_id=101)
        self.assertEqual(resolved.id, 101)
        self.assertEqual(resolved.username, "User1 FB")

        # User 1 tries to resolve User 2's account -> Raises ValueError
        with self.assertRaises(ValueError):
            self.service.resolve_account_ownership(user_id=1, social_account_id=102)

    def test_disconnected_account_exclusion(self):
        active_acc = SocialAccount(
            id=201, user_id=1, platform_id=1, account_id="fb_active", username="Active FB",
            access_token="tok_active", is_connected=True, is_active=True
        )
        disconnected_acc = SocialAccount(
            id=202, user_id=1, platform_id=1, account_id="fb_disc", username="Disc FB",
            access_token="tok_disc", is_connected=False, is_active=True
        )
        self.db.add_all([active_acc, disconnected_acc])
        self.db.commit()

        connected = self.service.get_connected_accounts(user_id=1)
        self.assertEqual(len(connected), 1)
        self.assertEqual(connected[0].id, 201)

        with self.assertRaises(ValueError):
            self.service.resolve_account_ownership(user_id=1, social_account_id=202)

    def test_credential_resolution_per_account(self):
        acc_fb = SocialAccount(
            id=301, user_id=1, platform_id=1, account_id="fb_p1", username="FB Page P1",
            access_token="page_token_p1", is_connected=True, is_active=True,
            account_metadata={"access_token": "page_token_p1_override"}
        )
        self.db.add(acc_fb)
        self.db.commit()

        self.db.refresh(acc_fb)
        client, token = self.service.resolve_client_and_credential(acc_fb)
        self.assertEqual(token, "page_token_p1_override")
        self.assertEqual(client.platform, "facebook")


if __name__ == "__main__":
    unittest.main()
