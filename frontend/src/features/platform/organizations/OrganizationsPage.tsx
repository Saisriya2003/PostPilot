import React, { useState } from "react";
import { OrganizationTable } from "./OrganizationTable";
import { CreateOrganizationDialog } from "./CreateOrganizationDialog";
import { OrganizationDetailsPage } from "./OrganizationDetailsPage";
import { apiClient } from "@/shared/utils/apiClient";

interface OrganizationsPageProps {
  organizations: any[];
  onRefresh: () => void;
}

export function OrganizationsPage({ organizations, onRefresh }: OrganizationsPageProps) {
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [selectedOrgId, setSelectedOrgId] = useState<number | null>(null);

  async function handleResetPassword(orgId: number) {
    if (!confirm("Reset Org Admin password? A temporary password will be generated.")) return;
    try {
      const res = await apiClient(`/api/v1/platform/organizations/${orgId}/reset-admin-password`, {
        method: "POST"
      });
      alert(`Temporary Password for Admin (${res.temporary_password}). Force password change enabled.`);
    } catch (err: any) {
      alert(`Password reset failed: ${err.message}`);
    }
  }

  if (selectedOrgId !== null) {
    return (
      <OrganizationDetailsPage
        orgId={selectedOrgId}
        onBack={() => setSelectedOrgId(null)}
      />
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-bold text-white">Customer Organizations</h3>
        <button
          onClick={() => setShowCreateModal(true)}
          className="px-4 py-2 bg-teal-600 hover:bg-teal-500 text-white text-xs font-semibold rounded-lg transition-colors shadow-md shadow-teal-900/40"
        >
          + Provision Tenant
        </button>
      </div>

      <OrganizationTable
        organizations={organizations}
        onSelectOrg={(id) => setSelectedOrgId(id)}
        onResetPassword={handleResetPassword}
      />

      {showCreateModal && (
        <CreateOrganizationDialog
          onClose={() => setShowCreateModal(false)}
          onCreated={() => {
            onRefresh();
          }}
        />
      )}
    </div>
  );
}
