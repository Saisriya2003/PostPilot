import React from "react";

interface WorkersPageProps {
  workers: any[];
}

export function WorkersPage({ workers }: WorkersPageProps) {
  return (
    <div className="space-y-4">
      <h3 className="text-sm font-bold text-white">Background Workers & Scheduler Loops</h3>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {workers.map((w, idx) => (
          <div key={idx} className="bg-[#0F172A] p-5 rounded-xl border border-slate-800">
            <div className="flex justify-between items-center mb-3">
              <h4 className="font-bold text-white text-xs">{w.name}</h4>
              <span className="px-2 py-0.5 bg-emerald-500/10 text-emerald-400 text-[10px] font-bold rounded">
                {w.status}
              </span>
            </div>
            <div className="text-xs text-slate-400 space-y-1">
              <div>Type: <span className="text-slate-200">{w.type}</span></div>
              <div>Queue Length: <span className="text-slate-200 font-semibold">{w.queue_length}</span></div>
              <div>Last Heartbeat: <span className="text-slate-400 font-mono">{w.last_heartbeat}</span></div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
