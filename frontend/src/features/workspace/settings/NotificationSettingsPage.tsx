import React, { useState } from "react";

interface NotificationSettingsPageProps {
  notifications: any;
  onSave: (data: any) => Promise<void>;
}

export function NotificationSettingsPage({ notifications, onSave }: NotificationSettingsPageProps) {
  const [form, setForm] = useState({
    publishing_failures: notifications?.publishing_failures ?? true,
    publishing_success: notifications?.publishing_success ?? false,
    weekly_reports: notifications?.weekly_reports ?? true,
    monthly_reports: notifications?.monthly_reports ?? true,
    security_alerts: notifications?.security_alerts ?? true
  });
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setMsg("");
    try {
      await onSave(form);
      setMsg("✓ Notification settings updated successfully.");
    } catch (err: any) {
      setMsg(`❌ Error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-4 text-xs">
      <h4 className="font-bold text-white text-sm">Workspace Notification Alerts & Reports</h4>

      {msg && (
        <div className={`p-3 rounded-lg border text-xs font-medium ${
          msg.startsWith("✓") ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300" : "bg-red-500/10 border-red-500/30 text-red-300"
        }`}>
          {msg}
        </div>
      )}

      <div className="space-y-3">
        <div className="flex items-center justify-between py-2 border-b border-slate-800">
          <div>
            <span className="font-bold text-white block">Publishing Failure Alerts</span>
            <span className="text-slate-400">Immediate email & in-app alert when a post fails to publish.</span>
          </div>
          <input
            type="checkbox"
            checked={form.publishing_failures}
            onChange={(e) => setForm({ ...form, publishing_failures: e.target.checked })}
            className="w-4 h-4 rounded bg-[#1E293B] border-slate-700 text-teal-500"
          />
        </div>

        <div className="flex items-center justify-between py-2 border-b border-slate-800">
          <div>
            <span className="font-bold text-white block">Weekly Analytics Digest</span>
            <span className="text-slate-400">Automated performance summary sent every Monday.</span>
          </div>
          <input
            type="checkbox"
            checked={form.weekly_reports}
            onChange={(e) => setForm({ ...form, weekly_reports: e.target.checked })}
            className="w-4 h-4 rounded bg-[#1E293B] border-slate-700 text-teal-500"
          />
        </div>

        <div className="flex items-center justify-between py-2">
          <div>
            <span className="font-bold text-white block">Security & Access Alerts</span>
            <span className="text-slate-400">Notify admins when new devices or API keys log in.</span>
          </div>
          <input
            type="checkbox"
            checked={form.security_alerts}
            onChange={(e) => setForm({ ...form, security_alerts: e.target.checked })}
            className="w-4 h-4 rounded bg-[#1E293B] border-slate-700 text-teal-500"
          />
        </div>
      </div>

      <div className="flex justify-end pt-2">
        <button
          type="submit"
          disabled={saving}
          className="px-5 py-2.5 bg-teal-600 hover:bg-teal-500 text-white font-bold rounded-lg shadow-lg shadow-teal-900/30"
        >
          {saving ? "Saving Notifications..." : "Save Notifications"}
        </button>
      </div>
    </form>
  );
}
