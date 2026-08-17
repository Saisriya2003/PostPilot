"""
Base Domain Event Class for PostPilot Event-Driven Architecture (Phase 7C.6).
Includes UUID event_id, event_version=1, correlation_id, causation_id, payload, and metadata.
"""
import uuid
from datetime import datetime
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field


class BaseDomainEvent(BaseModel):
    """Base class for all domain events in PostPilot."""
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_name: str
    event_version: int = 1  # Enterprise Event Versioning
    aggregate_type: str  # e.g., 'organization', 'user', 'post', 'social_account'
    aggregate_id: str
    organization_id: Optional[int] = None
    actor_user_id: Optional[int] = None
    occurred_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    correlation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    causation_id: Optional[str] = None
    payload: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)


# Concrete Domain Events
class OrganizationProvisionedEvent(BaseDomainEvent):
    event_name: str = "OrganizationProvisioned"
    aggregate_type: str = "organization"


class OrganizationActivatedEvent(BaseDomainEvent):
    event_name: str = "OrganizationActivated"
    aggregate_type: str = "organization"


class OrganizationSuspendedEvent(BaseDomainEvent):
    event_name: str = "OrganizationSuspended"
    aggregate_type: str = "organization"


class WorkspaceSettingsUpdatedEvent(BaseDomainEvent):
    event_name: str = "WorkspaceSettingsUpdated"
    aggregate_type: str = "organization"


class WorkspaceBrandUpdatedEvent(BaseDomainEvent):
    event_name: str = "WorkspaceBrandUpdated"
    aggregate_type: str = "organization"


class WorkspaceLocalizationUpdatedEvent(BaseDomainEvent):
    event_name: str = "WorkspaceLocalizationUpdated"
    aggregate_type: str = "organization"


class UserCreatedEvent(BaseDomainEvent):
    event_name: str = "UserCreated"
    aggregate_type: str = "user"


class UserDeletedEvent(BaseDomainEvent):
    event_name: str = "UserDeleted"
    aggregate_type: str = "user"


class UserRoleChangedEvent(BaseDomainEvent):
    event_name: str = "UserRoleChanged"
    aggregate_type: str = "user"


class PasswordResetEvent(BaseDomainEvent):
    event_name: str = "PasswordReset"
    aggregate_type: str = "user"


class SocialAccountConnectedEvent(BaseDomainEvent):
    event_name: str = "SocialAccountConnected"
    aggregate_type: str = "social_account"


class SocialAccountDisconnectedEvent(BaseDomainEvent):
    event_name: str = "SocialAccountDisconnected"
    aggregate_type: str = "social_account"


class PostCreatedEvent(BaseDomainEvent):
    event_name: str = "PostCreated"
    aggregate_type: str = "post"


class PostScheduledEvent(BaseDomainEvent):
    event_name: str = "PostScheduled"
    aggregate_type: str = "post"


class PostPublishedEvent(BaseDomainEvent):
    event_name: str = "PostPublished"
    aggregate_type: str = "post"


class PostFailedEvent(BaseDomainEvent):
    event_name: str = "PostFailed"
    aggregate_type: str = "post"


class MediaUploadedEvent(BaseDomainEvent):
    event_name: str = "MediaUploaded"
    aggregate_type: str = "media"


class QuotaExceededEvent(BaseDomainEvent):
    event_name: str = "QuotaExceeded"
    aggregate_type: str = "quota"


class PlanChangedEvent(BaseDomainEvent):
    event_name: str = "PlanChanged"
    aggregate_type: str = "organization"


class FeatureFlagChangedEvent(BaseDomainEvent):
    event_name: str = "FeatureFlagChanged"
    aggregate_type: str = "platform"
