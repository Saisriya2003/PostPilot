"""
PostPilot Domain Events Initialization & Subscriber Registration Module.
"""
from app.events.dispatcher import default_dispatcher
from app.events.subscribers.logging_subscriber import handle_logging_event
from app.events.subscribers.audit_subscriber import handle_audit_event
from app.events.subscribers.notification_subscriber import handle_notification_event
from app.events.subscribers.analytics_subscriber import handle_analytics_event
from app.events.subscribers.usage_subscriber import handle_usage_event


def register_domain_subscribers() -> None:
    """Registers built-in subscribers with default_dispatcher at application startup."""
    # Global logger
    default_dispatcher.subscribe_global(handle_logging_event)

    # Specific Event Subscribers
    audit_events = [
        "OrganizationProvisioned", "OrganizationActivated", "OrganizationSuspended",
        "WorkspaceSettingsUpdated", "WorkspaceBrandUpdated", "WorkspaceLocalizationUpdated",
        "UserCreated", "UserDeleted", "UserRoleChanged", "PasswordReset",
        "SocialAccountConnected", "SocialAccountDisconnected",
        "PostCreated", "PostScheduled", "PostPublished", "PostFailed",
        "MediaUploaded", "QuotaExceeded", "PlanChanged", "FeatureFlagChanged"
    ]
    for evt in audit_events:
        default_dispatcher.subscribe(evt, handle_audit_event)

    notification_events = ["PostFailed", "QuotaExceeded", "OrganizationProvisioned", "PasswordReset"]
    for evt in notification_events:
        default_dispatcher.subscribe(evt, handle_notification_event)

    analytics_events = ["PostPublished", "SocialAccountConnected", "PostScheduled"]
    for evt in analytics_events:
        default_dispatcher.subscribe(evt, handle_analytics_event)

    usage_events = ["MediaUploaded", "PostScheduled", "UserCreated", "SocialAccountConnected"]
    for evt in usage_events:
        default_dispatcher.subscribe(evt, handle_usage_event)


# Register subscribers on import
register_domain_subscribers()
