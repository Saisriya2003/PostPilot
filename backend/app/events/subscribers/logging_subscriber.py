"""
Logging Subscriber for PostPilot Domain Events.
Writes structured application logs for every domain event.
"""
import logging
from typing import Optional
from sqlalchemy.orm import Session
from app.events.base import BaseDomainEvent

logger = logging.getLogger(__name__)


def handle_logging_event(event: BaseDomainEvent, db: Optional[Session] = None) -> None:
    """Subscriber that writes structured domain event logs."""
    logger.info("LOGGING_SUBSCRIBER: Event='%s' (v%d, ID=%s, Org=%s, Actor=%s)",
                event.event_name, event.event_version, event.event_id, event.organization_id, event.actor_user_id)
