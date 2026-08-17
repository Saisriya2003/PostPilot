import unittest
import threading
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi import HTTPException

from app.models.base import (
    Base,
    User,
    Organization,
    TeamMember,
    UserRoleEnum,
)
from app.services.rbac_service import (
    Permission,
    ROLE_PERMISSIONS,
    has_permission,
    can_invite_role,
    can_manage_target_role,
    require_permission,
    update_member_role,
    remove_team_member,
    create_team_invitation,
)


class TestPhase7A1RBACConcurrencyAndRegression(unittest.TestCase):
    def setUp(self):
        from sqlalchemy.pool import StaticPool
        # Create in-memory SQLite engine with StaticPool for multithreaded unit testing
        self.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.db = self.SessionLocal()

        # Seed organization 700
        self.org = Organization(id=700, name="Concurrency Org", slug="concurrency-org")
        self.db.add(self.org)

        # Seed users
        self.u1 = User(id=701, email="root701@test.com", hashed_password="pw", is_superuser=True)
        self.u2 = User(id=702, email="admin702@test.com", hashed_password="pw")
        self.u3 = User(id=703, email="editor703@test.com", hashed_password="pw")
        self.u4 = User(id=704, email="pub704@test.com", hashed_password="pw")
        self.u5 = User(id=705, email="ana705@test.com", hashed_password="pw")
        self.db.add_all([self.u1, self.u2, self.u3, self.u4, self.u5])
        self.db.commit()

        # Seed team members
        self.m1 = TeamMember(id=701, user_id=701, organization_id=700, role=UserRoleEnum.SUPER_ADMIN, status="active")
        self.m2 = TeamMember(id=702, user_id=702, organization_id=700, role=UserRoleEnum.ADMIN, status="active")
        self.m3 = TeamMember(id=703, user_id=703, organization_id=700, role=UserRoleEnum.EDITOR, status="active")
        self.m4 = TeamMember(id=704, user_id=704, organization_id=700, role=UserRoleEnum.PUBLISHER, status="active")
        self.m5 = TeamMember(id=705, user_id=705, organization_id=700, role=UserRoleEnum.ANALYST, status="active")
        self.db.add_all([self.m1, self.m2, self.m3, self.m4, self.m5])
        self.db.commit()

    def tearDown(self):
        self.db.close()

    # --- C1-C4: Concurrency & Lock Serialization Tests ---
    def test_C1_concurrent_demotion_of_sole_super_admin(self):
        results = []

        def demote_worker():
            db_session = self.SessionLocal()
            try:
                update_member_role(db_session, organization_id=700, actor_user_id=701, target_member_id=701, new_role="editor")
                results.append("SUCCESS")
            except HTTPException as e:
                results.append(f"HTTP_{e.status_code}")
            except Exception as e:
                results.append(f"ERROR_{type(e).__name__}")
            finally:
                db_session.close()

        threads = [threading.Thread(target=demote_worker) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertNotIn("SUCCESS", results)
        count = self.db.query(TeamMember).filter(TeamMember.organization_id == 700, TeamMember.role == UserRoleEnum.SUPER_ADMIN, TeamMember.status == "active").count()
        self.assertEqual(count, 1)

    def test_C2_concurrent_deletion_of_sole_super_admin(self):
        results = []

        def delete_worker():
            db_session = self.SessionLocal()
            try:
                remove_team_member(db_session, organization_id=700, actor_user_id=701, target_member_id=701)
                results.append("SUCCESS")
            except HTTPException as e:
                results.append(f"HTTP_{e.status_code}")
            except Exception as e:
                results.append(f"ERROR_{type(e).__name__}")
            finally:
                db_session.close()

        threads = [threading.Thread(target=delete_worker) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertNotIn("SUCCESS", results)
        count = self.db.query(TeamMember).filter(TeamMember.organization_id == 700, TeamMember.role == UserRoleEnum.SUPER_ADMIN, TeamMember.status == "active").count()
        self.assertEqual(count, 1)

    def test_C3_concurrent_attempt_to_create_second_super_admin(self):
        results = []

        def invite_super_admin_worker():
            db_session = self.SessionLocal()
            try:
                create_team_invitation(db_session, organization_id=700, actor_user_id=701, email="newroot@test.com", target_role="super_admin")
                results.append("SUCCESS")
            except HTTPException as e:
                results.append(f"HTTP_{e.status_code}")
            finally:
                db_session.close()

        threads = [threading.Thread(target=invite_super_admin_worker) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertNotIn("SUCCESS", results)
        count = self.db.query(TeamMember).filter(TeamMember.organization_id == 700, TeamMember.role == UserRoleEnum.SUPER_ADMIN, TeamMember.status == "active").count()
        self.assertEqual(count, 1)

    def test_C4_admin_concurrent_privilege_escalation_blocked(self):
        results = []

        def promote_worker():
            db_session = self.SessionLocal()
            try:
                update_member_role(db_session, organization_id=700, actor_user_id=702, target_member_id=702, new_role="admin")
                results.append("SUCCESS")
            except HTTPException as e:
                results.append(f"HTTP_{e.status_code}")
            finally:
                db_session.close()

        threads = [threading.Thread(target=promote_worker) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertNotIn("SUCCESS", results)

    # --- R1-R10: Regression & Invariant Tests ---
    def test_R1_super_admin_cannot_self_demote_if_sole_root(self):
        with self.assertRaises(HTTPException) as ctx:
            update_member_role(self.db, 700, actor_user_id=701, target_member_id=701, new_role="admin")
        self.assertEqual(ctx.exception.status_code, 403)

    def test_R2_super_admin_cannot_self_delete_if_sole_root(self):
        with self.assertRaises(HTTPException) as ctx:
            remove_team_member(self.db, 700, actor_user_id=701, target_member_id=701)
        self.assertEqual(ctx.exception.status_code, 400)

    def test_R3_super_admin_cannot_self_deactivate_if_sole_root(self):
        with self.assertRaises(HTTPException):
            remove_team_member(self.db, 700, actor_user_id=701, target_member_id=701)

    def test_R4_admin_cannot_create_admin(self):
        self.assertFalse(can_invite_role(UserRoleEnum.ADMIN, UserRoleEnum.ADMIN))

    def test_R5_admin_cannot_create_super_admin(self):
        self.assertFalse(can_invite_role(UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN))

    def test_R6_admin_cannot_modify_root(self):
        with self.assertRaises(HTTPException) as ctx:
            update_member_role(self.db, 700, actor_user_id=702, target_member_id=701, new_role="editor")
        self.assertEqual(ctx.exception.status_code, 403)

    def test_R7_editor_cannot_publish(self):
        self.assertFalse(has_permission(UserRoleEnum.EDITOR, Permission.POSTS_PUBLISH))

    def test_R8_publisher_can_publish(self):
        self.assertTrue(has_permission(UserRoleEnum.PUBLISHER, Permission.POSTS_PUBLISH))

    def test_R9_analyst_cannot_create_post(self):
        self.assertFalse(has_permission(UserRoleEnum.ANALYST, Permission.POSTS_CREATE))

    def test_R10_operational_roles_cannot_mutate_social_accounts(self):
        for role in (UserRoleEnum.EDITOR, UserRoleEnum.PUBLISHER, UserRoleEnum.ANALYST):
            self.assertFalse(has_permission(role, Permission.SOCIAL_ACCOUNTS_DISCONNECT))
            self.assertFalse(has_permission(role, Permission.SOCIAL_ACCOUNTS_REMOVE))


if __name__ == "__main__":
    unittest.main()
