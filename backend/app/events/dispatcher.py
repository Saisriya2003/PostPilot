"""
Event Dispatcher for PostPilot Domain Events.
Provides O(1) subscriber lookup, subscriber isolation, and structured error logging.
"""
import logging
from typing import Dict, List, Callable, Any, Optional
from sqlalchemy.orm import Session
from app.events.base import BaseDomainEvent

logger = logging.getLogger(__name__)

SubscriberFunc = Callable[[BaseDomainEvent, Optional[Session]], None]


class EventDispatcher:
    """In-process Domain Event Dispatcher with subscriber exception isolation."""

    def __init__(self):
        self._subscribers: Dict[str, List[SubscriberFunc]] = {}
        self._global_subscribers: List[SubscriberFunc] = []

    def subscribe(self, event_name: str, subscriber: SubscriberFunc) -> None:
        """Register a subscriber for a specific event name. Prevents duplicate registration."""
        if event_name not in self._subscribers:
            self._subscribers[event_name] = []

        if subscriber not in self._subscribers[event_name]:
            self._subscribers[event_name].append(subscriber)
            logger.info("Registered subscriber '%s' for event '%s'.", subscriber.__name__, event_name)

    def subscribe_global(self, subscriber: SubscriberFunc) -> None:
        """Register a global subscriber that listens to ALL domain events."""
        if subscriber not in self._global_subscribers:
            self._global_subscribers.append(subscriber)
            logger.info("Registered global subscriber '%s'.", subscriber.__name__)

    def dispatch(self, event: BaseDomainEvent, db: Optional[Session] = None) -> List[Exception]:
        """
        Dispatches an event synchronously to all registered subscribers.
        Catches subscriber exceptions to guarantee isolation (one failing subscriber does not halt others).
        Returns list of caught exceptions (if any).
        """
        exceptions: List[Exception] = []
        target_subscribers = self._subscribers.get(event.event_name, []) + self._global_subscribers

        for subscriber in target_subscribers:
            try:
                subscriber(event, db)
            except Exception as e:
                logger.error("❌ Exception in subscriber '%s' for event '%s' (ID: %s): %s",
                             subscriber.__name__, event.event_name, event.event_id, e, exc_info=True)
                exceptions.append(e)

        return exceptions


# Singleton Dispatcher Instance
default_dispatcher = EventDispatcher()
