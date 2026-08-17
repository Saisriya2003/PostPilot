import React, { useState, useEffect } from "react";
import { Page } from "@/shared/types";
import { apiClient } from "@/shared/utils/apiClient";

import { DashboardPage } from "../dashboard/DashboardPage";
import { OrganizationsPage } from "../organizations/OrganizationsPage";
import { PlatformUsersPage } from "../users/PlatformUsersPage";
import { AuditPage } from "../audit/AuditPage";
import { WorkersPage } from "../workers/WorkersPage";
import { OAuthProvidersPage } from "../oauth/OAuthProvidersPage";
import { StoragePage } from "../storage/StoragePage";
import { FeatureFlagsPage } from "../feature-flags/FeatureFlagsPage";
import { HealthPage } from "../health/HealthPage";
import { SettingsPage } from "../settings/SettingsPage";
import { LicensesPage } from "../licenses/LicensesPage";

interface PlatformControlPlanePageProps {
  currentTab: Page;
  navigate: (page: Page) => void;
}

export function PlatformControlPlanePage({ currentTab }: PlatformControlPlanePageProps) {
  const [metrics, setMetrics] = useState<any>(null);
  const [health, setHealth] = useState<any>(null);
  const [organizations, setOrganizations] = useState<any[]>([]);
  const [platformUsers, setPlatformUsers] = useState<any[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [workers, setWorkers] = useState<any[]>([]);
  const [oauthProviders, setOauthProviders] = useState<any[]>([]);
  const [storage, setStorage] = useState<any>(null);
  const [featureFlags, setFeatureFlags] = useState<Record<string, boolean>>({});
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    loadData();
  }, [currentTab]);

  async function loadData() {
    setLoading(true);
    setErrorMsg("");
    try {
      if (currentTab === "platform-dashboard") {
        const res = await apiClient("/api/v1/platform/dashboard");
        setMetrics(res.metrics);
        setHealth(res.system_status);
      } else if (currentTab === "platform-organizations" || currentTab === "platform-licenses") {
        const res = await apiClient("/api/v1/platform/organizations");
        setOrganizations(res.organizations || []);
      } else if (currentTab === "platform-users") {
        const res = await apiClient("/api/v1/platform/users");
        setPlatformUsers(res.users || []);
      } else if (currentTab === "platform-audit") {
        const res = await apiClient("/api/v1/platform/audit-logs");
        setAuditLogs(res.logs || []);
      } else if (currentTab === "platform-health") {
        const res = await apiClient("/api/v1/platform/health");
        setHealth(res);
      } else if (currentTab === "platform-workers") {
        const res = await apiClient("/api/v1/platform/workers");
        setWorkers(res.workers || []);
      } else if (currentTab === "platform-oauth") {
        const res = await apiClient("/api/v1/platform/oauth-providers");
        setOauthProviders(res.providers || []);
      } else if (currentTab === "platform-storage") {
        const res = await apiClient("/api/v1/platform/storage");
        setStorage(res.storage);
      } else if (currentTab === "platform-feature-flags") {
        const res = await apiClient("/api/v1/platform/feature-flags");
        setFeatureFlags(res.flags || {});
      }
    } catch (err: any) {
      setErrorMsg(err.message || "Failed to load platform control plane data.");
    } finally {
      setLoading(false);
    }
  }

  async function handleToggleFlag(key: string, value: boolean) {
    const updated = { ...featureFlags, [key]: value };
    setFeatureFlags(updated);
    try {
      await apiClient("/api/v1/platform/feature-flags", {
        method: "POST",
        body: JSON.stringify({ flags: updated })
      });
    } catch (err: any) {
      alert(`Failed to save feature flag: ${err.message}`);
    }
  }

  if (loading) {
    return (
      <div className="py-12 text-center text-slate-400">
        <div className="w-6 h-6 border-2 border-teal-400 border-t-transparent rounded-full animate-spin mx-auto mb-3"></div>
        <span>Loading Control Plane Data...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {errorMsg && (
        <div className="p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-300 text-xs font-medium">
          ⚠️ {errorMsg}
        </div>
      )}

      {currentTab === "platform-dashboard" && <DashboardPage metrics={metrics} health={health} />}
      {currentTab === "platform-organizations" && <OrganizationsPage organizations={organizations} onRefresh={loadData} />}
      {currentTab === "platform-users" && <PlatformUsersPage users={platformUsers} />}
      {currentTab === "platform-licenses" && <LicensesPage />}
      {currentTab === "platform-audit" && <AuditPage logs={auditLogs} />}
      {currentTab === "platform-health" && <HealthPage health={health} />}
      {currentTab === "platform-workers" && <WorkersPage workers={workers} />}
      {currentTab === "platform-storage" && <StoragePage storage={storage} />}
      {currentTab === "platform-oauth" && <OAuthProvidersPage providers={oauthProviders} />}
      {currentTab === "platform-feature-flags" && <FeatureFlagsPage featureFlags={featureFlags} onToggleFlag={handleToggleFlag} />}
      {currentTab === "platform-settings" && <SettingsPage />}
    </div>
  );
}
