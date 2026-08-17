import React from "react";

export function LicensesPage() {
  return (
    <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-6 space-y-4 text-xs">
      <h3 className="text-sm font-bold text-white mb-4">Enterprise Subscriptions & Platform Licenses</h3>
      <div className="p-4 bg-[#1E293B] border border-slate-700/60 rounded-lg text-slate-300">
        Platform License: <span className="text-teal-400 font-bold">UNLIMITED ENTERPRISE TIER</span>
      </div>
    </div>
  );
}
