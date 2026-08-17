"""
Phase 7C.8.1 Mandatory Regression Suite — RBAC Route Authorization & Tenant Isolation.
Executes HTTP-level API boundary tests against the isolated test database (social_media_db_test).
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.main import app
from app.database.connection import get_db, SessionLocal
from app.core import security
from app.models.base import (
    User,
    Organization,
    TeamMember,
    UserRoleEnum,
    Platform,
    PlatformTypeEnum,
    SocialAccount,
    Post,
    PostStatusEnum,
)

client = TestClient(app)


def _create_test_jwt(user_id: int) -> str:
    """Helper to generate JWT test access tokens."""
    return security.create_access_token(user_id)


@pytest.fixture
def rbac_fixture():
    """
    Sets up two isolated tenant organizations (Org A: id=100, Org B: id=200),
    seeded platforms, users for each role, team members, social accounts, and posts.
    """
    db_session = SessionLocal()
    try:
        # 1. Platforms
        fb_platform = db_session.query(Platform).filter(Platform.platform_type == PlatformTypeEnum.FACEBOOK).first()
        if not fb_platform:
            fb_platform = Platform(name="Facebook", platform_type=PlatformTypeEnum.FACEBOOK, is_active=True)
            db_session.add(fb_platform)
            db_session.commit()
            db_session.refresh(fb_platform)

        # 2. Tenant Organizations
        org_a = db_session.query(Organization).filter(Organization.id == 100).first()
        if not org_a:
            org_a = Organization(id=100, name="Org A", slug="org-a")
            db_session.add(org_a)

        org_b = db_session.query(Organization).filter(Organization.id == 200).first()
        if not org_b:
            org_b = Organization(id=200, name="Org B", slug="org-b")
            db_session.add(org_b)
        db_session.commit()

        # 3. Users & Members in Org A
        roles_data = [
            (101, "superadmin_a@orga.local", UserRoleEnum.SUPER_ADMIN, True),
            (102, "admin_a@orga.local", UserRoleEnum.ADMIN, False),
            (103, "publisher_a@orga.local", UserRoleEnum.PUBLISHER, False),
            (104, "editor_a@orga.local", UserRoleEnum.EDITOR, False),
            (105, "analyst_a@orga.local", UserRoleEnum.ANALYST, False),
        ]

        tokens = {}
        for uid, email, role, is_super in roles_data:
            user = db_session.query(User).filter(User.id == uid).first()
            if not user:
                user = User(
                    id=uid,
                    email=email,
                    name=f"User {uid}",
                    hashed_password=security.hash_password("Password123!"),
                    is_active=True,
                    is_superuser=is_super,
                )
                db_session.add(user)
                db_session.commit()

            member = db_session.query(TeamMember).filter(TeamMember.user_id == uid, TeamMember.organization_id == 100).first()
            if not member:
                member = TeamMember(
                    user_id=uid,
                    organization_id=100,
                    role=role.value,
                    status="active",
                )
                db_session.add(member)
                db_session.commit()

            tokens[role.value] = _create_test_jwt(uid)

        # Org B User & Member
        user_b = db_session.query(User).filter(User.id == 201).first()
        if not user_b:
            user_b = User(
                id=201,
                email="admin_b@orgb.local",
                name="Admin B",
                hashed_password=security.hash_password("Password123!"),
                is_active=True,
                is_superuser=False,
            )
            db_session.add(user_b)
            db_session.commit()

        member_b = db_session.query(TeamMember).filter(TeamMember.user_id == 201, TeamMember.organization_id == 200).first()
        if not member_b:
            member_b = TeamMember(
                user_id=201,
                organization_id=200,
                role=UserRoleEnum.ADMIN.value,
                status="active",
            )
            db_session.add(member_b)
            db_session.commit()

        tokens["admin_b"] = _create_test_jwt(201)

        # 4. Social Accounts (Account A in Org A, Account B in Org B)
        sa_a = db_session.query(SocialAccount).filter(SocialAccount.id == 1001).first()
        if not sa_a:
            sa_a = SocialAccount(
                id=1001,
                user_id=102,
                organization_id=100,
                platform_id=fb_platform.id,
                account_id="fb_1001",
                username="orga_facebook",
                access_token="mock_access_token_1001",
                is_connected=True,
                is_active=True,
            )
            db_session.add(sa_a)

        sa_b = db_session.query(SocialAccount).filter(SocialAccount.id == 2001).first()
        if not sa_b:
            sa_b = SocialAccount(
                id=2001,
                user_id=201,
                organization_id=200,
                platform_id=fb_platform.id,
                account_id="fb_2001",
                username="orgb_facebook",
                access_token="mock_access_token_2001",
                is_connected=True,
                is_active=True,
            )
            db_session.add(sa_b)
        db_session.commit()

        # 5. Posts (Post A in Org A, Post B in Org B)
        post_a = db_session.query(Post).filter(Post.id == 1001).first()
        if not post_a:
            post_a = Post(
                id=1001,
                user_id=102,
                organization_id=100,
                title="Post A",
                caption="Caption A",
                status=PostStatusEnum.DRAFT,
            )
            db_session.add(post_a)

        post_b = db_session.query(Post).filter(Post.id == 2001).first()
        if not post_b:
            post_b = Post(
                id=2001,
                user_id=201,
                organization_id=200,
                title="Post B",
                caption="Caption B",
                status=PostStatusEnum.DRAFT,
            )
            db_session.add(post_b)
        db_session.commit()

        yield {
            "tokens": tokens,
            "sa_a": sa_a,
            "sa_b": sa_b,
            "post_a": post_a,
            "post_b": post_b,
        }
    finally:
        db_session.close()


# ============================================================================
# A. AUTHENTICATION TESTS (NO JWT / EXPIRED JWT -> 401 UNAUTHORIZED)
# ============================================================================

def test_unauthenticated_requests_return_401(rbac_fixture):
    # Posts endpoints
    res1 = client.post("/api/v1/posts/1001/publish")
    assert res1.status_code == 401

    res2 = client.post("/api/v1/posts/1001/schedule", json={"scheduled_for": "2030-01-01T00:00:00Z"})
    assert res2.status_code == 401

    res3 = client.patch("/api/v1/posts/1001", json={"title": "Hack"})
    assert res3.status_code == 401

    res4 = client.delete("/api/v1/posts/1001")
    assert res4.status_code == 401

    # Social accounts endpoints
    res5 = client.post("/api/v1/social-accounts/connect/initiate?provider=facebook")
    assert res5.status_code == 401

    res6 = client.post("/api/v1/social-accounts/1001/disconnect")
    assert res6.status_code == 401

    res7 = client.post("/api/v1/social-accounts/1001/reconnect")
    assert res7.status_code == 401

    res8 = client.post("/api/v1/social-accounts/1001/sync")
    assert res8.status_code == 401

    res9 = client.delete("/api/v1/social-accounts/1001")
    assert res9.status_code == 401


def test_malformed_and_expired_jwt_return_401(rbac_fixture):
    bad_headers = {"Authorization": "Bearer malformed.invalid.token"}
    res = client.post("/api/v1/posts/1001/publish", headers=bad_headers)
    assert res.status_code == 401

    # Expired token
    expired_payload = {"sub": "102", "exp": datetime.utcnow() - timedelta(days=1)}
    expired_token = security.jwt.encode(expired_payload, security.JWT_SECRET_KEY, algorithm=security.JWT_ALGORITHM)
    exp_headers = {"Authorization": f"Bearer {expired_token}"}
    res_exp = client.post("/api/v1/posts/1001/publish", headers=exp_headers)
    assert res_exp.status_code == 401


# ============================================================================
# B. ROLE AUTHORIZATION BOUNDARY TESTS
# ============================================================================

def test_publisher_role_boundaries(rbac_fixture):
    headers = {"Authorization": f"Bearer {rbac_fixture['tokens']['publisher']}"}

    # Forbidden social account management
    assert client.post("/api/v1/social-accounts/connect/initiate?provider=facebook", headers=headers).status_code == 403
    assert client.post("/api/v1/social-accounts/1001/disconnect", headers=headers).status_code == 403
    assert client.post("/api/v1/social-accounts/1001/reconnect", headers=headers).status_code == 403
    assert client.post("/api/v1/social-accounts/1001/sync", headers=headers).status_code == 403
    assert client.delete("/api/v1/social-accounts/1001", headers=headers).status_code == 403

    # Forbidden post deletion
    assert client.delete("/api/v1/posts/1001", headers=headers).status_code == 403

    # Allowed post publish & schedule
    res_pub = client.post("/api/v1/posts/1001/publish?social_account_ids=1001", headers=headers)
    assert res_pub.status_code in (200, 400)  # 200 or 400 (validation/client mock), NOT 403 or 401

    res_sch = client.post("/api/v1/posts/1001/schedule", json={"scheduled_for": "2030-01-01T00:00:00Z", "social_account_ids": [1001]}, headers=headers)
    assert res_sch.status_code in (200, 400)


def test_editor_role_boundaries(rbac_fixture):
    headers = {"Authorization": f"Bearer {rbac_fixture['tokens']['editor']}"}

    # Forbidden social account management & post publishing/scheduling/deleting
    assert client.post("/api/v1/social-accounts/connect/initiate?provider=facebook", headers=headers).status_code == 403
    assert client.post("/api/v1/social-accounts/1001/disconnect", headers=headers).status_code == 403
    assert client.post("/api/v1/posts/1001/publish", headers=headers).status_code == 403
    assert client.post("/api/v1/posts/1001/schedule", json={"scheduled_for": "2030-01-01T00:00:00Z"}, headers=headers).status_code == 403
    assert client.delete("/api/v1/posts/1001", headers=headers).status_code == 403

    # Allowed post edit
    res_edit = client.patch("/api/v1/posts/1001", json={"title": "Updated by Editor"}, headers=headers)
    assert res_edit.status_code == 200


def test_analyst_role_boundaries(rbac_fixture):
    headers = {"Authorization": f"Bearer {rbac_fixture['tokens']['analyst']}"}

    # Forbidden post creation, editing, publishing, scheduling, deleting, and social account management
    assert client.post("/api/v1/posts/", json={"caption": "Analyst Post", "user_id": 105}, headers=headers).status_code == 403
    assert client.patch("/api/v1/posts/1001", json={"title": "Analyst Edit"}, headers=headers).status_code == 403
    assert client.post("/api/v1/posts/1001/publish", headers=headers).status_code == 403
    assert client.post("/api/v1/posts/1001/schedule", json={"scheduled_for": "2030-01-01T00:00:00Z"}, headers=headers).status_code == 403
    assert client.delete("/api/v1/posts/1001", headers=headers).status_code == 403
    assert client.post("/api/v1/social-accounts/connect/initiate?provider=facebook", headers=headers).status_code == 403

    # Allowed post viewing & analytics viewing
    assert client.get("/api/v1/posts/", headers=headers).status_code == 200


def test_admin_role_capabilities(rbac_fixture):
    headers = {"Authorization": f"Bearer {rbac_fixture['tokens']['admin']}"}

    # Admin allowed connected account management
    assert client.post("/api/v1/social-accounts/connect/initiate?provider=facebook", headers=headers).status_code in (200, 400)
    assert client.post("/api/v1/social-accounts/1001/disconnect", headers=headers).status_code == 200
    assert client.post("/api/v1/social-accounts/1001/reconnect", headers=headers).status_code == 200
    assert client.get("/api/v1/teams/100/members", headers=headers).status_code == 200


# ============================================================================
# C. CROSS-TENANT ISOLATION TESTS
# ============================================================================

def test_cross_tenant_access_returns_403(rbac_fixture):
    org_a_admin_headers = {"Authorization": f"Bearer {rbac_fixture['tokens']['admin']}"}

    # Org A Admin attempting to access / modify Org B (id=200) resources
    res1 = client.post("/api/v1/social-accounts/2001/disconnect", headers=org_a_admin_headers)
    assert res1.status_code == 403

    res2 = client.post("/api/v1/social-accounts/2001/reconnect", headers=org_a_admin_headers)
    assert res2.status_code == 403

    res3 = client.delete("/api/v1/social-accounts/2001", headers=org_a_admin_headers)
    assert res3.status_code == 403

    res4 = client.patch("/api/v1/posts/2001", json={"title": "Cross Tenant Hack"}, headers=org_a_admin_headers)
    assert res4.status_code == 403

    res5 = client.delete("/api/v1/posts/2001", headers=org_a_admin_headers)
    assert res5.status_code == 403

    res6 = client.get("/api/v1/teams/200/members", headers=org_a_admin_headers)
    assert res6.status_code == 403


# ============================================================================
# D. SUPER ADMIN PLATFORM AUTHORITY TESTS
# ============================================================================

def test_super_admin_platform_authority(rbac_fixture):
    sa_headers = {"Authorization": f"Bearer {rbac_fixture['tokens']['super_admin']}"}

    # Super Admin operating on Org A (100) and Org B (200) resources
    res_a = client.get("/api/v1/teams/100/members", headers=sa_headers)
    assert res_a.status_code == 200

    res_b = client.get("/api/v1/teams/200/members", headers=sa_headers)
    assert res_b.status_code == 200

    res_patch = client.patch("/api/v1/posts/2001", json={"title": "Super Admin Edit"}, headers=sa_headers)
    assert res_patch.status_code == 200


# ============================================================================
# E. CLIENT IDENTITY TAMPERING PROTECTION
# ============================================================================

def test_client_supplied_user_id_tampering_ignored(rbac_fixture):
    # Publisher A (user_id=103) passes user_id=101 (Super Admin) or user_id=1 in form/body
    pub_headers = {"Authorization": f"Bearer {rbac_fixture['tokens']['publisher']}"}

    # Attempting to delete a post using tampered user_id=1
    res = client.delete("/api/v1/posts/1001?user_id=1", headers=pub_headers)
    assert res.status_code == 403  # Publisher still denied deleting, user_id=1 parameter ignored
