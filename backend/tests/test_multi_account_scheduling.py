"""Unit and Integration Tests for Phase 5 Multi-Account Scheduling Execution."""
import unittest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.base import Base, User, Platform, SocialAccount, Post, PostPlatform, Schedule, PostStatusEnum
from app.services.scheduler_service import find_due_schedules, publish_due_schedule, process_due_schedules


class TestMultiAccountScheduling(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        # Create in-memory SQLite database
        self.engine = create_engine("sqlite:///:memory:", echo=False)
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.db = Session()

        # Seed test data
        self.user_a = User(id=1, email="user_a@example.com", hashed_password="pw")
        self.user_b = User(id=2, email="user_b@example.com", hashed_password="pw")
        self.db.add_all([self.user_a, self.user_b])

        self.platform_fb = Platform(id=1, name="Facebook", platform_type="facebook")
        self.platform_ig = Platform(id=2, name="Instagram", platform_type="instagram")
        self.platform_yt = Platform(id=3, name="YouTube", platform_type="youtube")
        self.platform_li = Platform(id=4, name="LinkedIn", platform_type="linkedin")
        self.db.add_all([self.platform_fb, self.platform_ig, self.platform_yt, self.platform_li])

        # User A Social Accounts
        self.acc_fb_a = SocialAccount(id=41, user_id=1, platform_id=1, account_id="fb_page_a", username="fb_page_a", access_token="mock_token", is_connected=True, is_active=True)
        self.acc_fb_b = SocialAccount(id=42, user_id=1, platform_id=1, account_id="fb_page_b", username="fb_page_b", access_token="mock_token", is_connected=True, is_active=True)
        self.acc_fb_c = SocialAccount(id=43, user_id=1, platform_id=1, account_id="fb_page_c", username="fb_page_c", access_token="mock_token", is_connected=True, is_active=True)
        self.acc_ig_b = SocialAccount(id=52, user_id=1, platform_id=2, account_id="ig_account_b", username="ig_account_b", access_token="mock_token", is_connected=True, is_active=True)
        self.acc_yt_b = SocialAccount(id=62, user_id=1, platform_id=3, account_id="yt_channel_b", username="yt_channel_b", access_token="mock_token", is_connected=True, is_active=True)
        self.acc_li_co = SocialAccount(id=72, user_id=1, platform_id=4, account_id="li_company_a", username="li_company_a", access_token="mock_token", is_connected=True, is_active=True)

        # User B Social Account
        self.acc_user_b = SocialAccount(id=99, user_id=2, platform_id=1, account_id="fb_user_b", username="fb_user_b", access_token="mock_token", is_connected=True, is_active=True)

        self.db.add_all([
            self.acc_fb_a, self.acc_fb_b, self.acc_fb_c,
            self.acc_ig_b, self.acc_yt_b, self.acc_li_co, self.acc_user_b
        ])
        self.db.commit()

    def tearDown(self):
        self.db.close()
        Base.metadata.drop_all(self.engine)

    @patch("app.services.scheduler_service.PublishingService")
    async def test_1_same_platform_scheduling(self, mock_pub_service_cls):
        """TEST 1: FB Page A (41), FB Page B (42), FB Page C (43). Schedule [42, 43]. Execution must target only [42] and [43], never 41."""
        mock_instance = AsyncMock()
        mock_instance.publish_post.return_value = {"overall_status": "published", "platforms": []}
        mock_pub_service_cls.return_value = mock_instance

        past_time = datetime.utcnow() - timedelta(minutes=10)
        post = Post(id=101, user_id=1, caption="Same Platform Test", status=PostStatusEnum.SCHEDULED, scheduled_for=past_time)
        self.db.add(post)
        self.db.commit()

        # Schedule only Page B (42) and Page C (43)
        sch_b = Schedule(id=1, post_id=101, social_account_id=42, scheduled_at=past_time)
        sch_c = Schedule(id=2, post_id=101, social_account_id=43, scheduled_at=past_time)
        self.db.add_all([sch_b, sch_c])
        self.db.commit()

        res = await process_due_schedules(self.db)
        self.assertEqual(res["processed"], 2)

        # Verify PublishingService was called twice with exact social_account_ids
        calls = mock_instance.publish_post.call_args_list
        called_account_ids = [c.kwargs["social_account_ids"] for c in calls]
        self.assertIn([42], called_account_ids)
        self.assertIn([43], called_account_ids)
        self.assertNotIn([41], called_account_ids)

    @patch("app.services.scheduler_service.PublishingService")
    async def test_2_cross_platform_scheduling(self, mock_pub_service_cls):
        """TEST 2: Cross platform schedule [42, 52, 62, 72]. Exact IDs survive during execution."""
        mock_instance = AsyncMock()
        mock_instance.publish_post.return_value = {"overall_status": "published", "platforms": []}
        mock_pub_service_cls.return_value = mock_instance

        past_time = datetime.utcnow() - timedelta(minutes=5)
        post = Post(id=102, user_id=1, caption="Cross Platform Test", status=PostStatusEnum.SCHEDULED, scheduled_for=past_time)
        self.db.add(post)
        self.db.commit()

        target_ids = [42, 52, 62, 72]
        schedules = [Schedule(post_id=102, social_account_id=acc_id, scheduled_at=past_time) for acc_id in target_ids]
        self.db.add_all(schedules)
        self.db.commit()

        res = await process_due_schedules(self.db)
        self.assertEqual(res["processed"], 4)

        calls = mock_instance.publish_post.call_args_list
        executed_ids = [c.kwargs["social_account_ids"][0] for c in calls]
        self.assertEqual(sorted(executed_ids), sorted(target_ids))

    @patch("app.services.scheduler_service.PublishingService")
    async def test_3_disconnected_destination_handling(self, mock_pub_service_cls):
        """TEST 3: FB Page B (42) becomes disconnected before execution. Execution fails 42 with explicit error without substituting another account."""
        mock_instance = AsyncMock()
        mock_instance.publish_post.return_value = {"overall_status": "published", "platforms": []}
        mock_pub_service_cls.return_value = mock_instance

        past_time = datetime.utcnow() - timedelta(minutes=5)
        post = Post(id=103, user_id=1, caption="Disconnect Test", status=PostStatusEnum.SCHEDULED, scheduled_for=past_time)
        self.db.add(post)

        # Page B becomes disconnected
        self.acc_fb_b.is_connected = False
        self.db.commit()

        sch_a = Schedule(id=10, post_id=103, social_account_id=41, scheduled_at=past_time) # Page A connected
        sch_b = Schedule(id=11, post_id=103, social_account_id=42, scheduled_at=past_time) # Page B disconnected
        self.db.add_all([sch_a, sch_b])
        self.db.commit()

        res_a = await publish_due_schedule(self.db, 10)
        res_b = await publish_due_schedule(self.db, 11)

        self.assertEqual(res_a["status"], "published")
        self.assertEqual(res_b["status"], "failed")
        self.assertEqual(res_b["reason"], "account_disconnected")

    @patch("app.services.scheduler_service.PublishingService")
    async def test_4_cross_user_protection(self, mock_pub_service_cls):
        """TEST 4: Schedule references an account belonging to User B (99). Execution rejects it."""
        mock_instance = AsyncMock()
        mock_pub_service_cls.return_value = mock_instance

        past_time = datetime.utcnow() - timedelta(minutes=5)
        post_a = Post(id=104, user_id=1, caption="User A Post", status=PostStatusEnum.SCHEDULED, scheduled_for=past_time)
        self.db.add(post_a)
        self.db.commit()

        # Schedule references User B's account (99)
        sch = Schedule(id=20, post_id=104, social_account_id=99, scheduled_at=past_time)
        self.db.add(sch)
        self.db.commit()

        res = await publish_due_schedule(self.db, 20)
        self.assertEqual(res["status"], "failed")
        self.assertEqual(res["reason"], "unauthorized_account")
        mock_instance.publish_post.assert_not_called()

    def test_5_server_restart_persistence_semantics(self):
        """TEST 5: Persist schedule records, open a new DB session, verify exact social_account_id values recovered."""
        past_time = datetime.utcnow() - timedelta(minutes=5)
        post = Post(id=105, user_id=1, caption="Restart Test", status=PostStatusEnum.SCHEDULED, scheduled_for=past_time)
        self.db.add(post)
        sch = Schedule(id=30, post_id=105, social_account_id=52, scheduled_at=past_time)
        self.db.add(sch)
        self.db.commit()

        # Simulate new session after server restart
        Session2 = sessionmaker(bind=self.engine)
        db2 = Session2()
        due = find_due_schedules(db2)
        self.assertEqual(len(due), 1)
        self.assertEqual(due[0].social_account_id, 52)
        db2.close()

    @patch("app.services.scheduler_service.PublishingService")
    async def test_6_reschedule_semantics(self, mock_pub_service_cls):
        """TEST 6: Initial schedule [41, 42], update to [42, 52]. Execution targets [42, 52]."""
        mock_instance = AsyncMock()
        mock_instance.publish_post.return_value = {"overall_status": "published", "platforms": []}
        mock_pub_service_cls.return_value = mock_instance

        past_time = datetime.utcnow() - timedelta(minutes=5)
        post = Post(id=106, user_id=1, caption="Reschedule Test", status=PostStatusEnum.SCHEDULED, scheduled_for=past_time)
        self.db.add(post)
        
        # Initial schedules [41, 42]
        self.db.add_all([
            Schedule(id=40, post_id=106, social_account_id=41, scheduled_at=past_time),
            Schedule(id=41, post_id=106, social_account_id=42, scheduled_at=past_time),
        ])
        self.db.commit()

        # Reschedule: delete old unsent schedules and add updated [42, 52]
        self.db.query(Schedule).filter(Schedule.post_id == 106, Schedule.is_sent == False).delete()
        self.db.add_all([
            Schedule(id=42, post_id=106, social_account_id=42, scheduled_at=past_time),
            Schedule(id=43, post_id=106, social_account_id=52, scheduled_at=past_time),
        ])
        self.db.commit()

        res = await process_due_schedules(self.db)
        self.assertEqual(res["processed"], 2)

        calls = mock_instance.publish_post.call_args_list
        executed_ids = [c.kwargs["social_account_ids"][0] for c in calls]
        self.assertEqual(sorted(executed_ids), [42, 52])

    @patch("app.services.scheduler_service.PublishingService")
    async def test_7_cancelled_schedule_does_not_execute(self, mock_pub_service_cls):
        """TEST 7: Cancelled schedule (is_sent = True / error = Cancelled) does not execute."""
        mock_instance = AsyncMock()
        mock_pub_service_cls.return_value = mock_instance

        past_time = datetime.utcnow() - timedelta(minutes=5)
        post = Post(id=107, user_id=1, caption="Cancel Test", status=PostStatusEnum.DRAFT)
        self.db.add(post)
        sch = Schedule(id=50, post_id=107, social_account_id=41, scheduled_at=past_time, is_sent=True, error_message="Cancelled by user")
        self.db.add(sch)
        self.db.commit()

        due = find_due_schedules(self.db)
        self.assertEqual(len(due), 0)
        mock_instance.publish_post.assert_not_called()

    @patch("app.services.scheduler_service.PublishingService")
    async def test_8_duplicate_execution_protection(self, mock_pub_service_cls):
        """TEST 8: Atomic claim sets is_sent = True before network call, preventing duplicate execution."""
        mock_instance = AsyncMock()
        mock_instance.publish_post.return_value = {"overall_status": "published", "platforms": []}
        mock_pub_service_cls.return_value = mock_instance

        past_time = datetime.utcnow() - timedelta(minutes=5)
        post = Post(id=108, user_id=1, caption="Duplicate Test", status=PostStatusEnum.SCHEDULED, scheduled_for=past_time)
        self.db.add(post)
        sch = Schedule(id=60, post_id=108, social_account_id=41, scheduled_at=past_time)
        self.db.add(sch)
        self.db.commit()

        # First execution claims and publishes
        res1 = await publish_due_schedule(self.db, 60)
        self.assertEqual(res1["status"], "published")

        # Second execution attempts same schedule_id
        res2 = await publish_due_schedule(self.db, 60)
        self.assertEqual(res2["status"], "skipped")
        self.assertEqual(res2["reason"], "already_sent")

    @patch("app.services.scheduler_service.PublishingService")
    async def test_9_legacy_schedule_compatibility(self, mock_pub_service_cls):
        """TEST 9: Legacy schedule row (social_account_id = None) passes None to PublishingService."""
        mock_instance = AsyncMock()
        mock_instance.publish_post.return_value = {"overall_status": "published", "platforms": []}
        mock_pub_service_cls.return_value = mock_instance

        past_time = datetime.utcnow() - timedelta(minutes=5)
        post = Post(id=109, user_id=1, caption="Legacy Test", status=PostStatusEnum.SCHEDULED, scheduled_for=past_time)
        self.db.add(post)
        sch = Schedule(id=70, post_id=109, social_account_id=None, scheduled_at=past_time)
        self.db.add(sch)
        self.db.commit()

        res = await publish_due_schedule(self.db, 70)
        self.assertEqual(res["status"], "published")
        mock_instance.publish_post.assert_called_once_with(post_id=109, social_account_ids=None)


if __name__ == "__main__":
    unittest.main()
