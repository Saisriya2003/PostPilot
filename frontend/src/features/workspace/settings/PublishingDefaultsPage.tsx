import React, { useState } from "react";

interface PublishingDefaultsPageProps {
  publishing: any;
  onSave: (data: any) => Promise<void>;
}

export function PublishingDefaultsPage({ publishing, onSave }: PublishingDefaultsPageProps) {
  const [form, setForm] = useState({
    default_publish_time: publishing?.default_publish_time || "09:00",
    auto_schedule: publishing?.auto_schedule ?? true,
    default_hashtags: publishing?.default_hashtags || "#postpilot #social",
    default_signature: publishing?.default_signature || "-- Sent via PostPilot",
    watermark_enabled: publishing?.watermark_enabled ?? false
  });
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setMsg("");
    try {
      await onSave(form);
      setMsg("✓ Publishing defaults updated successfully.");
    } catch (err: any) {
      setMsg(`❌ Error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-4 text-xs">
      <h4 className="font-bold text-white text-sm">Publishing & Automation Defaults</h4>

      {msg && (
        <div className={`p-3 rounded-lg border text-xs font-medium ${
          msg.startsWith("✓") ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300" : "bg-red-500/10 border-red-500/30 text-red-300"
        }`}>
          {msg}
        </div>
      )}

      <div className="space-y-3">
        <div>
          <label className="text-slate-300 block mb-1">Default Scheduled Time</label>
          <input
            type="time"
            value={form.default_publish_time}
            onChange={(e) => setForm({ ...form, default_publish_time: e.target.value })}
            className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white font-mono"
          />
        </div>

        <div>
          <label className="text-slate-300 block mb-1">Default Hashtags (auto-appended)</label>
          <input
            type="text"
            value={form.default_hashtags}
            onChange={(e) => setForm({ ...form, default_hashtags: e.target.value })}
            placeholder="#marketing #social"
            className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white font-mono"
          />
        </div>

        <div>
          <label className="text-slate-300 block mb-1">Default Post Signature</label>
          <textarea
            rows={2}
            value={form.default_signature}
            onChange={(e) => setForm({ ...form, default_signature: e.target.value })}
            className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white"
          />
        </div>

        <div className="flex items-center space-x-3 pt-2">
          <input
            type="checkbox"
            id="auto_schedule"
            checked={form.auto_schedule}
            onChange={(e) => setForm({ ...form, auto_schedule: e.target.checked })}
            className="w-4 h-4 rounded bg-[#1E293B] border-slate-700 text-teal-500"
          />
          <label htmlFor="auto_schedule" className="text-slate-300">
            Enable Smart Auto-Scheduling for best engagement hours
          </label>
        </div>
      </div>

      <div className="flex justify-end pt-2">
        <button
          type="submit"
          disabled={saving}
          className="px-5 py-2.5 bg-teal-600 hover:bg-teal-500 text-white font-bold rounded-lg shadow-lg shadow-teal-900/30"
        >
          {saving ? "Saving Publishing Defaults..." : "Save Publishing Defaults"}
        </button>
      </div>
    </form>
  );
}
