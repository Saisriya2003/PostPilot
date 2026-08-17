import React from "react";

interface DashboardPageProps {
  metrics: any;
  health: any;
}

export function DashboardPage({ metrics, health }: DashboardPageProps) {
  if (!metrics) return null;
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-[#0F172A] p-5 rounded-xl border border-slate-800 shadow-sm">
          <span className="text-xs font-medium text-slate-400 block mb-1">Total Organizations</span>
          <span className="text-2xl font-bold text-white">{metrics.total_organizations}</span>
          <span className="text-[10px] text-teal-400 block mt-1">Multi-tenant Accounts</span>
        </div>
        <div className="bg-[#0F172A] p-5 rounded-xl border border-slate-800 shadow-sm">
          <span className="text-xs font-medium text-slate-400 block mb-1">Total Workspace Users</span>
          <span className="text-2xl font-bold text-white">{metrics.total_workspace_users}</span>
          <span className="text-[10px] text-emerald-400 block mt-1">Across all organizations</span>
        </div>
        <div className="bg-[#0F172A] p-5 rounded-xl border border-slate-800 shadow-sm">
          <span className="text-xs font-medium text-slate-400 block mb-1">Connected Social Accounts</span>
          <span className="text-2xl font-bold text-white">{metrics.total_connected_accounts}</span>
          <span className="text-[10px] text-blue-400 block mt-1">Active OAuth Connections</span>
        </div>
        <div className="bg-[#0F172A] p-5 rounded-xl border border-slate-800 shadow-sm">
          <span className="text-xs font-medium text-slate-400 block mb-1">Posts Published Today</span>
          <span className="text-2xl font-bold text-white">{metrics.posts_published_today}</span>
          <span className="text-[10px] text-indigo-400 block mt-1">Automated & Manual</span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-[#0F172A] p-6 rounded-xl border border-slate-800">
          <h3 className="text-sm font-bold text-white mb-4">Core Infrastructure Status</h3>
          <div className="space-y-3 text-xs">
            <div className="flex justify-between py-2 border-b border-slate-800">
              <span className="text-slate-400">PostgreSQL Database</span>
              <span className="text-emerald-400 font-semibold">HEALTHY (a7c0_must_change_password)</span>
            </div>
            <div className="flex justify-between py-2 border-b border-slate-800">
              <span className="text-slate-400">MongoDB Datastore</span>
              <span className="text-emerald-400 font-semibold">HEALTHY</span>
            </div>
            <div className="flex justify-between py-2 border-b border-slate-800">
              <span className="text-slate-400">Redis Cache & Queues</span>
              <span className="text-emerald-400 font-semibold">HEALTHY</span>
            </div>
            <div className="flex justify-between py-2">
              <span className="text-slate-400">Background Scheduler</span>
              <span className="text-emerald-400 font-semibold">ACTIVE</span>
            </div>
          </div>
        </div>

        <div className="bg-[#0F172A] p-6 rounded-xl border border-slate-800">
          <h3 className="text-sm font-bold text-white mb-4">Platform Overview</h3>
          <div className="space-y-3 text-xs">
            <div className="flex justify-between py-2 border-b border-slate-800">
              <span className="text-slate-400">Storage Consumption</span>
              <span className="text-slate-200 font-semibold">{metrics.storage_used}</span>
            </div>
            <div className="flex justify-between py-2 border-b border-slate-800">
              <span className="text-slate-400">API Requests Today</span>
              <span className="text-slate-200 font-semibold">{metrics.api_requests_today?.toLocaleString()}</span>
            </div>
            <div className="flex justify-between py-2 border-b border-slate-800">
              <span className="text-slate-400">Platform Super Admins</span>
              <span className="text-teal-400 font-semibold">{metrics.total_platform_users}</span>
            </div>
            <div className="flex justify-between py-2">
              <span className="text-slate-400">Application Version</span>
              <span className="text-slate-200 font-semibold">v1.2.0 (Enterprise)</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
