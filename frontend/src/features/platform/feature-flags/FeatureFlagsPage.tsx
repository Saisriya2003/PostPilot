import React from "react";

interface FeatureFlagsPageProps {
  featureFlags: Record<string, boolean>;
  onToggleFlag: (key: string, value: boolean) => void;
}

export function FeatureFlagsPage({ featureFlags, onToggleFlag }: FeatureFlagsPageProps) {
  return (
    <div className="space-y-4">
      <h3 className="text-sm font-bold text-white">Platform-Wide Feature Toggles</h3>
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-6 space-y-4">
        {Object.entries(featureFlags).map(([key, enabled]) => (
          <div key={key} className="flex items-center justify-between py-3 border-b border-slate-800/80 last:border-0">
            <div>
              <span className="text-xs font-bold text-white block capitalize">{key.replace(/_/g, " ")}</span>
              <span className="text-[11px] text-slate-500">Key: {key}</span>
            </div>
            <button
              onClick={() => onToggleFlag(key, !enabled)}
              className={`px-4 py-1.5 rounded-full text-xs font-bold transition-colors ${
                enabled ? "bg-teal-500 text-slate-950" : "bg-slate-800 text-slate-400 border border-slate-700"
              }`}
            >
              {enabled ? "ENABLED" : "DISABLED"}
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
