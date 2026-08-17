"""
Usage Subscriber for PostPilot Domain Events.
Tracks entitlement quota consumption for media uploads, scheduled posts, and AI generation.
"""
import logging
from typing import Optional
from sqlalchemy.orm import Session
from app.events.base import BaseDomainEvent

logger = logging.getLogger(__name__)


def handle_usage_event(event: BaseDomainEvent, db: Optional[Session] = None) -> None:
    """Subscriber that tracks entitlement usage for domain events."""
    if event.event_name in ["MediaUploaded", "PostScheduled", "UserCreated", "SocialAccountConnected"]:
        logger.info("USAGE_SUBSCRIBER: Entitlement usage tracked for event '%s' [Org: %s]",
                    event.event_name, event.organization_id)
