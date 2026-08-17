import { useState, useEffect } from "react";
import { Page } from "@/shared/types";
import { Btn, Badge, StatusBadge, Avatar, Card, StatCard, SectionHeader } from "@/shared/components/primitives";
import { Check, Edit2, Plus, Search, Trash2, X, Users, Activity, ShieldAlert, ShieldCheck, KeyRound, Copy, RefreshCw } from "lucide-react";
import { apiClient } from "@/shared/utils/apiClient";

interface Member {
  id: number;
  user_id: number;
  name: string;
  email: string;
  role: string;
  status: string;
  is_active: boolean;
  created_at: string;
  last_login: string;
  must_change_password?: boolean;
}

export function TeamPage({ navigate }: { navigate: (p: Page) => void }) {
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("editor");

  const [createdCredentials, setCreatedCredentials] = useState<{
    email: string;
    temporary_password?: string;
    name: string;
  } | null>(null);

  const [copied, setCopied] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [members, setMembers] = useState<Member[]>([]);
  const [currentUserRole, setCurrentUserRole] = useState("super_admin");
  const [loading, setLoading] = useState(true);
  const [editingMemberId, setEditingMemberId] = useState<number | null>(null);
  const [newRole, setNewRole] = useState("editor");
  const [orgId, setOrgId] = useState<number>(1);

  const showMessage = (msg: string) => {
    setFeedback(msg);
    window.setTimeout(() => setFeedback(null), 3000);
  };

  const showError = (msg: string) => {
    setError(msg);
    window.setTimeout(() => setError(null), 4000);
  };

  const fetchMembers = async () => {
    try {
      setLoading(true);
      let targetOrgId = 1;
      try {
        const me = await apiClient<any>("/api/v1/auth/me");
        if (me && me.organization_id) {
          targetOrgId = me.organization_id;
          setOrgId(me.organization_id);
        }
        if (me && me.role) {
          setCurrentUserRole(me.role);
        }
      } catch (meErr) {
        console.warn("Could not resolve user workspace via /auth/me:", meErr);
      }

      const data = await apiClient<Member[]>(`/api/v1/teams/${targetOrgId}/members`);
      setMembers(data || []);

      try {
        const permData = await apiClient<any>(`/api/v1/teams/${targetOrgId}/permissions`);
        if (permData && permData.current_user_role) {
          setCurrentUserRole(permData.current_user_role);
        }
      } catch (permErr) {
        console.warn("Could not fetch permissions matrix:", permErr);
      }
    } catch (e: any) {
      showError(e.message || "Failed to load members");
      setMembers([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMembers();
  }, []);

  const handleCreateMember = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email) return;

    try {
      const res = await apiClient(`/api/v1/teams/${orgId}/members`, {
        method: "POST",
        body: JSON.stringify({
          first_name: firstName,
          last_name: lastName,
          email,
          role: role.toLowerCase(),
          generate_password: true
        })
      });

      setShowCreateModal(false);
      setCreatedCredentials({
        email: res.email,
        name: res.name,
        temporary_password: res.temporary_password
      });

      setFirstName("");
      setLastName("");
      setEmail("");
      setRole("editor");
      showMessage(`User ${res.email} created successfully`);
      fetchMembers();
    } catch (e: any) {
      showError(e.message);
    }
  };

  const handleResetPassword = async (memberId: number, memberName: string) => {
    try {
      const res = await apiClient(`/api/v1/teams/${orgId}/members/${memberId}/password/reset`, {
        method: "POST"
      });

      setCreatedCredentials({
        email: res.email || memberName,
        name: memberName,
        temporary_password: res.temporary_password
      });

      showMessage(`Temporary password generated for ${memberName}`);
      fetchMembers();
    } catch (e: any) {
      showError(e.message);
    }
  };

  const handleToggleStatus = async (memberId: number, currentActive: boolean) => {
    try {
      await apiClient(`/api/v1/teams/${orgId}/members/${memberId}/status`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !currentActive })
      });

      showMessage(`Member status updated`);
      fetchMembers();
    } catch (e: any) {
      showError(e.message);
    }
  };

  const handleUpdateRole = async (memberId: number) => {
    try {
      await apiClient(`/api/v1/teams/${orgId}/members/${memberId}/role`, {
        method: "PATCH",
        body: JSON.stringify({ role: newRole.toLowerCase() })
      });

      setEditingMemberId(null);
      showMessage("Member role updated successfully");
      fetchMembers();
    } catch (e: any) {
      showError(e.message);
    }
  };

  const handleRemoveMember = async (memberId: number, memberName: string) => {
    if (!confirm(`Are you sure you want to remove ${memberName} from the workspace?`)) return;
    try {
      await apiClient(`/api/v1/teams/${orgId}/members/${memberId}`, {
        method: "DELETE"
      });

      showMessage(`${memberName} removed from team`);
      fetchMembers();
    } catch (e: any) {
      showError(e.message);
    }
  };

  const copyToClipboard = (text?: string) => {
    if (!text) return;
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const getRoleBadgeColor = (roleStr: string) => {
    if (!roleStr) return "gray";
    const r = String(roleStr).toLowerCase();
    if (r === "super_admin") return "purple";
    if (r === "admin") return "green";
    if (r === "publisher") return "blue";
    if (r === "editor") return "orange";
    return "gray";
  };

  const formatRoleName = (r: string) => {
    if (!r) return "Member";
    const roleStr = String(r).toLowerCase();
    if (roleStr === "super_admin") return "Super Admin";
    return roleStr.charAt(0).toUpperCase() + roleStr.slice(1);
  };

  const memberList = Array.isArray(members) ? members : [];
  const activeCount = memberList.filter(m => m && m.is_active && m.status === "active").length;

  return (
    <div className="p-8 max-w-[1200px] mx-auto flex flex-col gap-8" style={{ fontFamily: "Inter, sans-serif" }}>
      {feedback && (
        <div className="p-4 bg-[#0F766E]/10 border border-[#0F766E]/20 text-[#0F766E] rounded-xl text-sm flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 flex-shrink-0" />
          <span>{feedback}</span>
        </div>
      )}

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 text-red-700 rounded-xl text-sm flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-[#111827]">Team Members</h1>
          <p className="text-sm text-[#6B7280] mt-1">Manage workspace user accounts and access roles</p>
        </div>
        {(currentUserRole === "super_admin" || currentUserRole === "admin") && (
          <Btn variant="primary" size="md" onClick={() => setShowCreateModal(true)}>
            <Plus className="w-4 h-4" />
            Create Team Member
          </Btn>
        )}
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <StatCard label="Total Team Members" value={memberList.length.toString()} icon={Users} />
        <StatCard label="Active Users" value={activeCount.toString()} icon={Activity} />
        <StatCard label="Your Role" value={formatRoleName(currentUserRole)} icon={ShieldCheck} />
      </div>

      {/* Members List */}
      <Card className="overflow-hidden">
        <div className="p-4 border-b border-[#E7E5E4] flex items-center justify-between bg-[#FAFAFA]">
          <h2 className="font-medium text-sm text-[#111827]">Workspace Members ({memberList.length})</h2>
          <span className="text-xs text-[#6B7280]">Role assignment hierarchy enforced</span>
        </div>

        {loading ? (
          <div className="p-12 text-center text-sm text-[#6B7280]">Loading workspace members...</div>
        ) : memberList.length === 0 ? (
          <div className="p-12 text-center text-sm text-[#6B7280]">No team members found</div>
        ) : (
          <div className="divide-y divide-[#E7E5E4]">
            {memberList.map(member => (
              <div key={member.id} className="p-4 flex items-center justify-between hover:bg-[#F9F9F8] transition-colors">
                <div className="flex items-center gap-3">
                  <Avatar name={member.name} size="md" />
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-sm text-[#111827]">{member.name}</span>
                      <Badge variant={getRoleBadgeColor(member.role)} size="sm">
                        {formatRoleName(member.role)}
                      </Badge>
                      {!member.is_active && (
                        <Badge variant="gray" size="sm">Deactivated</Badge>
                      )}
                    </div>
                    <span className="text-xs text-[#6B7280]">{member.email}</span>
                  </div>
                </div>

                <div className="flex items-center gap-4">
                  {editingMemberId === member.id ? (
                    <div className="flex items-center gap-2">
                      <select
                        value={newRole}
                        onChange={e => setNewRole(e.target.value)}
                        className="text-xs bg-white border border-[#E7E5E4] rounded-lg px-2 py-1 focus:outline-none focus:border-[#0F766E]"
                      >
                        {currentUserRole === "super_admin" && <option value="admin">Admin</option>}
                        <option value="editor">Editor</option>
                        <option value="publisher">Publisher</option>
                        <option value="analyst">Analyst</option>
                      </select>
                      <button onClick={() => handleUpdateRole(member.id)} className="p-1 text-[#0F766E] hover:bg-[#0F766E]/10 rounded">
                        <Check className="w-4 h-4" />
                      </button>
                      <button onClick={() => setEditingMemberId(null)} className="p-1 text-[#6B7280] hover:bg-[#E7E5E4] rounded">
                        <X className="w-4 h-4" />
                      </button>
                    </div>
                  ) : (
                    <div className="flex items-center gap-2">
                      {(currentUserRole === "super_admin" || currentUserRole === "admin") && (
                        <>
                          <button
                            title="Edit Role"
                            onClick={() => { setEditingMemberId(member.id); setNewRole(member.role); }}
                            className="p-1.5 text-[#6B7280] hover:text-[#111827] hover:bg-[#E7E5E4] rounded-lg transition-colors"
                          >
                            <Edit2 className="w-4 h-4" />
                          </button>

                          <button
                            title="Reset Temporary Password"
                            onClick={() => handleResetPassword(member.id, member.name)}
                            className="p-1.5 text-[#6B7280] hover:text-[#0F766E] hover:bg-[#0F766E]/10 rounded-lg transition-colors"
                          >
                            <KeyRound className="w-4 h-4" />
                          </button>

                          <button
                            title={member.is_active ? "Deactivate User" : "Activate User"}
                            onClick={() => handleToggleStatus(member.id, member.is_active)}
                            className={`p-1.5 rounded-lg transition-colors ${member.is_active ? "text-amber-600 hover:bg-amber-50" : "text-[#0F766E] hover:bg-[#0F766E]/10"}`}
                          >
                            <RefreshCw className="w-4 h-4" />
                          </button>

                          <button
                            title="Remove Member"
                            onClick={() => handleRemoveMember(member.id, member.name)}
                            className="p-1.5 text-[#6B7280] hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </>
                      )}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      {/* Create Member Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-[480px] w-full p-6 shadow-xl flex flex-col gap-5">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold text-lg text-[#111827]">Create Team Member</h3>
              <button onClick={() => setShowCreateModal(false)} className="p-1 text-[#6B7280] hover:bg-[#E7E5E4] rounded-lg">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleCreateMember} className="flex flex-col gap-4">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs font-medium text-[#111827] block mb-1">First Name</label>
                  <input
                    type="text"
                    required
                    placeholder="John"
                    value={firstName}
                    onChange={e => setFirstName(e.target.value)}
                    className="w-full bg-white border border-[#E7E5E4] rounded-lg px-3 py-2 text-sm text-[#111827] focus:outline-none focus:border-[#0F766E]"
                  />
                </div>
                <div>
                  <label className="text-xs font-medium text-[#111827] block mb-1">Last Name</label>
                  <input
                    type="text"
                    required
                    placeholder="Doe"
                    value={lastName}
                    onChange={e => setLastName(e.target.value)}
                    className="w-full bg-white border border-[#E7E5E4] rounded-lg px-3 py-2 text-sm text-[#111827] focus:outline-none focus:border-[#0F766E]"
                  />
                </div>
              </div>

              <div>
                <label className="text-xs font-medium text-[#111827] block mb-1">Work Email</label>
                <input
                  type="email"
                  required
                  placeholder="john.doe@company.com"
                  value={email}
                  onChange={e => setEmail(e.target.value)}
                  className="w-full bg-white border border-[#E7E5E4] rounded-lg px-3 py-2 text-sm text-[#111827] focus:outline-none focus:border-[#0F766E]"
                />
              </div>

              <div>
                <label className="text-xs font-medium text-[#111827] block mb-1">Role</label>
                <select
                  value={role}
                  onChange={e => setRole(e.target.value)}
                  className="w-full bg-white border border-[#E7E5E4] rounded-lg px-3 py-2 text-sm text-[#111827] focus:outline-none focus:border-[#0F766E]"
                >
                  {currentUserRole === "super_admin" && <option value="admin">Admin</option>}
                  <option value="editor">Editor</option>
                  <option value="publisher">Publisher</option>
                  <option value="analyst">Analyst</option>
                </select>
              </div>

              <div className="p-3 bg-[#FAFAFA] border border-[#E7E5E4] rounded-xl text-xs text-[#6B7280]">
                A strong 16-character temporary password will be automatically generated by the backend and displayed once upon creation.
              </div>

              <div className="flex items-center justify-end gap-3 mt-2">
                <Btn variant="secondary" size="md" type="button" onClick={() => setShowCreateModal(false)}>
                  Cancel
                </Btn>
                <Btn variant="primary" size="md" type="submit">
                  Create User
                </Btn>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Temporary Password Credentials Display Modal */}
      {createdCredentials && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-[440px] w-full p-6 shadow-xl flex flex-col gap-4">
            <div className="flex items-center gap-3 text-[#0F766E]">
              <ShieldCheck className="w-6 h-6" />
              <h3 className="font-semibold text-lg text-[#111827]">Credentials Generated</h3>
            </div>

            <p className="text-xs text-[#6B7280]">
              User <strong className="text-[#111827]">{createdCredentials.name}</strong> ({createdCredentials.email}) has been created/reset successfully.
            </p>

            <div className="p-4 bg-[#F8F8F6] border border-[#E7E5E4] rounded-xl flex flex-col gap-2">
              <span className="text-xs text-[#6B7280] font-medium">Temporary Password (Displaying Once)</span>
              <div className="flex items-center justify-between bg-white border border-[#E7E5E4] rounded-lg p-2.5">
                <code className="text-sm font-mono font-semibold text-[#0F766E]">{createdCredentials.temporary_password}</code>
                <button
                  onClick={() => copyToClipboard(createdCredentials.temporary_password)}
                  className="p-1 text-[#6B7280] hover:text-[#0F766E] flex items-center gap-1 text-xs"
                >
                  <Copy className="w-4 h-4" />
                  <span>{copied ? "Copied!" : "Copy"}</span>
                </button>
              </div>
            </div>

            <p className="text-xs text-amber-700 bg-amber-50 border border-amber-200 p-2.5 rounded-lg">
              The user will be required to change this password on their first login.
            </p>

            <Btn variant="primary" size="md" className="w-full justify-center" onClick={() => setCreatedCredentials(null)}>
              Done
            </Btn>
          </div>
        </div>
      )}
    </div>
  );
}
