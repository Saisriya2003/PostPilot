import React, { useState, useEffect } from "react";
import { apiClient } from "@/shared/utils/apiClient";

export function EntitlementsUsagePage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    async function loadEntitlements() {
      setLoading(true);
      try {
        const res = await apiClient("/api/v1/workspace/entitlements");
        setData(res);
      } catch (err: any) {
        setErrorMsg(err.message || "Failed to load entitlements.");
      } finally {
        setLoading(false);
      }
    }
    loadEntitlements();
  }, []);

  if (loading) {
    return (
      <div className="py-12 text-center text-slate-400">
        <div className="w-6 h-6 border-2 border-teal-400 border-t-transparent rounded-full animate-spin mx-auto mb-3"></div>
        <span>Calculating Real-Time Quota Usage...</span>
      </div>
    );
  }

  if (errorMsg || !data) {
    return (
      <div className="p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-300 text-xs">
        ⚠️ {errorMsg || "Failed to load entitlements."}
      </div>
    );
  }

  const { plan, entitlements } = data;

  const items = [
    { label: "Team Members / Users", key: "users", icon: "👥" },
    { label: "Storage Capacity", key: "storage", icon: "💾" },
    { label: "Connected Social Accounts", key: "connected_accounts", icon: "🔗" },
    { label: "AI Generator Credits", key: "ai_credits", icon: "⚡" },
    { label: "Scheduled Posts", key: "scheduled_posts", icon: "📅" },
  ];

  return (
    <div className="space-y-6 text-xs">
      {/* Plan Header */}
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 flex items-center justify-between">
        <div>
          <span className="text-[10px] text-teal-400 font-bold uppercase tracking-wider block mb-1">Active Entitlement Tier</span>
          <h3 className="text-xl font-bold text-white">{plan} Plan</h3>
          <span className="text-slate-400 block mt-1">Real-time quota enforcement enabled.</span>
        </div>
        <span className="px-4 py-2 bg-teal-500/10 border border-teal-500/20 text-teal-300 font-bold text-xs rounded-lg uppercase">
          {plan} TIER
        </span>
      </div>

      {/* Entitlements Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {items.map((item) => {
          const quota = entitlements[item.key];
          if (!quota) return null;
          return (
            <div key={item.key} className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-3">
              <div className="flex items-center justify-between">
                <span className="font-bold text-white text-xs flex items-center gap-2">
                  <span>{item.icon}</span> {item.label}
                </span>
                <span className={`font-mono text-xs font-bold ${
                  quota.is_exceeded ? "text-red-400" : "text-slate-200"
                }`}>
                  {quota.formatted}
                </span>
              </div>

              {/* Progress Bar */}
              <div className="w-full bg-[#1E293B] rounded-full h-2 overflow-hidden border border-slate-800">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${
                    quota.is_exceeded
                      ? "bg-red-500"
                      : quota.percentage > 80
                      ? "bg-amber-500"
                      : "bg-teal-500"
                  }`}
                  style={{ width: `${quota.limit === -1 ? 15 : quota.percentage}%` }}
                />
              </div>

              <div className="flex justify-between text-[11px] text-slate-500">
                <span>Usage: {quota.used}</span>
                <span>{quota.limit === -1 ? "Unlimited" : `${quota.percentage}% utilized`}</span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
