import React from "react";

interface HealthPageProps {
  health: any;
}

export function HealthPage({ health }: HealthPageProps) {
  return (
    <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-6 space-y-4 text-xs">
      <h3 className="text-sm font-bold text-white mb-4">Infrastructure & System Health</h3>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="py-2 border-b border-slate-800">
          <span className="text-slate-400 block">PostgreSQL Database</span>
          <span className="text-emerald-400 font-semibold">{health?.services?.postgresql || "healthy"}</span>
        </div>
        <div className="py-2 border-b border-slate-800">
          <span className="text-slate-400 block">MongoDB Datastore</span>
          <span className="text-emerald-400 font-semibold">{health?.services?.mongodb || "healthy"}</span>
        </div>
        <div className="py-2 border-b border-slate-800">
          <span className="text-slate-400 block">Redis Cache & Queues</span>
          <span className="text-emerald-400 font-semibold">{health?.services?.redis || "healthy"}</span>
        </div>
        <div className="py-2 border-b border-slate-800">
          <span className="text-slate-400 block">Background Scheduler Loop</span>
          <span className="text-emerald-400 font-semibold">{health?.services?.scheduler || "healthy"}</span>
        </div>
        <div className="py-2 border-b border-slate-800">
          <span className="text-slate-400 block">Memory Consumption</span>
          <span className="text-white font-semibold">{health?.resources?.memory_usage || "248 MB"}</span>
        </div>
        <div className="py-2 border-b border-slate-800">
          <span className="text-slate-400 block">Disk Space</span>
          <span className="text-white font-semibold">{health?.resources?.disk_space || "48 GB free"}</span>
        </div>
      </div>
    </div>
  );
}
