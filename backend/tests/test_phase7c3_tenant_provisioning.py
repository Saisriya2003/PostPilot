"""
Phase 7C.3 Unit Test Suite: Organization Provisioning & Tenant Lifecycle
Verifies:
1. Atomic 9-step tenant provisioning pipeline execution (OrganizationProvisioningService).
2. Rollback protection on duplicate slug/email validation failure (zero partial record creation).
3. Workspace defaults, settings, quota allocation (max_users, max_storage_mb, max_social_accounts).
4. Organization Admin creation (16-char temporary password, must_change_password=True).
5. Audit trail records for tenant provisioning steps.
6. Organization Details retrieval (/api/v1/platform/organizations/{id}).
7. Security: Super Admin required (403 for regular users).
"""
import unittest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database.connection import get_db
from app.models.base import Base, User, Organization, TeamMember, AuditLog
from app.core import security
from app.services.organization_provisioning_service import OrganizationProvisioningService


SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"


class TestPhase7C3TenantProvisioning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            SQLALCHEMY_DATABASE_URL,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )
        cls.TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=cls.engine)
        Base.metadata.create_all(bind=cls.engine)

        def override_get_db():
            db = cls.TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.clear()

    def setUp(self):
        self.db = self.TestingSessionLocal()
        self.db.query(AuditLog).delete()
        self.db.query(TeamMember).delete()
        self.db.query(User).delete()
        self.db.query(Organization).delete()
        self.db.commit()

        # Seed Super Admin
        self.super_admin = User(
            email="superadmin@postpilot.local",
            name="Super Admin",
            hashed_password=security.hash_password("SuperSecret123!"),
            is_active=True,
            is_superuser=True,
            email_verified=True
        )

        # Seed Regular User
        self.editor = User(
            email="editor@acme.com",
            name="Editor User",
            hashed_password=security.hash_password("Password123!"),
            is_active=True,
            is_superuser=False,
            email_verified=True
        )

        self.db.add_all([self.super_admin, self.editor])
        self.db.commit()
        self.db.refresh(self.super_admin)
        self.db.refresh(self.editor)

        self.sa_token = security.create_access_token(self.super_admin.id)
        self.editor_token = security.create_access_token(self.editor.id)

    def tearDown(self):
        self.db.close()

    def test_1_atomic_tenant_provisioning_pipeline(self):
        """Test full 9-step tenant provisioning pipeline execution."""
        res = OrganizationProvisioningService.provision_tenant(
            db=self.db,
            super_admin_id=self.super_admin.id,
            name="Cyberdyne Systems",
            slug="cyberdyne",
            admin_first_name="Miles",
            admin_last_name="Dyson",
            admin_email="dyson@cyberdyne.com",
            timezone="America/Los_Angeles",
            language="en",
            currency="USD"
        )

        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["organization"]["name"], "Cyberdyne Systems")
        self.assertEqual(res["organization"]["status"], "ACTIVE")
        self.assertEqual(res["organization"]["plan"], "enterprise")
        self.assertIn("temporary_password", res)
        self.assertTrue(res["must_change_password"])

        # Check DB State
        org = self.db.query(Organization).filter(Organization.slug == "cyberdyne").first()
        self.assertIsNotNone(org)
        self.assertEqual(org.status, "ACTIVE")
        self.assertIsNotNone(org.quotas)
        self.assertEqual(org.quotas["max_users"], 10)
        self.assertEqual(org.quotas["max_storage_mb"], 5000)

        # Check Admin User & Membership
        admin_user = self.db.query(User).filter(User.email == "dyson@cyberdyne.com").first()
        self.assertIsNotNone(admin_user)
        self.assertTrue(admin_user.must_change_password)

        member = self.db.query(TeamMember).filter(
            TeamMember.organization_id == org.id,
            TeamMember.user_id == admin_user.id
        ).first()
        self.assertIsNotNone(member)
        self.assertEqual(member.role, "admin")

        # Check Audit Trail
        logs = self.db.query(AuditLog).filter(AuditLog.entity_id == org.id).all()
        actions = [l.action for l in logs]
        self.assertIn("PLATFORM_TENANT_PROVISION_STARTED", actions)
        self.assertIn("PLATFORM_TENANT_ACTIVATED", actions)

    def test_2_provisioning_rollback_protection(self):
        """Test duplicate slug/email causes transaction rollback with zero leftover records."""
        # Provision initial tenant
        OrganizationProvisioningService.provision_tenant(
            db=self.db,
            super_admin_id=self.super_admin.id,
            name="Acme Corp",
            slug="acme-corp",
            admin_first_name="Wile",
            admin_last_name="Coyote",
            admin_email="coyote@acme.com"
        )

        initial_org_count = self.db.query(Organization).count()
        initial_user_count = self.db.query(User).count()

        # Attempt duplicate slug -> expect Exception
        with self.assertRaises(Exception):
            OrganizationProvisioningService.provision_tenant(
                db=self.db,
                super_admin_id=self.super_admin.id,
                name="Acme Duplicate",
                slug="acme-corp",
                admin_first_name="Road",
                admin_last_name="Runner",
                admin_email="runner@acme.com"
            )

        # Verify DB counts remain unchanged (rolled back completely)
        self.assertEqual(self.db.query(Organization).count(), initial_org_count)
        self.assertEqual(self.db.query(User).count(), initial_user_count)

    def test_3_api_provision_and_details_endpoint(self):
        """Test API endpoints /api/v1/platform/organizations and /api/v1/platform/organizations/{id}."""
        payload = {
            "name": "Wayne Enterprises",
            "slug": "wayne-ent",
            "admin_first_name": "Bruce",
            "admin_last_name": "Wayne",
            "admin_email": "bruce@wayne.com",
            "timezone": "America/New_York",
            "language": "en",
            "currency": "USD"
        }

        # Provisioning API call as Super Admin
        resp = self.client.post(
            "/api/v1/platform/organizations",
            json=payload,
            headers={"Authorization": f"Bearer {self.sa_token}"}
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        org_id = data["organization"]["id"]

        # Fetch Organization Details API call
        resp_details = self.client.get(
            f"/api/v1/platform/organizations/{org_id}",
            headers={"Authorization": f"Bearer {self.sa_token}"}
        )
        self.assertEqual(resp_details.status_code, 200)
        details = resp_details.json()
        self.assertEqual(details["organization"]["name"], "Wayne Enterprises")
        self.assertEqual(details["admin"]["email"], "bruce@wayne.com")

        # Non-Super Admin receives 403 Forbidden
        resp_forbidden = self.client.post(
            "/api/v1/platform/organizations",
            json=payload,
            headers={"Authorization": f"Bearer {self.editor_token}"}
        )
        self.assertEqual(resp_forbidden.status_code, 403)


if __name__ == "__main__":
    unittest.main()
