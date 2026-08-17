import React from "react";

export function SettingsPage() {
  return (
    <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-6 space-y-4 text-xs">
      <h3 className="text-sm font-bold text-white mb-4">Platform Configuration & Metadata</h3>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="py-2 border-b border-slate-800">
          <span className="text-slate-400 block">Platform Name</span>
          <span className="text-white font-semibold">PostPilot Enterprise</span>
        </div>
        <div className="py-2 border-b border-slate-800">
          <span className="text-slate-400 block">Alembic Migration Revision</span>
          <span className="text-teal-400 font-mono font-semibold">a7c0_must_change_password</span>
        </div>
        <div className="py-2 border-b border-slate-800">
          <span className="text-slate-400 block">Application Version</span>
          <span className="text-white font-semibold">v1.2.0</span>
        </div>
        <div className="py-2 border-b border-slate-800">
          <span className="text-slate-400 block">Environment</span>
          <span className="text-white font-semibold">development</span>
        </div>
      </div>
    </div>
  );
}
