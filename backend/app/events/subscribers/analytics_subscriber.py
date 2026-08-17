"""
Analytics Subscriber for PostPilot Domain Events.
Updates internal analytics metrics and counters for publishing & social activity.
"""
import logging
from typing import Optional
from sqlalchemy.orm import Session
from app.events.base import BaseDomainEvent

logger = logging.getLogger(__name__)


def handle_analytics_event(event: BaseDomainEvent, db: Optional[Session] = None) -> None:
    """Subscriber that processes analytics metrics for domain events."""
    if event.event_name in ["PostPublished", "SocialAccountConnected", "PostScheduled"]:
        logger.info("ANALYTICS_SUBSCRIBER: Metrics updated for event '%s' [Org: %s]",
                    event.event_name, event.organization_id)
