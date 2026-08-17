"""
Social Account Service for high-level account management, ownership resolution, and integration client mapping.
"""
import logging
from typing import List, Optional, Tuple, Any
from sqlalchemy.orm import Session

from app.models.base import SocialAccount, PlatformTypeEnum
from app.repositories.social_account_repository import SocialAccountRepository
from app.integrations.meta_client import MetaClient
from app.integrations.youtube_client import YouTubeClient
from app.integrations.linkedin_client import LinkedInClient
from app.integrations.twitter_client import TwitterClient
from app.integrations.tiktok_client import TikTokClient

logger = logging.getLogger(__name__)


class SocialAccountService:
    """Service providing account-aware resolution and credential mapping"""

    def __init__(self, db: Session):
        self.db = db

    def get_account(self, account_id: int) -> Optional[SocialAccount]:
        """Get account by ID"""
        return SocialAccountRepository.get_social_account(self.db, account_id)

    def get_user_accounts(self, user_id: int) -> List[SocialAccount]:
        """Get all accounts for user"""
        return SocialAccountRepository.get_user_social_accounts(self.db, user_id)

    def get_user_accounts_by_platform(self, user_id: int, platform_id: int) -> List[SocialAccount]:
        """Get all accounts for user on specific platform"""
        return SocialAccountRepository.get_user_social_accounts_by_platform(self.db, user_id, platform_id)

    def get_connected_accounts(self, user_id: int) -> List[SocialAccount]:
        """Get all connected active accounts for user"""
        return SocialAccountRepository.get_connected_social_accounts(self.db, user_id)

    def get_connected_accounts_by_platform(self, user_id: int, platform_id: int) -> List[SocialAccount]:
        """Get all connected active accounts for user on specific platform"""
        return SocialAccountRepository.get_connected_social_accounts_by_platform(self.db, user_id, platform_id)

    def resolve_account_ownership(self, user_id: int, social_account_id: int) -> SocialAccount:
        """
        Account Ownership & Connectivity Resolution.
        Ensures the requested social_account_id exists, belongs to user_id, is connected, and has a platform.
        """
        return SocialAccountRepository.resolve_user_social_account(self.db, user_id, social_account_id)

    @staticmethod
    def resolve_client_and_credential(social_account: SocialAccount) -> Tuple[Any, str]:
        """
        Resolve exact Integration Client and Access Token for a specific SocialAccount instance.
        Ensures credentials correspond to THAT exact account (e.g. Page Access Token for FB Page/IG Business Account).
        """
        if not social_account or not social_account.platform:
            raise ValueError("Invalid social account or missing platform association.")

        provider = social_account.platform.platform_type.value.lower()
        access_token = social_account.access_token

        # Metadata credential overrides if stored during selection
        extra_metadata = social_account.account_metadata or {}
        if provider == "facebook" and extra_metadata.get("access_token"):
            access_token = extra_metadata["access_token"]
        elif provider == "instagram" and extra_metadata.get("page_access_token"):
            access_token = extra_metadata["page_access_token"]

        if provider == "facebook":
            client = MetaClient(platform="facebook")
        elif provider == "instagram":
            client = MetaClient(platform="instagram")
        elif provider == "youtube":
            client = YouTubeClient()
        elif provider == "linkedin":
            client = LinkedInClient()
        elif provider == "twitter":
            client = TwitterClient()
        elif provider == "tiktok":
            client = TikTokClient()
        else:
            raise ValueError(f"Unsupported provider: {provider}")

        logger.info(
            f"Resolved integration client={client.__class__.__name__} for account ID {social_account.id} "
            f"({social_account.username}, provider={provider})"
        )
        return client, access_token

    def LEGACY_SINGLE_ACCOUNT_COMPATIBILITY_get_primary_account(
        self, user_id: int, platform_id: int
    ) -> Optional[SocialAccount]:
        """
        LEGACY_SINGLE_ACCOUNT_COMPATIBILITY wrapper for legacy callers expecting one account per platform.
        """
        return SocialAccountRepository.LEGACY_SINGLE_ACCOUNT_COMPATIBILITY_get_primary_account(
            self.db, user_id, platform_id
        )
