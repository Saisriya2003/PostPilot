import React, { useState } from "react";

interface LocalizationPageProps {
  localization: any;
  onSave: (data: any) => Promise<void>;
}

export function LocalizationPage({ localization, onSave }: LocalizationPageProps) {
  const [form, setForm] = useState({
    timezone: localization?.timezone || "UTC",
    language: localization?.language || "en",
    currency: localization?.currency || "USD",
    country: localization?.country || "US",
    date_format: localization?.date_format || "YYYY-MM-DD",
    time_format: localization?.time_format || "24 Hour",
    week_starts_on: localization?.week_starts_on || "Monday"
  });
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setMsg("");
    try {
      await onSave(form);
      setMsg("✓ Workspace localization updated successfully.");
    } catch (err: any) {
      setMsg(`❌ Error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-4 text-xs">
      <h4 className="font-bold text-white text-sm">Localization & Regional Settings</h4>

      {msg && (
        <div className={`p-3 rounded-lg border text-xs font-medium ${
          msg.startsWith("✓") ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300" : "bg-red-500/10 border-red-500/30 text-red-300"
        }`}>
          {msg}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="text-slate-300 block mb-1">Timezone</label>
          <select
            value={form.timezone}
            onChange={(e) => setForm({ ...form, timezone: e.target.value })}
            className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white"
          >
            <option value="UTC">UTC (Coordinated Universal Time)</option>
            <option value="America/New_York">EST - New York (UTC-5)</option>
            <option value="America/Los_Angeles">PST - Los Angeles (UTC-8)</option>
            <option value="Europe/London">GMT - London (UTC+0)</option>
            <option value="Asia/Tokyo">JST - Tokyo (UTC+9)</option>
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
            <option value="de">German (de)</option>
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

        <div>
          <label className="text-slate-300 block mb-1">Date Format</label>
          <select
            value={form.date_format}
            onChange={(e) => setForm({ ...form, date_format: e.target.value })}
            className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white font-mono"
          >
            <option value="YYYY-MM-DD">YYYY-MM-DD (2026-08-07)</option>
            <option value="DD/MM/YYYY">DD/MM/YYYY (07/08/2026)</option>
            <option value="MM/DD/YYYY">MM/DD/YYYY (08/07/2026)</option>
          </select>
        </div>
      </div>

      <div className="flex justify-end pt-2">
        <button
          type="submit"
          disabled={saving}
          className="px-5 py-2.5 bg-teal-600 hover:bg-teal-500 text-white font-bold rounded-lg shadow-lg shadow-teal-900/30"
        >
          {saving ? "Saving Localization..." : "Save Localization"}
        </button>
      </div>
    </form>
  );
}
