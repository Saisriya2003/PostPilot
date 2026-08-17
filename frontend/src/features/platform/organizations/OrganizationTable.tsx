import React from "react";

interface OrganizationTableProps {
  organizations: any[];
  onSelectOrg: (orgId: number) => void;
  onResetPassword: (orgId: number) => void;
}

export function OrganizationTable({ organizations, onSelectOrg, onResetPassword }: OrganizationTableProps) {
  return (
    <div className="bg-[#0F172A] border border-slate-800 rounded-xl overflow-hidden shadow-sm">
      <table className="w-full text-left text-xs">
        <thead className="bg-[#1E293B] text-slate-400 uppercase tracking-wider text-[10px]">
          <tr>
            <th className="p-4">Organization</th>
            <th className="p-4">Status</th>
            <th className="p-4">Users</th>
            <th className="p-4">Admin Email</th>
            <th className="p-4">Connected Accounts</th>
            <th className="p-4">Published Posts</th>
            <th className="p-4">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800 text-slate-300">
          {organizations.map((org) => (
            <tr key={org.id} className="hover:bg-slate-800/40 transition-colors cursor-pointer" onClick={() => onSelectOrg(org.id)}>
              <td className="p-4 font-semibold text-white">
                {org.name}
                <span className="block text-[10px] text-slate-500 font-normal">slug: {org.slug}</span>
              </td>
              <td className="p-4">
                <span className="px-2.5 py-1 bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-[10px] font-bold rounded-full uppercase">
                  {org.status || "ACTIVE"}
                </span>
              </td>
              <td className="p-4 font-medium">{org.users_count}</td>
              <td className="p-4 font-mono text-slate-400">{org.admin_email}</td>
              <td className="p-4">{org.connected_accounts}</td>
              <td className="p-4">{org.published_posts}</td>
              <td className="p-4 space-x-2" onClick={(e) => e.stopPropagation()}>
                <button
                  onClick={() => onSelectOrg(org.id)}
                  className="px-2.5 py-1 bg-teal-600/20 hover:bg-teal-600/40 text-teal-300 border border-teal-500/30 rounded text-[11px] font-medium transition-colors"
                >
                  View Details
                </button>
                <button
                  onClick={() => onResetPassword(org.id)}
                  className="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded text-[11px] font-medium transition-colors"
                >
                  Reset Password
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
