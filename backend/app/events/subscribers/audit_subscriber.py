"""
Audit Subscriber for PostPilot Domain Events.
Automatically persists AuditLog entries for domain events.
"""
import logging
from typing import Optional
from sqlalchemy.orm import Session
from app.events.base import BaseDomainEvent
from app.models.base import AuditLog

logger = logging.getLogger(__name__)


def handle_audit_event(event: BaseDomainEvent, db: Optional[Session] = None) -> None:
    """Subscriber that writes AuditLog records into PostgreSQL when db session is provided."""
    if not db:
        logger.debug("AuditSubscriber: No DB session provided, skipping database audit insert.")
        return

    try:
        action_name = f"EVENT_{event.event_name.upper()}"
        entity_id = int(event.aggregate_id) if event.aggregate_id and event.aggregate_id.isdigit() else None

        audit = AuditLog(
            user_id=event.actor_user_id,
            action=action_name,
            entity_type=event.aggregate_type,
            entity_id=entity_id,
            additional_metadata={
                "event_id": event.event_id,
                "event_version": event.event_version,
                "correlation_id": event.correlation_id,
                "payload": event.payload
            }
        )
        db.add(audit)
        db.flush()
        logger.info("AUDIT_SUBSCRIBER: Persisted AuditLog for '%s'.", event.event_name)
    except Exception as e:
        logger.error("AUDIT_SUBSCRIBER_ERROR: Failed to persist AuditLog for '%s': %s", event.event_name, e)
