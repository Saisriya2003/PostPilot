import React, { useState } from "react";
import { apiClient } from "@/shared/utils/apiClient";

interface CreateOrganizationDialogProps {
  onClose: () => void;
  onCreated: () => void;
}

export function CreateOrganizationDialog({ onClose, onCreated }: CreateOrganizationDialogProps) {
  const [form, setForm] = useState({
    name: "",
    slug: "",
    admin_first_name: "",
    admin_last_name: "",
    admin_email: "",
    timezone: "UTC",
    language: "en",
    currency: "USD"
  });
  const [createdCredentials, setCreatedCredentials] = useState<any>(null);
  const [creating, setCreating] = useState(false);
  const [stepNotice, setStepNotice] = useState("");
  const [errorMsg, setErrorMsg] = useState("");
  const [copied, setCopied] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setCreating(true);
    setErrorMsg("");
    setStepNotice("Step 1/5: Validating tenant parameters...");

    try {
      setTimeout(() => setStepNotice("Step 2/5: Creating tenant record & workspace defaults..."), 200);
      setTimeout(() => setStepNotice("Step 3/5: Provisioning Organization Admin & credentials..."), 400);
      setTimeout(() => setStepNotice("Step 4/5: Initializing Quotas, Notifications & Audit Trail..."), 600);
      setTimeout(() => setStepNotice("Step 5/5: Activating Tenant..."), 800);

      const res = await apiClient("/api/v1/platform/organizations", {
        method: "POST",
        body: JSON.stringify(form),
      });
      setCreatedCredentials(res);
      onCreated();
    } catch (err: any) {
      setErrorMsg(err.message || "Tenant provisioning failed.");
    } finally {
      setCreating(false);
      setStepNotice("");
    }
  }

  function handleCopyCredentials() {
    if (!createdCredentials) return;
    const text = `PostPilot Tenant Credentials\nOrganization: ${createdCredentials.organization?.name}\nLogin URL: ${createdCredentials.login_url}\nAdmin Email: ${createdCredentials.admin_user?.email}\nTemporary Password: ${createdCredentials.temporary_password}\n(Password change mandated on first login)`;
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 3000);
  }

  return (
    <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="max-w-lg w-full bg-[#0F172A] border border-slate-800 rounded-xl p-6 shadow-2xl space-y-4">
        <div className="flex justify-between items-center border-b border-slate-800 pb-3">
          <h3 className="text-sm font-bold text-white">Provision New Customer Tenant</h3>
          <button onClick={onClose} className="text-slate-400 hover:text-white">✕</button>
        </div>

        {errorMsg && (
          <div className="p-3 bg-red-500/10 border border-red-500/30 rounded-lg text-red-300 text-xs">
            ⚠️ {errorMsg}
          </div>
        )}

        {!createdCredentials ? (
          <form onSubmit={handleSubmit} className="space-y-3 text-xs">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-slate-300 block mb-1">Organization Name</label>
                <input
                  type="text"
                  required
                  placeholder="Acme Enterprise"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white"
                />
              </div>
              <div>
                <label className="text-slate-300 block mb-1">Workspace Slug</label>
                <input
                  type="text"
                  required
                  placeholder="acme-corp"
                  value={form.slug}
                  onChange={(e) => setForm({ ...form, slug: e.target.value.toLowerCase().trim() })}
                  className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white font-mono"
                />
              </div>
            </div>

            <div className="grid grid-cols-3 gap-2">
              <div>
                <label className="text-slate-300 block mb-1">Timezone</label>
                <select
                  value={form.timezone}
                  onChange={(e) => setForm({ ...form, timezone: e.target.value })}
                  className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white"
                >
                  <option value="UTC">UTC</option>
                  <option value="America/New_York">EST (New York)</option>
                  <option value="Europe/London">GMT (London)</option>
                  <option value="Asia/Tokyo">JST (Tokyo)</option>
                </select>
              </div>
              <div>
                <label className="text-slate-300 block mb-1">Language</label>
                <select
                  value={form.language}
                  onChange={(e) => setForm({ ...form, language: e.target.value })}
                  className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white"
                >
                  <option value="en">English (en)</option>
                  <option value="es">Spanish (es)</option>
                  <option value="fr">French (fr)</option>
                </select>
              </div>
              <div>
                <label className="text-slate-300 block mb-1">Currency</label>
                <select
                  value={form.currency}
                  onChange={(e) => setForm({ ...form, currency: e.target.value })}
                  className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white"
                >
                  <option value="USD">USD ($)</option>
                  <option value="EUR">EUR (€)</option>
                  <option value="GBP">GBP (£)</option>
                </select>
              </div>
            </div>

            <div className="border-t border-slate-800 pt-3">
              <span className="text-[11px] font-bold text-teal-400 uppercase tracking-wider block mb-2">Organization Admin</span>
              <div className="grid grid-cols-2 gap-2 mb-2">
                <div>
                  <label className="text-slate-300 block mb-1">Admin First Name</label>
                  <input
                    type="text"
                    required
                    placeholder="Jane"
                    value={form.admin_first_name}
                    onChange={(e) => setForm({ ...form, admin_first_name: e.target.value })}
                    className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white"
                  />
                </div>
                <div>
                  <label className="text-slate-300 block mb-1">Admin Last Name</label>
                  <input
                    type="text"
                    required
                    placeholder="Doe"
                    value={form.admin_last_name}
                    onChange={(e) => setForm({ ...form, admin_last_name: e.target.value })}
                    className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white"
                  />
                </div>
              </div>
              <div>
                <label className="text-slate-300 block mb-1">Admin Email</label>
                <input
                  type="email"
                  required
                  placeholder="jane.doe@acme.com"
                  value={form.admin_email}
                  onChange={(e) => setForm({ ...form, admin_email: e.target.value })}
                  className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white font-mono"
                />
              </div>
            </div>

            {stepNotice && (
              <div className="p-2.5 bg-teal-500/10 border border-teal-500/20 rounded-lg text-teal-300 text-[11px] animate-pulse">
                ⚙️ {stepNotice}
              </div>
            )}

            <div className="pt-3 flex justify-end space-x-2">
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 bg-slate-800 text-slate-300 rounded-lg"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={creating}
                className="px-4 py-2 bg-teal-600 hover:bg-teal-500 text-white font-semibold rounded-lg shadow-lg shadow-teal-900/30"
              >
                {creating ? "Provisioning Tenant..." : "Provision Tenant"}
              </button>
            </div>
          </form>
        ) : (
          <div className="space-y-4 text-xs">
            <div className="p-3 bg-emerald-500/10 border border-emerald-500/20 rounded-lg text-emerald-300 font-semibold">
              ✓ Tenant Provisioned & Activated Successfully!
            </div>

            <div className="bg-[#1E293B] p-4 rounded-xl space-y-2 border border-slate-700 font-mono text-slate-200">
              <div className="text-[11px] text-teal-400 font-bold uppercase tracking-wider">Tenant Credentials Summary</div>
              <div className="flex justify-between py-1 border-b border-slate-700/60">
                <span className="text-slate-400">Organization:</span>
                <span className="text-white font-bold">{createdCredentials.organization?.name}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-700/60">
                <span className="text-slate-400">Admin Email:</span>
                <span className="text-teal-300">{createdCredentials.admin_user?.email}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-700/60">
                <span className="text-slate-400">Temporary Password:</span>
                <span className="text-emerald-400 font-bold">{createdCredentials.temporary_password}</span>
              </div>
              <div className="flex justify-between py-1">
                <span className="text-slate-400">Login URL:</span>
                <span className="text-blue-300">{createdCredentials.login_url}</span>
              </div>
            </div>

            <div className="p-3 bg-amber-500/10 border border-amber-500/20 text-amber-300 text-[11px] rounded-lg">
              ⚠️ Password displayed <strong>ONLY ONCE</strong>. Copy credentials now before closing.
            </div>

            <div className="flex space-x-2">
              <button
                onClick={handleCopyCredentials}
                className="flex-1 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 font-medium rounded-lg transition-colors border border-slate-700"
              >
                {copied ? "✓ Copied to Clipboard!" : "Copy Credentials"}
              </button>
              <button
                onClick={onClose}
                className="flex-1 py-2 bg-teal-600 hover:bg-teal-500 text-white font-semibold rounded-lg transition-colors"
              >
                Done
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
