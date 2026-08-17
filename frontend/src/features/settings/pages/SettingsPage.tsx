import { useState, useEffect } from "react";
import { Page } from "@/shared/types";
import { Btn, Badge, Avatar, Card, Input, SectionHeader } from "@/shared/components/primitives";
import { Check, Copy, Key, Monitor, Plus, Trash2, Upload, Download, X } from "lucide-react";
import { apiClient } from "@/shared/utils/apiClient";

export function SettingsPage({ navigate }: { navigate: (p: Page) => void }) {
  const [tab, setTab] = useState("Profile");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [profile, setProfile] = useState({
    firstName: "Abdul",
    lastName: "Qayyum",
    email: "admin@postpilot.local",
    jobTitle: "Workspace Administrator",
    phone: "",
  });
  const [passwords, setPasswords] = useState({ current: "", next: "", confirm: "" });
  const [tfaEnabled, setTfaEnabled] = useState(true);
  const [sessions, setSessions] = useState([
    { device: "MacBook Pro — Chrome 120", location: "San Francisco, CA", current: true, time: "Now" },
    { device: "iPhone 15 Pro — Safari", location: "San Francisco, CA", current: false, time: "2 days ago" },
    { device: "Windows PC — Chrome 119", location: "New York, NY", current: false, time: "1 week ago" },
  ]);
  const [apiKeys, setApiKeys] = useState([
    { name: "Production API Key", key: "pk_live_7f9c3a...", created: "Dec 1, 2024", last: "2 hours ago" },
    { name: "Development API Key", key: "pk_test_2a8b1e...", created: "Nov 15, 2024", last: "1 week ago" },
  ]);
  const [integrations, setIntegrations] = useState([
    { name: "Slack", desc: "Get publishing notifications in Slack", icon: "SL", color: "#4A154B", connected: true },
    { name: "Google Drive", desc: "Import media directly from Google Drive", icon: "GD", color: "#1FA463", connected: true },
    { name: "Dropbox", desc: "Access and upload files from Dropbox", icon: "DB", color: "#0061FF", connected: false },
    { name: "Zapier", desc: "Connect PostPilot to 5,000+ apps via Zapier", icon: "ZP", color: "#FF4F00", connected: false },
    { name: "Webhooks", desc: "Send real-time events to your own endpoints", icon: "WH", color: "#6366F1", connected: true },
  ]);
  const [preferences, setPreferences] = useState({ tone: "Professional", language: "English (US)", length: "Medium", hashtags: 15 });

  useEffect(() => {
    async function loadUserProfile() {
      try {
        const me = await apiClient<any>("/api/v1/auth/me");
        if (me) {
          const rawName = me.name || me.email?.split("@")[0] || "Abdul Qayyum";
          const parts = rawName.trim().split(" ");
          const first = parts[0] || "Abdul";
          const last = parts.slice(1).join(" ") || (parts[0] ? "" : "Qayyum");
          setProfile({
            firstName: first,
            lastName: last,
            email: me.email || "admin@postpilot.local",
            jobTitle: me.role === "super_admin" ? "Platform Super Admin" : "Workspace Administrator",
            phone: me.phone || "",
          });
        }
      } catch (e) {
        console.warn("Failed to load user profile in Settings:", e);
      }
    }
    loadUserProfile();
  }, []);

  const showFeedback = (message: string) => {
    setFeedback(message);
    window.setTimeout(() => setFeedback(null), 2200);
  };

  const initials = `${(profile.firstName[0] || "A").toUpperCase()}${(profile.lastName[0] || profile.firstName[1] || "Q").toUpperCase()}`;
  const tabs = ["Profile", "Workspace & Brand", "Security", "Notifications", "AI Preferences", "API Keys", "Integrations"];

  return (
    <div>
      <SectionHeader title="Settings" description="Manage your account and workspace preferences" />
      {feedback && (
        <div className="mb-4 rounded-lg border border-[#0F766E]/20 bg-[#ECFDF5] px-4 py-3 text-sm text-[#0F766E]">
          {feedback}
        </div>
      )}
      <div className="grid grid-cols-4 gap-6">
        <div className="col-span-1">
          <Card className="p-2 flex flex-col gap-0.5">
            {tabs.map(t => (
              <button key={t} onClick={() => setTab(t)}
                className={`flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm font-medium text-left transition-all w-full ${tab === t || (tab === "Workspace" && t === "Workspace & Brand") ? "bg-[#ECFDF5] text-[#0F766E]" : "text-[#6B7280] hover:text-[#111827] hover:bg-[#F8F8F6]"}`}>
                {t}
              </button>
            ))}
          </Card>
        </div>

        <div className="col-span-3">
          {tab === "Profile" && (
            <Card className="p-6">
              <h3 className="font-semibold text-[#111827] mb-5">Profile Settings</h3>
              <div className="flex items-center gap-4 pb-5 border-b border-[#F3F4F6] mb-5">
                <Avatar initials={initials} color="#0F766E" size="lg" />
                <div>
                  <Btn variant="secondary" size="sm" onClick={() => showFeedback("Photo upload is ready — select a file to continue.")}><Upload className="w-3.5 h-3.5" /> Change photo</Btn>
                  <p className="text-xs text-[#9CA3AF] mt-1.5">JPG or PNG. Max 2 MB.</p>
                </div>
              </div>
              <div className="flex flex-col gap-4">
                <div className="grid grid-cols-2 gap-3">
                  <Input label="First name" value={profile.firstName} onChange={(value) => setProfile(prev => ({ ...prev, firstName: value }))} />
                  <Input label="Last name" value={profile.lastName} onChange={(value) => setProfile(prev => ({ ...prev, lastName: value }))} />
                </div>
                <Input label="Email address" type="email" value={profile.email} onChange={(value) => setProfile(prev => ({ ...prev, email: value }))} />
                <Input label="Job title" value={profile.jobTitle} onChange={(value) => setProfile(prev => ({ ...prev, jobTitle: value }))} />
                <Input label="Phone" type="tel" value={profile.phone} onChange={(value) => setProfile(prev => ({ ...prev, phone: value }))} />
                <div className="flex flex-col gap-1.5">
                  <label className="text-sm font-medium text-[#111827]">Language</label>
                  <select className="bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm focus:outline-none"><option>English (US)</option><option>English (UK)</option></select>
                </div>
                <Btn variant="primary" className="w-fit" onClick={() => showFeedback("Profile updated successfully.")}>Save profile</Btn>
              </div>
            </Card>
          )}

          {(tab === "Workspace & Brand" || tab === "Workspace") && (
            <div className="flex flex-col gap-6">
              <div className="grid grid-cols-3 gap-6">
                <div className="col-span-2 flex flex-col gap-5">
                  <Card className="p-6">
                    <h3 className="font-semibold text-[#111827] mb-4">Organization & Workspace Details</h3>
                    <div className="flex flex-col gap-4">
                      <div className="flex items-center gap-4 pb-4 border-b border-[#F3F4F6]">
                        <div className="w-14 h-14 rounded-2xl bg-[#ECFDF5] border border-emerald-100 flex items-center justify-center">
                          <span className="text-xl font-bold text-[#0F766E]">PP</span>
                        </div>
                        <div>
                          <p className="font-medium text-[#111827]">PostPilot Workspace</p>
                          <p className="text-sm text-[#6B7280]">postpilot.app</p>
                          <Btn variant="ghost" size="sm" className="mt-1 pl-0 text-xs">Change logo</Btn>
                        </div>
                      </div>
                      <Input label="Workspace name" value="PostPilot Workspace" />
                      <Input label="Website" value="https://postpilot.app" />
                      <div className="flex flex-col gap-1.5">
                        <label className="text-sm font-medium text-[#111827]">Industry</label>
                        <select className="bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm focus:outline-none">
                          <option defaultValue="Software">Technology & Software</option>
                          <option>Marketing & Advertising</option>
                          <option>Media & Entertainment</option>
                        </select>
                      </div>
                      <div className="flex flex-col gap-1.5">
                        <label className="text-sm font-medium text-[#111827]">Default timezone</label>
                        <select className="bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm focus:outline-none">
                          <option defaultValue="UTC">UTC (Coordinated Universal Time)</option>
                          <option>UTC-5 — Eastern Time</option>
                          <option>UTC-8 — Pacific Time</option>
                        </select>
                      </div>
                      <Btn variant="primary" className="w-fit" onClick={() => showFeedback("Workspace settings saved.")}>Save changes</Btn>
                    </div>
                  </Card>

                  <Card className="p-6">
                    <h3 className="font-semibold text-[#111827] mb-4">Brand Voice & Content Rules</h3>
                    <div className="flex flex-col gap-4">
                      <div className="flex flex-col gap-1.5">
                        <label className="text-sm font-medium text-[#111827]">Brand description</label>
                        <textarea rows={3} defaultValue="PostPilot is an AI-powered multi-tenant social media management platform built for automated content generation, publishing, and real-time analytics." className="w-full bg-white border border-[#E7E5E4] rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all resize-none" />
                      </div>
                      <div className="flex flex-col gap-1.5">
                        <label className="text-sm font-medium text-[#111827]">Tone keywords</label>
                        <div className="flex gap-2 flex-wrap p-3 border border-[#E7E5E4] rounded-xl min-h-[56px]">
                          {["professional", "innovative", "engaging", "data-driven", "authentic"].map(t => (
                            <span key={t} className="flex items-center gap-1 bg-[#F1F0EE] text-[#6B7280] text-xs px-2.5 py-1 rounded-lg">
                              {t} <button className="hover:text-red-500"><X className="w-2.5 h-2.5" /></button>
                            </span>
                          ))}
                        </div>
                      </div>
                      <div className="flex flex-col gap-1.5">
                        <label className="text-sm font-medium text-[#111827]">Default hashtags</label>
                        <input defaultValue="#PostPilot #SocialMedia #AIPublishing #SaaS #Marketing" className="w-full bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all" />
                      </div>
                      <Btn variant="primary" className="w-fit" onClick={() => showFeedback("Brand voice preferences saved.")}>Save brand voice</Btn>
                    </div>
                  </Card>
                </div>

                <div className="flex flex-col gap-5">
                  <Card className="p-5">
                    <h3 className="font-semibold text-[#111827] mb-3">Brand Assets</h3>
                    <div className="flex flex-col gap-2">
                      {[
                        { label: "Primary Logo", size: "1.2 MB", bg: "#ECFDF5" },
                        { label: "Logo (Dark)", size: "0.9 MB", bg: "#171717" },
                        { label: "Logo (White)", size: "0.8 MB", bg: "#374151" },
                        { label: "Brand Icon", size: "0.3 MB", bg: "#ECFDF5" },
                      ].map(a => (
                        <div key={a.label} className="flex items-center gap-3 p-3 border border-[#E7E5E4] rounded-xl">
                          <div className="w-10 h-10 rounded-lg flex items-center justify-center text-xs font-bold text-white" style={{ backgroundColor: a.bg === "#ECFDF5" ? "#0F766E" : a.bg }}>
                            PP
                          </div>
                          <div className="flex-1 min-w-0">
                            <p className="text-sm font-medium text-[#111827]">{a.label}</p>
                            <p className="text-xs text-[#9CA3AF]">{a.size} · PNG</p>
                          </div>
                          <button className="text-[#9CA3AF] hover:text-[#111827]"><Download className="w-4 h-4" /></button>
                        </div>
                      ))}
                      <Btn variant="secondary" size="sm" className="w-full justify-center mt-1" onClick={() => showFeedback("Select a brand asset file to upload.")}><Upload className="w-3.5 h-3.5" /> Upload asset</Btn>
                    </div>
                  </Card>

                  <Card className="p-5">
                    <h3 className="font-semibold text-[#111827] mb-3">Usage & Quotas</h3>
                    {[
                      { label: "Posts this month", used: 12, total: 100 },
                      { label: "Storage used", used: 145, total: 1024, unit: "MB" },
                      { label: "AI credits", used: 92, total: 500 },
                    ].map(u => (
                      <div key={u.label} className="mb-3">
                        <div className="flex justify-between text-xs text-[#6B7280] mb-1.5">
                          <span>{u.label}</span>
                          <span>{u.used}{u.unit || ""} / {u.total}{u.unit || ""}</span>
                        </div>
                        <div className="h-2 bg-[#F1F0EE] rounded-full overflow-hidden">
                          <div className="h-full bg-[#0F766E] rounded-full" style={{ width: `${(u.used / u.total) * 100}%` }} />
                        </div>
                      </div>
                    ))}
                  </Card>
                </div>
              </div>
            </div>
          )}

          {tab === "Security" && (
            <div className="flex flex-col gap-5">
              <Card className="p-6">
                <h3 className="font-semibold text-[#111827] mb-4">Change Password</h3>
                <div className="flex flex-col gap-4 max-w-md">
                  <Input label="Current password" type="password" value={passwords.current} onChange={(value) => setPasswords(prev => ({ ...prev, current: value }))} placeholder="••••••••" />
                  <Input label="New password" type="password" value={passwords.next} onChange={(value) => setPasswords(prev => ({ ...prev, next: value }))} placeholder="Min. 8 characters" />
                  <Input label="Confirm new password" type="password" value={passwords.confirm} onChange={(value) => setPasswords(prev => ({ ...prev, confirm: value }))} placeholder="Repeat new password" />
                  <Btn variant="primary" className="w-fit" onClick={() => passwords.next === passwords.confirm ? showFeedback("Password updated successfully.") : showFeedback("Passwords do not match.")}>Update password</Btn>
                </div>
              </Card>
              <Card className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="font-semibold text-[#111827]">Two-Factor Authentication</h3>
                    <p className="text-sm text-[#6B7280] mt-1">Add an extra layer of security to your account.</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className={`text-xs font-medium ${tfaEnabled ? "text-[#15803D]" : "text-[#6B7280]"}`}>{tfaEnabled ? "Enabled" : "Disabled"}</span>
                    <button type="button" onClick={() => { setTfaEnabled(prev => !prev); showFeedback(tfaEnabled ? "Two-factor authentication disabled." : "Two-factor authentication enabled."); }} className={`w-11 h-6 rounded-full relative cursor-pointer transition-colors ${tfaEnabled ? "bg-[#0F766E]" : "bg-[#D1D5DB]"}`}>
                      <div className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-transform ${tfaEnabled ? "right-0.5" : "left-0.5"}`} />
                    </button>
                  </div>
                </div>
              </Card>
              <Card className="p-6">
                <h3 className="font-semibold text-[#111827] mb-3">Active Sessions</h3>
                {sessions.map((s, i) => (
                  <div key={i} className="flex items-center justify-between py-3 border-b border-[#F3F4F6] last:border-0">
                    <div className="flex items-center gap-3">
                      <Monitor className="w-5 h-5 text-[#9CA3AF]" />
                      <div>
                        <p className="text-sm font-medium text-[#111827]">{s.device}</p>
                        <p className="text-xs text-[#9CA3AF]">{s.location} · {s.time}</p>
                      </div>
                    </div>
                    {s.current ? <Badge color="green">Current session</Badge> : <Btn variant="ghost" size="sm" onClick={() => { setSessions(prev => prev.filter((_, index) => index !== i)); showFeedback("Session revoked."); }}>Revoke</Btn>}
                  </div>
                ))}
              </Card>
            </div>
          )}

          {tab === "API Keys" && (
            <Card className="p-6">
              <div className="flex items-center justify-between mb-5">
                <div>
                  <h3 className="font-semibold text-[#111827]">API Keys</h3>
                  <p className="text-sm text-[#6B7280] mt-0.5">Manage API keys for programmatic access.</p>
                </div>
                <Btn variant="primary" size="sm" onClick={() => { setApiKeys(prev => [{ name: "New API Key", key: `pk_test_${Math.random().toString(36).slice(2, 8)}`, created: "Just now", last: "Just now" }, ...prev]); showFeedback("API key created."); }}><Plus className="w-4 h-4" /> Create key</Btn>
              </div>
              <div className="flex flex-col gap-3">
                {apiKeys.map(k => (
                  <div key={k.name} className="flex items-center gap-4 p-4 border border-[#E7E5E4] rounded-xl">
                    <Key className="w-4 h-4 text-[#9CA3AF] flex-shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-[#111827]">{k.name}</p>
                      <p className="text-xs font-mono text-[#9CA3AF] mt-0.5">{k.key} · Last used {k.last}</p>
                    </div>
                    <div className="flex gap-2">
                      <Btn variant="ghost" size="sm" onClick={() => { navigator.clipboard?.writeText(k.key); showFeedback("API key copied to clipboard."); }}><Copy className="w-3.5 h-3.5" /></Btn>
                      <Btn variant="ghost" size="sm" className="text-red-500 hover:bg-red-50" onClick={() => { setApiKeys(prev => prev.filter(item => item.name !== k.name)); showFeedback("API key removed."); }}><Trash2 className="w-3.5 h-3.5" /></Btn>
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          )}

          {tab === "Integrations" && (
            <div className="flex flex-col gap-4">
              {integrations.map(int => (
                <Card key={int.name} className="p-5 flex items-center gap-4">
                  <div className="w-12 h-12 rounded-xl text-white font-bold text-sm flex items-center justify-center flex-shrink-0" style={{ backgroundColor: int.color }}>{int.icon}</div>
                  <div className="flex-1">
                    <p className="font-medium text-[#111827]">{int.name}</p>
                    <p className="text-sm text-[#6B7280]">{int.desc}</p>
                  </div>
                  {int.connected
                    ? <div className="flex gap-2"><Badge color="green">Connected</Badge><Btn variant="ghost" size="sm" onClick={() => showFeedback(`${int.name} settings opened.`)}>Configure</Btn></div>
                    : <Btn variant="secondary" size="sm" onClick={() => { setIntegrations(prev => prev.map(item => item.name === int.name ? { ...item, connected: true } : item)); showFeedback(`${int.name} connected.`); }}><Plus className="w-3.5 h-3.5" /> Connect</Btn>
                  }
                </Card>
              ))}
            </div>
          )}

          {tab === "Notifications" && (
            <Card className="p-6">
              <h3 className="font-semibold text-[#111827] mb-5">Notification Preferences</h3>
              <div className="flex flex-col gap-0">
                {[
                  { label: "Post published successfully", email: true, push: true, slack: true },
                  { label: "Post publishing failed", email: true, push: true, slack: true },
                  { label: "Scheduled post reminder", email: true, push: false, slack: false },
                  { label: "Account token expiring", email: true, push: true, slack: false },
                  { label: "Team member invitation accepted", email: true, push: false, slack: true },
                  { label: "Monthly analytics report", email: true, push: false, slack: false },
                ].map(n => (
                  <div key={n.label} className="flex items-center py-3 border-b border-[#F3F4F6] last:border-0 gap-4">
                    <span className="flex-1 text-sm text-[#374151]">{n.label}</span>
                    {["email", "push", "slack"].map(ch => (
                      <label key={ch} className="flex items-center gap-1.5 text-xs text-[#9CA3AF] cursor-pointer">
                        <div className={`w-4 h-4 rounded border-2 flex items-center justify-center ${n[ch as keyof typeof n] ? "bg-[#0F766E] border-[#0F766E]" : "border-[#D1D5DB]"}`}>
                          {n[ch as keyof typeof n] && <Check className="w-2.5 h-2.5 text-white" />}
                        </div>
                        {ch.charAt(0).toUpperCase() + ch.slice(1)}
                      </label>
                    ))}
                  </div>
                ))}
              </div>
              <Btn variant="primary" className="mt-5 w-fit" onClick={() => showFeedback("Notification preferences saved.")}>Save preferences</Btn>
            </Card>
          )}

          {tab === "AI Preferences" && (
            <Card className="p-6">
              <h3 className="font-semibold text-[#111827] mb-5">AI Generation Preferences</h3>
              <div className="flex flex-col gap-5">
                <div className="flex flex-col gap-1.5">
                  <label className="text-sm font-medium text-[#111827]">Default tone</label>
                  <select className="bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm focus:outline-none"><option>Professional</option><option>Casual</option><option>Inspirational</option></select>
                </div>
                <div className="flex flex-col gap-1.5">
                  <label className="text-sm font-medium text-[#111827]">Default language</label>
                  <select className="bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm focus:outline-none"><option>English (US)</option><option>Spanish</option></select>
                </div>
                <div className="flex flex-col gap-1.5">
                  <label className="text-sm font-medium text-[#111827]">Caption length preference</label>
                  <div className="flex gap-2">
                    {["Short", "Medium", "Long"].map(l => (
                      <button key={l} className={`px-4 py-2 rounded-lg text-sm border transition-all ${l === "Medium" ? "bg-[#ECFDF5] border-[#0F766E] text-[#0F766E]" : "border-[#E7E5E4] text-[#6B7280]"}`}>{l}</button>
                    ))}
                  </div>
                </div>
                <div className="flex flex-col gap-1.5">
                  <label className="text-sm font-medium text-[#111827]">Hashtag count target</label>
                  <input type="range" min="5" max="30" defaultValue="15" className="w-full accent-[#0F766E]" />
                  <div className="flex justify-between text-xs text-[#9CA3AF]"><span>5</span><span>15 (current)</span><span>30</span></div>
                </div>
                <Btn variant="primary" className="w-fit" onClick={() => showFeedback("AI preferences saved.")}>Save preferences</Btn>
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
