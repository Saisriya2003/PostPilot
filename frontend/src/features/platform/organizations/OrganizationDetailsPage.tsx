import React, { useState, useEffect } from "react";
import { apiClient } from "@/shared/utils/apiClient";

interface OrganizationDetailsPageProps {
  orgId: number;
  onBack: () => void;
}

export function OrganizationDetailsPage({ orgId, onBack }: OrganizationDetailsPageProps) {
  const [details, setDetails] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    async function loadDetails() {
      setLoading(true);
      try {
        const res = await apiClient(`/api/v1/platform/organizations/${orgId}`);
        setDetails(res);
      } catch (err: any) {
        setErrorMsg(err.message || "Failed to load organization details.");
      } finally {
        setLoading(false);
      }
    }
    loadDetails();
  }, [orgId]);

  if (loading) {
    return (
      <div className="py-12 text-center text-slate-400">
        <div className="w-6 h-6 border-2 border-teal-400 border-t-transparent rounded-full animate-spin mx-auto mb-3"></div>
        <span>Loading Tenant Details...</span>
      </div>
    );
  }

  if (errorMsg || !details) {
    return (
      <div className="p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-300 text-xs">
        ⚠️ {errorMsg || "Organization not found."}
        <button onClick={onBack} className="block mt-2 text-teal-400 underline font-semibold">Back to Organizations</button>
      </div>
    );
  }

  const { organization: org, admin, members, recent_activity } = details;
  const settings = org.settings || {};
  const quotas = org.quotas || {};

  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <button onClick={onBack} className="p-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs">
            ← Back
          </button>
          <div>
            <h3 className="text-base font-bold text-white">{org.name}</h3>
            <span className="text-xs text-slate-400 font-mono">slug: {org.slug} • Created by {org.created_by}</span>
          </div>
        </div>

        <span className="px-3 py-1 bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xs font-bold rounded-full uppercase">
          {org.status}
        </span>
      </div>

      {/* Tenant Profile & Quota Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
        <div className="bg-[#0F172A] p-5 rounded-xl border border-slate-800 space-y-2">
          <h4 className="font-bold text-white uppercase text-[10px] text-teal-400 tracking-wider">Tenant Profile</h4>
          <div className="flex justify-between py-1 border-b border-slate-800">
            <span className="text-slate-400">Plan Tier</span>
            <span className="text-white font-semibold uppercase">{org.plan}</span>
          </div>
          <div className="flex justify-between py-1 border-b border-slate-800">
            <span className="text-slate-400">Timezone</span>
            <span className="text-slate-200">{settings.timezone || "UTC"}</span>
          </div>
          <div className="flex justify-between py-1 border-b border-slate-800">
            <span className="text-slate-400">Language</span>
            <span className="text-slate-200">{settings.language || "en"}</span>
          </div>
          <div className="flex justify-between py-1">
            <span className="text-slate-400">Currency</span>
            <span className="text-slate-200">{settings.currency || "USD"}</span>
          </div>
        </div>

        <div className="bg-[#0F172A] p-5 rounded-xl border border-slate-800 space-y-2">
          <h4 className="font-bold text-white uppercase text-[10px] text-teal-400 tracking-wider">Quota Allocation</h4>
          <div className="flex justify-between py-1 border-b border-slate-800">
            <span className="text-slate-400">Max Users</span>
            <span className="text-white font-semibold">{org.users_count} / {quotas.max_users || 10}</span>
          </div>
          <div className="flex justify-between py-1 border-b border-slate-800">
            <span className="text-slate-400">Max Storage</span>
            <span className="text-white font-semibold">{quotas.max_storage_mb || 5000} MB</span>
          </div>
          <div className="flex justify-between py-1 border-b border-slate-800">
            <span className="text-slate-400">Max Social Accounts</span>
            <span className="text-white font-semibold">{org.connected_accounts_count} / {quotas.max_social_accounts || 20}</span>
          </div>
          <div className="flex justify-between py-1">
            <span className="text-slate-400">Max Scheduled Posts</span>
            <span className="text-white font-semibold">{quotas.max_scheduled_posts || 500}</span>
          </div>
        </div>

        <div className="bg-[#0F172A] p-5 rounded-xl border border-slate-800 space-y-2">
          <h4 className="font-bold text-white uppercase text-[10px] text-teal-400 tracking-wider">Organization Admin</h4>
          <div className="flex justify-between py-1 border-b border-slate-800">
            <span className="text-slate-400">Admin Name</span>
            <span className="text-white font-semibold">{admin.name}</span>
          </div>
          <div className="flex justify-between py-1 border-b border-slate-800">
            <span className="text-slate-400">Admin Email</span>
            <span className="text-teal-300 font-mono">{admin.email}</span>
          </div>
          <div className="flex justify-between py-1">
            <span className="text-slate-400">Account Status</span>
            <span className="text-emerald-400 font-bold">{admin.status}</span>
          </div>
        </div>
      </div>

      {/* Team Members List */}
      <div className="space-y-3">
        <h4 className="text-sm font-bold text-white">Tenant Members ({members.length})</h4>
        <div className="bg-[#0F172A] border border-slate-800 rounded-xl overflow-hidden text-xs">
          <table className="w-full text-left">
            <thead className="bg-[#1E293B] text-slate-400 uppercase text-[10px]">
              <tr>
                <th className="p-3">User</th>
                <th className="p-3">Email</th>
                <th className="p-3">Role</th>
                <th className="p-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800 text-slate-300">
              {members.map((m: any) => (
                <tr key={m.id}>
                  <td className="p-3 font-semibold text-white">{m.name}</td>
                  <td className="p-3 font-mono text-slate-400">{m.email}</td>
                  <td className="p-3">
                    <span className="px-2 py-0.5 bg-teal-500/10 text-teal-400 border border-teal-500/20 text-[10px] font-bold rounded uppercase">
                      {m.role}
                    </span>
                  </td>
                  <td className="p-3 font-bold text-emerald-400">{m.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Provisioning Audit Activity */}
      <div className="space-y-3">
        <h4 className="text-sm font-bold text-white">Provisioning Audit Activity</h4>
        <div className="bg-[#0F172A] border border-slate-800 rounded-xl overflow-hidden text-xs font-mono">
          <table className="w-full text-left">
            <thead className="bg-[#1E293B] text-slate-400 uppercase text-[10px]">
              <tr>
                <th className="p-3">Timestamp</th>
                <th className="p-3">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800 text-slate-300">
              {recent_activity.map((l: any) => (
                <tr key={l.id}>
                  <td className="p-3 text-slate-400">{l.timestamp}</td>
                  <td className="p-3 text-teal-300 font-semibold">{l.action}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
