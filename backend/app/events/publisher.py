"""
Event Publisher Interface for PostPilot Domain Events.
Decouples domain event producers from downstream event consumers/subscribers.
"""
import logging
from typing import Optional
from sqlalchemy.orm import Session
from app.events.base import BaseDomainEvent
from app.events.dispatcher import default_dispatcher

logger = logging.getLogger(__name__)


class EventPublisher:
    """Publishing API for Domain Events."""

    @staticmethod
    def publish(event: BaseDomainEvent, db: Optional[Session] = None) -> None:
        """Publishes a domain event through the default event dispatcher."""
        logger.info("📢 Publishing Domain Event '%s' [v%d, ID: %s, Org: %s]",
                    event.event_name, event.event_version, event.event_id, event.organization_id)
        default_dispatcher.dispatch(event, db=db)
