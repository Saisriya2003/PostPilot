import React from "react";

interface PlatformUsersPageProps {
  users: any[];
}

export function PlatformUsersPage({ users }: PlatformUsersPageProps) {
  return (
    <div className="space-y-4">
      <h3 className="text-sm font-bold text-white">Platform Super Admin Operators</h3>
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl overflow-hidden">
        <table className="w-full text-left text-xs">
          <thead className="bg-[#1E293B] text-slate-400 uppercase tracking-wider text-[10px]">
            <tr>
              <th className="p-4">User</th>
              <th className="p-4">Role</th>
              <th className="p-4">Status</th>
              <th className="p-4">Last Login</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800 text-slate-300">
            {users.map((u) => (
              <tr key={u.id} className="hover:bg-slate-800/40">
                <td className="p-4 font-semibold text-white">
                  {u.name}
                  <span className="block text-[10px] text-slate-500 font-mono font-normal">{u.email}</span>
                </td>
                <td className="p-4">
                  <span className="px-2 py-0.5 bg-teal-500/10 text-teal-400 border border-teal-500/20 text-[10px] font-bold rounded">
                    {u.role}
                  </span>
                </td>
                <td className="p-4">
                  <span className="text-emerald-400 font-bold">{u.status}</span>
                </td>
                <td className="p-4 text-slate-400">{u.last_login || "Never"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
