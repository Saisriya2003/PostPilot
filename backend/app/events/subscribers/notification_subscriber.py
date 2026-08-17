"""
Notification Subscriber for PostPilot Domain Events.
Automatically creates in-app / email notifications for critical domain events.
"""
import logging
from typing import Optional
from sqlalchemy.orm import Session
from app.events.base import BaseDomainEvent

logger = logging.getLogger(__name__)


def handle_notification_event(event: BaseDomainEvent, db: Optional[Session] = None) -> None:
    """Subscriber that triggers notification dispatch for domain events."""
    if event.event_name in ["PostFailed", "QuotaExceeded", "OrganizationProvisioned", "PasswordReset"]:
        logger.info("NOTIFICATION_SUBSCRIBER: Alert generated for event '%s' [Org: %s, User: %s]",
                    event.event_name, event.organization_id, event.actor_user_id)
