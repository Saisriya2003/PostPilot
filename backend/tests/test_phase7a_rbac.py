import unittest
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi import HTTPException

from app.models.base import (
    Base,
    User,
    Organization,
    TeamMember,
    UserRoleEnum,
    SocialAccount,
    Platform,
    PlatformTypeEnum,
    Post,
    PostStatusEnum,
)
from app.services.rbac_service import (
    Permission,
    ROLE_PERMISSIONS,
    normalize_role,
    has_permission,
    can_manage_target_role,
    can_invite_role,
    get_user_workspace_membership,
    require_permission,
    create_team_invitation,
    update_member_role,
    remove_team_member,
)


class TestPhase7ASuperAdminRBAC(unittest.TestCase):
    def setUp(self):
        # Create in-memory SQLite for rapid isolation tests
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(bind=self.engine)
        SessionLocal = sessionmaker(bind=self.engine)
        self.db = SessionLocal()

        # Seed organization
        self.org = Organization(id=1, name="Test Org", slug="test-org")
        self.db.add(self.org)

        # Seed users
        self.super_admin_user = User(id=1, email="superadmin@test.com", hashed_password="pw", is_superuser=True)
        self.admin_user = User(id=2, email="admin@test.com", hashed_password="pw")
        self.editor_user = User(id=3, email="editor@test.com", hashed_password="pw")
        self.publisher_user = User(id=4, email="publisher@test.com", hashed_password="pw")
        self.analyst_user = User(id=5, email="analyst@test.com", hashed_password="pw")
        self.db.add_all([self.super_admin_user, self.admin_user, self.editor_user, self.publisher_user, self.analyst_user])
        self.db.commit()

        # Seed team members
        self.super_admin_member = TeamMember(id=1, user_id=1, organization_id=1, role=UserRoleEnum.SUPER_ADMIN, status="active")
        self.admin_member = TeamMember(id=2, user_id=2, organization_id=1, role=UserRoleEnum.ADMIN, status="active")
        self.editor_member = TeamMember(id=3, user_id=3, organization_id=1, role=UserRoleEnum.EDITOR, status="active")
        self.publisher_member = TeamMember(id=4, user_id=4, organization_id=1, role=UserRoleEnum.PUBLISHER, status="active")
        self.analyst_member = TeamMember(id=5, user_id=5, organization_id=1, role=UserRoleEnum.ANALYST, status="active")
        self.db.add_all([self.super_admin_member, self.admin_member, self.editor_member, self.publisher_member, self.analyst_member])
        self.db.commit()

    def tearDown(self):
        self.db.close()

    # --- Scenario A: Super Admin can create Admin ---
    def test_A_super_admin_can_create_admin(self):
        self.assertTrue(can_invite_role(UserRoleEnum.SUPER_ADMIN, UserRoleEnum.ADMIN))

    # --- Scenario B: Admin cannot create Admin ---
    def test_B_admin_cannot_create_admin(self):
        self.assertFalse(can_invite_role(UserRoleEnum.ADMIN, UserRoleEnum.ADMIN))

    # --- Scenario C: Admin cannot create Super Admin ---
    def test_C_admin_cannot_create_super_admin(self):
        self.assertFalse(can_invite_role(UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN))

    # --- Scenario D: Admin can create Editor ---
    def test_D_admin_can_create_editor(self):
        self.assertTrue(can_invite_role(UserRoleEnum.ADMIN, UserRoleEnum.EDITOR))

    # --- Scenario E: Admin can create Publisher ---
    def test_E_admin_can_create_publisher(self):
        self.assertTrue(can_invite_role(UserRoleEnum.ADMIN, UserRoleEnum.PUBLISHER))

    # --- Scenario F: Admin can create Analyst ---
    def test_F_admin_can_create_analyst(self):
        self.assertTrue(can_invite_role(UserRoleEnum.ADMIN, UserRoleEnum.ANALYST))

    # --- Scenario G: Editor cannot manage users ---
    def test_G_editor_cannot_manage_users(self):
        self.assertFalse(has_permission(UserRoleEnum.EDITOR, Permission.TEAM_MANAGE_OPERATIONAL))
        self.assertFalse(has_permission(UserRoleEnum.EDITOR, Permission.TEAM_INVITE_OPERATIONAL))

    # --- Scenario H: Publisher cannot manage users ---
    def test_H_publisher_cannot_manage_users(self):
        self.assertFalse(has_permission(UserRoleEnum.PUBLISHER, Permission.TEAM_MANAGE_OPERATIONAL))

    # --- Scenario I: Analyst cannot manage users ---
    def test_I_analyst_cannot_manage_users(self):
        self.assertFalse(has_permission(UserRoleEnum.ANALYST, Permission.TEAM_MANAGE_OPERATIONAL))

    # --- Scenario J: Editor cannot publish ---
    def test_J_editor_cannot_publish(self):
        self.assertFalse(has_permission(UserRoleEnum.EDITOR, Permission.POSTS_PUBLISH))

    # --- Scenario K: Publisher can publish ---
    def test_K_publisher_can_publish(self):
        self.assertTrue(has_permission(UserRoleEnum.PUBLISHER, Permission.POSTS_PUBLISH))

    # --- Scenario L: Analyst cannot publish ---
    def test_L_analyst_cannot_publish(self):
        self.assertFalse(has_permission(UserRoleEnum.ANALYST, Permission.POSTS_PUBLISH))

    # --- Scenario M: Analyst can view analytics ---
    def test_M_analyst_can_view_analytics(self):
        self.assertTrue(has_permission(UserRoleEnum.ANALYST, Permission.ANALYTICS_VIEW))
        self.assertTrue(has_permission(UserRoleEnum.ANALYST, Permission.ANALYTICS_EXPORT))

    # --- Scenario N: Editor can create/edit content ---
    def test_N_editor_can_create_and_edit_content(self):
        self.assertTrue(has_permission(UserRoleEnum.EDITOR, Permission.POSTS_CREATE))
        self.assertTrue(has_permission(UserRoleEnum.EDITOR, Permission.POSTS_EDIT))

    # --- Scenario O: Admin can manage social accounts ---
    def test_O_admin_can_manage_social_accounts(self):
        self.assertTrue(has_permission(UserRoleEnum.ADMIN, Permission.SOCIAL_ACCOUNTS_MANAGE))
        self.assertTrue(has_permission(UserRoleEnum.ADMIN, Permission.SOCIAL_ACCOUNTS_CONNECT))

    # --- Scenario P: Editor cannot disconnect social accounts ---
    def test_P_editor_cannot_disconnect_social_accounts(self):
        self.assertFalse(has_permission(UserRoleEnum.EDITOR, Permission.SOCIAL_ACCOUNTS_DISCONNECT))
        self.assertFalse(has_permission(UserRoleEnum.EDITOR, Permission.SOCIAL_ACCOUNTS_REMOVE))

    # --- Scenario Q: Admin cannot modify Super Admin ---
    def test_Q_admin_cannot_modify_super_admin(self):
        with self.assertRaises(HTTPException) as ctx:
            update_member_role(self.db, 1, actor_user_id=2, target_member_id=1, new_role="editor")
        self.assertIn("Forbidden", str(ctx.exception.detail))

    # --- Scenario R: Super Admin cannot accidentally remove the only Super Admin ---
    def test_R_super_admin_cannot_remove_only_super_admin(self):
        with self.assertRaises(HTTPException) as ctx:
            remove_team_member(self.db, 1, actor_user_id=1, target_member_id=1)
        self.assertIn("sole Super Admin", str(ctx.exception.detail))

    # --- Scenario S: Unauthorized direct API request returns 403 ---
    def test_S_unauthorized_direct_api_request_returns_403(self):
        with self.assertRaises(HTTPException) as ctx:
            require_permission(self.db, user_id=3, organization_id=1, permission=Permission.POSTS_PUBLISH)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("lacks permission", str(ctx.exception.detail))

    # --- Scenario T: Permission matrix invariants ---
    def test_T_permission_matrix_invariants(self):
        admin_perms = ROLE_PERMISSIONS[UserRoleEnum.ADMIN]
        super_admin_perms = ROLE_PERMISSIONS[UserRoleEnum.SUPER_ADMIN]
        # Invariant: Every Admin permission must be possessed by Super Admin
        self.assertTrue(admin_perms.issubset(super_admin_perms))

        # Invariant: Operational roles must NOT contain team.manage_admin or posts.publish for Editor
        for role in (UserRoleEnum.EDITOR, UserRoleEnum.PUBLISHER, UserRoleEnum.ANALYST):
            self.assertNotIn(Permission.TEAM_MANAGE_ADMIN, ROLE_PERMISSIONS[role])
            self.assertNotIn(Permission.SECURITY_MANAGE, ROLE_PERMISSIONS[role])


if __name__ == "__main__":
    unittest.main()
