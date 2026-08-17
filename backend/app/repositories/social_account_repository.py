"""
Social Account Repository for account-level database operations
"""
import logging
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.base import SocialAccount, Platform

logger = logging.getLogger(__name__)


class SocialAccountRepository:
    """Repository providing explicit multi-account database access patterns"""

    @staticmethod
    def get_social_account(db: Session, account_id: int) -> Optional[SocialAccount]:
        """
        Get a specific SocialAccount by its primary key ID.
        """
        return db.query(SocialAccount).filter(SocialAccount.id == account_id).first()

    @staticmethod
    def get_user_social_accounts(db: Session, user_id: int) -> List[SocialAccount]:
        """
        Get all non-removed SocialAccount records belonging to a user.
        """
        return db.query(SocialAccount).filter(
            SocialAccount.user_id == user_id,
            SocialAccount.deleted_at.is_(None)
        ).all()

    @staticmethod
    def get_user_social_accounts_by_platform(
        db: Session, user_id: int, platform_id: int
    ) -> List[SocialAccount]:
        """
        Get all non-removed SocialAccount records belonging to a user for a specific platform.
        """
        return db.query(SocialAccount).filter(
            SocialAccount.user_id == user_id,
            SocialAccount.platform_id == platform_id,
            SocialAccount.deleted_at.is_(None)
        ).all()

    @staticmethod
    def get_connected_social_accounts(db: Session, user_id: int) -> List[SocialAccount]:
        """
        Get all active and connected SocialAccount records for a user.
        """
        return db.query(SocialAccount).filter(
            SocialAccount.user_id == user_id,
            SocialAccount.is_connected == True,  # noqa: E712
            SocialAccount.is_active == True,       # noqa: E712
            SocialAccount.deleted_at.is_(None)
        ).all()

    @staticmethod
    def get_connected_social_accounts_by_platform(
        db: Session, user_id: int, platform_id: int
    ) -> List[SocialAccount]:
        """
        Get all connected and active SocialAccount records for a user on a specific platform.
        """
        return db.query(SocialAccount).filter(
            SocialAccount.user_id == user_id,
            SocialAccount.platform_id == platform_id,
            SocialAccount.is_connected == True,  # noqa: E712
            SocialAccount.is_active == True,       # noqa: E712
            SocialAccount.deleted_at.is_(None)
        ).all()

    @staticmethod
    def resolve_user_social_account(
        db: Session, user_id: int, social_account_id: int
    ) -> SocialAccount:
        """
        Strict Account Ownership & Connectivity Resolution.
        Validates:
          1. Account exists
          2. Account belongs to the specified user
          3. Account has not been removed (deleted_at is None)
          4. Account is active & connected
          5. Platform relationship exists
        Returns the exact SocialAccount object.
        """
        account = db.query(SocialAccount).filter(
            SocialAccount.id == social_account_id
        ).first()

        if not account:
            raise ValueError(f"Social account {social_account_id} not found.")

        if account.user_id != user_id:
            raise ValueError(
                f"Access denied: Social account {social_account_id} does not belong to user {user_id}."
            )

        if account.deleted_at is not None:
            raise ValueError(
                f"Social account {social_account_id} ({account.username}) has been removed."
            )

        if not account.is_connected or not account.is_active:
            raise ValueError(
                f"Social account {social_account_id} ({account.username}) is currently disconnected or inactive."
            )

        if not account.platform:
            raise ValueError(
                f"Social account {social_account_id} has no valid platform association."
            )

        return account

    @staticmethod
    def LEGACY_SINGLE_ACCOUNT_COMPATIBILITY_get_primary_account(
        db: Session, user_id: int, platform_id: int
    ) -> Optional[SocialAccount]:
        """
        LEGACY_SINGLE_ACCOUNT_COMPATIBILITY wrapper.
        Used ONLY by legacy callers expecting a single SocialAccount per platform.
        Logs warning when multiple accounts exist for the platform.
        """
        accounts = SocialAccountRepository.get_connected_social_accounts_by_platform(
            db, user_id, platform_id
        )

        if not accounts:
            return None

        if len(accounts) > 1:
            logger.warning(
                f"⚠️ LEGACY_SINGLE_ACCOUNT_COMPATIBILITY: User {user_id} has {len(accounts)} "
                f"accounts for platform_id {platform_id}. Selecting primary account ID {accounts[0].id} ({accounts[0].username})."
            )

        return accounts[0]
