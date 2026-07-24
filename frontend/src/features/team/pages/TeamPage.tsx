import { useState } from "react";
import { Page } from "@/shared/types";
import { Btn, Badge, StatusBadge, Avatar, Card, StatCard, SectionHeader } from "@/shared/components/primitives";
import { Check, Edit2, Plus, Search, Send, Trash2, X, Users, Activity, Mail } from "lucide-react";
import { TEAM } from "@/shared/constants/mockData";

export function TeamPage({ navigate }: { navigate: (p: Page) => void }) {
  const [showInvite, setShowInvite] = useState(false);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState("Editor");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [members, setMembers] = useState(TEAM);

  const showMessage = (message: string) => {
    setFeedback(message);
    window.setTimeout(() => setFeedback(null), 2200);
  };

  return (
    <div>
      <SectionHeader
        title="Team"
        description="Manage your workspace members and permissions"
        action={<Btn variant="primary" onClick={() => setShowInvite(true)}><Plus className="w-4 h-4" /> Invite member</Btn>}
      />

      {feedback && (
        <div className="mb-4 rounded-lg border border-[#0F766E]/20 bg-[#ECFDF5] px-4 py-3 text-sm text-[#0F766E]">
          {feedback}
        </div>
      )}

      {showInvite && (
        <Card className="p-6 mb-6 border-[#0F766E]/30">
          <h3 className="font-semibold text-[#111827] mb-4">Invite Team Member</h3>
          <div className="flex gap-3">
            <input value={inviteEmail} onChange={(e) => setInviteEmail(e.target.value)} placeholder="colleague@company.com" className="flex-1 bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all" />
            <select value={inviteRole} onChange={(e) => setInviteRole(e.target.value)} className="bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm focus:outline-none">
              <option>Editor</option>
              <option>Viewer</option>
              <option>Admin</option>
            </select>
            <Btn variant="primary" onClick={() => { setShowInvite(false); setInviteEmail(""); showMessage(`Invite sent to ${inviteEmail || "your teammate"} as ${inviteRole}.`); }}><Send className="w-4 h-4" /> Send invite</Btn>
            <Btn variant="ghost" onClick={() => setShowInvite(false)}><X className="w-4 h-4" /></Btn>
          </div>
        </Card>
      )}

      <div className="grid grid-cols-3 gap-4 mb-6">
        <StatCard label="Total Members" value="5" icon={Users} />
        <StatCard label="Active Now" value="3" icon={Activity} />
        <StatCard label="Pending Invites" value="1" icon={Mail} />
      </div>

      <Card className="overflow-hidden">
        <div className="p-5 border-b border-[#E7E5E4] flex items-center justify-between">
          <h3 className="font-semibold text-[#111827]">Members</h3>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#9CA3AF]" />
            <input placeholder="Search members..." className="bg-[#F8F8F6] border border-[#E7E5E4] rounded-lg pl-9 pr-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all" />
          </div>
        </div>
        <table className="w-full">
          <thead>
            <tr className="border-b border-[#E7E5E4] bg-[#FAFAFA]">
              <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Member</th>
              <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Role</th>
              <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Status</th>
              <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Last Active</th>
              <th className="px-5 py-3" />
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F3F4F6]">
            {members.map(member => (
              <tr key={member.id} className="hover:bg-[#FAFAFA] transition-colors">
                <td className="px-5 py-4">
                  <div className="flex items-center gap-3">
                    <Avatar initials={member.initials} color={member.color} size="sm" />
                    <div>
                      <p className="text-sm font-medium text-[#111827]">{member.name}</p>
                      <p className="text-xs text-[#9CA3AF]">{member.email}</p>
                    </div>
                  </div>
                </td>
                <td className="px-5 py-4">
                  <Badge color={member.role === "Admin" ? "green" : member.role === "Editor" ? "blue" : "gray"}>{member.role}</Badge>
                </td>
                <td className="px-5 py-4"><StatusBadge status={member.status} /></td>
                <td className="px-5 py-4 text-sm text-[#6B7280]">{member.lastActive}</td>
                <td className="px-5 py-4">
                  <div className="flex gap-1 justify-end">
                    <button onClick={() => showMessage(`Editing ${member.name} is ready for the next step.`)} className="w-7 h-7 rounded-lg text-[#9CA3AF] hover:text-[#111827] hover:bg-[#F1F0EE] flex items-center justify-center"><Edit2 className="w-3.5 h-3.5" /></button>
                    <button onClick={() => { setMembers(prev => prev.filter(item => item.id !== member.id)); showMessage(`${member.name} removed from the team.`); }} className="w-7 h-7 rounded-lg text-[#9CA3AF] hover:text-red-500 hover:bg-red-50 flex items-center justify-center"><Trash2 className="w-3.5 h-3.5" /></button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <Card className="mt-6 p-6">
        <h3 className="font-semibold text-[#111827] mb-4">Role Permissions</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-[#E7E5E4]">
                <th className="text-left py-2 pr-4 text-[#6B7280] font-medium">Permission</th>
                <th className="text-center py-2 px-4 text-[#6B7280] font-medium">Admin</th>
                <th className="text-center py-2 px-4 text-[#6B7280] font-medium">Editor</th>
                <th className="text-center py-2 px-4 text-[#6B7280] font-medium">Viewer</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F3F4F6]">
              {[
                ["Create & edit posts", true, true, false],
                ["Publish posts", true, true, false],
                ["View analytics", true, true, true],
                ["Manage team", true, false, false],
                ["Connect social accounts", true, false, false],
                ["Access AI Studio", true, true, true],
              ].map(([label, admin, editor, viewer]) => (
                <tr key={label as string} className="hover:bg-[#FAFAFA]">
                  <td className="py-2.5 pr-4 text-[#374151]">{label}</td>
                  {[admin, editor, viewer].map((v, i) => (
                    <td key={i} className="text-center py-2.5 px-4">
                      {v ? <Check className="w-4 h-4 text-[#15803D] mx-auto" /> : <X className="w-4 h-4 text-[#E7E5E4] mx-auto" />}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

// ─── Workspace ────────────────────────────────────────────────────────────────
