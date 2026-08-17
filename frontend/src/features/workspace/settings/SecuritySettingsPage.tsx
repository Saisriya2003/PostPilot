import React, { useState } from "react";

interface SecuritySettingsPageProps {
  security: any;
  onSave: (data: any) => Promise<void>;
}

export function SecuritySettingsPage({ security, onSave }: SecuritySettingsPageProps) {
  const [form, setForm] = useState({
    require_mfa: security?.require_mfa ?? false,
    session_timeout_minutes: security?.session_timeout_minutes || 60,
    remember_devices: security?.remember_devices ?? true,
    max_active_sessions: security?.max_active_sessions || 5
  });
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setMsg("");
    try {
      await onSave(form);
      setMsg("✓ Security policies updated successfully.");
    } catch (err: any) {
      setMsg(`❌ Error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-4 text-xs">
      <h4 className="font-bold text-white text-sm">Workspace Security Policies</h4>

      {msg && (
        <div className={`p-3 rounded-lg border text-xs font-medium ${
          msg.startsWith("✓") ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300" : "bg-red-500/10 border-red-500/30 text-red-300"
        }`}>
          {msg}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="text-slate-300 block mb-1">Session Inactivity Timeout (minutes)</label>
          <input
            type="number"
            value={form.session_timeout_minutes}
            onChange={(e) => setForm({ ...form, session_timeout_minutes: parseInt(e.target.value) || 60 })}
            className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white font-mono"
          />
        </div>

        <div>
          <label className="text-slate-300 block mb-1">Max Active Sessions per User</label>
          <input
            type="number"
            value={form.max_active_sessions}
            onChange={(e) => setForm({ ...form, max_active_sessions: parseInt(e.target.value) || 5 })}
            className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white font-mono"
          />
        </div>
      </div>

      <div className="flex items-center space-x-3 pt-2">
        <input
          type="checkbox"
          id="require_mfa"
          checked={form.require_mfa}
          onChange={(e) => setForm({ ...form, require_mfa: e.target.checked })}
          className="w-4 h-4 rounded bg-[#1E293B] border-slate-700 text-teal-500"
        />
        <label htmlFor="require_mfa" className="text-slate-300">
          Enforce Two-Factor Authentication (2FA / MFA) for all team members
        </label>
      </div>

      <div className="flex justify-end pt-2">
        <button
          type="submit"
          disabled={saving}
          className="px-5 py-2.5 bg-teal-600 hover:bg-teal-500 text-white font-bold rounded-lg shadow-lg shadow-teal-900/30"
        >
          {saving ? "Saving Security Policies..." : "Save Security Policies"}
        </button>
      </div>
    </form>
  );
}
