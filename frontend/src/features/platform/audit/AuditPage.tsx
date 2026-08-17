import React from "react";

interface AuditPageProps {
  logs: any[];
}

export function AuditPage({ logs }: AuditPageProps) {
  return (
    <div className="space-y-4">
      <h3 className="text-sm font-bold text-white">System Audit Trail</h3>
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl overflow-hidden">
        <table className="w-full text-left text-xs">
          <thead className="bg-[#1E293B] text-slate-400 uppercase tracking-wider text-[10px]">
            <tr>
              <th className="p-4">Timestamp</th>
              <th className="p-4">Actor</th>
              <th className="p-4">Action</th>
              <th className="p-4">Entity</th>
              <th className="p-4">IP Address</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800 text-slate-300">
            {logs.map((l) => (
              <tr key={l.id} className="hover:bg-slate-800/40 font-mono">
                <td className="p-4 text-slate-400">{l.timestamp}</td>
                <td className="p-4 font-semibold text-white">{l.actor}</td>
                <td className="p-4 text-teal-300">{l.action}</td>
                <td className="p-4 text-slate-400">{l.entity_type} #{l.entity_id}</td>
                <td className="p-4 text-slate-500">{l.ip_address}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
