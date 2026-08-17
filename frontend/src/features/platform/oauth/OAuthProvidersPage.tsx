import React from "react";

interface OAuthProvidersPageProps {
  providers: any[];
}

export function OAuthProvidersPage({ providers }: OAuthProvidersPageProps) {
  return (
    <div className="space-y-4">
      <h3 className="text-sm font-bold text-white">OAuth Provider Integrations Status</h3>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {providers.map((p, idx) => (
          <div key={idx} className="bg-[#0F172A] p-5 rounded-xl border border-slate-800">
            <div className="flex justify-between items-center mb-2">
              <h4 className="font-bold text-white text-xs">{p.name}</h4>
              <span className="text-[10px] font-bold text-emerald-400">{p.status}</span>
            </div>
            <div className="text-xs text-slate-400 space-y-1">
              <div>Connected Accounts: <span className="text-white font-semibold">{p.connected_accounts}</span></div>
              <div>API Version: <span className="text-slate-300 font-mono">{p.api_version}</span></div>
              <div>Token Error Rate: <span className="text-emerald-400">{p.token_errors}%</span></div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
