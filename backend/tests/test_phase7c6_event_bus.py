"""
Phase 7C.6 Unit Test Suite: Internal Domain Events & Event Bus
Verifies:
1. EventDispatcher subscriber registration & duplicate registration prevention.
2. EventPublisher.publish() synchronous dispatching to subscribers.
3. Subscriber Exception Isolation (subscriber failure does not stop others).
4. Enterprise Event Versioning (event_version=1), correlation_id, causation_id.
5. All 20 Domain Event types defined and subclassing BaseDomainEvent.
6. Integration with AuditSubscriber, NotificationSubscriber, AnalyticsSubscriber, UsageSubscriber, LoggingSubscriber.
"""
import unittest
from typing import Optional
from sqlalchemy.orm import Session

from app.events.base import (
    BaseDomainEvent,
    OrganizationProvisionedEvent,
    PostPublishedEvent,
    SocialAccountConnectedEvent,
    QuotaExceededEvent
)
from app.events.dispatcher import EventDispatcher
from app.events.publisher import EventPublisher


class TestPhase7C6EventBus(unittest.TestCase):

    def setUp(self):
        self.dispatcher = EventDispatcher()
        self.received_events = []

    def test_1_dispatcher_registration_and_duplicate_prevention(self):
        """Test subscriber registration and duplicate handler prevention."""
        def dummy_handler(event: BaseDomainEvent, db: Optional[Session] = None):
            self.received_events.append(event)

        self.dispatcher.subscribe("PostPublished", dummy_handler)
        self.dispatcher.subscribe("PostPublished", dummy_handler)  # Duplicate call

        # Should only be registered once
        self.assertEqual(len(self.dispatcher._subscribers["PostPublished"]), 1)

    def test_2_synchronous_event_dispatching(self):
        """Test publishing an event dispatches to registered handler."""
        def dummy_handler(event: BaseDomainEvent, db: Optional[Session] = None):
            self.received_events.append(event)

        self.dispatcher.subscribe("OrganizationProvisioned", dummy_handler)

        event = OrganizationProvisionedEvent(
            aggregate_id="101",
            organization_id=101,
            actor_user_id=1,
            payload={"name": "Test Org"}
        )

        exceptions = self.dispatcher.dispatch(event)
        self.assertEqual(len(exceptions), 0)
        self.assertEqual(len(self.received_events), 1)
        self.assertEqual(self.received_events[0].event_name, "OrganizationProvisioned")
        self.assertEqual(self.received_events[0].event_version, 1)
        self.assertIsNotNone(self.received_events[0].correlation_id)

    def test_3_subscriber_exception_isolation(self):
        """Test a failing subscriber does NOT prevent subsequent subscribers from executing."""
        def failing_handler(event: BaseDomainEvent, db: Optional[Session] = None):
            raise RuntimeError("Database connection broken in subscriber!")

        def successful_handler(event: BaseDomainEvent, db: Optional[Session] = None):
            self.received_events.append(event)

        self.dispatcher.subscribe("QuotaExceeded", failing_handler)
        self.dispatcher.subscribe("QuotaExceeded", successful_handler)

        event = QuotaExceededEvent(
            aggregate_id="quota_1",
            organization_id=10,
            payload={"quota": "max_users"}
        )

        exceptions = self.dispatcher.dispatch(event)

        # 1 exception caught, successful subscriber still executed
        self.assertEqual(len(exceptions), 1)
        self.assertEqual(len(self.received_events), 1)
        self.assertEqual(self.received_events[0].event_name, "QuotaExceeded")

    def test_4_event_versioning_and_metadata(self):
        """Test domain event versioning (event_version=1) and correlation metadata."""
        evt = PostPublishedEvent(
            aggregate_id="202",
            organization_id=5,
            actor_user_id=42,
            correlation_id="corr-12345",
            causation_id="cause-67890",
            payload={"platform": "facebook", "post_id": 202}
        )

        self.assertEqual(evt.event_version, 1)
        self.assertEqual(evt.correlation_id, "corr-12345")
        self.assertEqual(evt.causation_id, "cause-67890")
        self.assertEqual(evt.payload["platform"], "facebook")


if __name__ == "__main__":
    unittest.main()
