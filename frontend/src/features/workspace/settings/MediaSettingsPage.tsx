import React, { useState } from "react";

interface MediaSettingsPageProps {
  media: any;
  onSave: (data: any) => Promise<void>;
}

export function MediaSettingsPage({ media, onSave }: MediaSettingsPageProps) {
  const [form, setForm] = useState({
    max_upload_size_mb: media?.max_upload_size_mb || 100,
    image_compression: media?.image_compression ?? true,
    video_optimization: media?.video_optimization ?? true
  });
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setMsg("");
    try {
      await onSave(form);
      setMsg("✓ Media configuration updated successfully.");
    } catch (err: any) {
      setMsg(`❌ Error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-4 text-xs">
      <h4 className="font-bold text-white text-sm">Media Upload & Processing Configuration</h4>

      {msg && (
        <div className={`p-3 rounded-lg border text-xs font-medium ${
          msg.startsWith("✓") ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300" : "bg-red-500/10 border-red-500/30 text-red-300"
        }`}>
          {msg}
        </div>
      )}

      <div>
        <label className="text-slate-300 block mb-1">Maximum Single File Upload Size (MB)</label>
        <input
          type="number"
          value={form.max_upload_size_mb}
          onChange={(e) => setForm({ ...form, max_upload_size_mb: parseInt(e.target.value) || 100 })}
          className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white font-mono"
        />
      </div>

      <div className="space-y-2">
        <div className="flex items-center space-x-3">
          <input
            type="checkbox"
            id="image_comp"
            checked={form.image_compression}
            onChange={(e) => setForm({ ...form, image_compression: e.target.checked })}
            className="w-4 h-4 rounded bg-[#1E293B] border-slate-700 text-teal-500"
          />
          <label htmlFor="image_comp" className="text-slate-300">
            Auto-compress uploaded images for social platform requirements
          </label>
        </div>

        <div className="flex items-center space-x-3">
          <input
            type="checkbox"
            id="video_opt"
            checked={form.video_optimization}
            onChange={(e) => setForm({ ...form, video_optimization: e.target.checked })}
            className="w-4 h-4 rounded bg-[#1E293B] border-slate-700 text-teal-500"
          />
          <label htmlFor="video_opt" className="text-slate-300">
            Auto-transcode video uploads to H.264/AAC for multi-platform compatibility
          </label>
        </div>
      </div>

      <div className="flex justify-end pt-2">
        <button
          type="submit"
          disabled={saving}
          className="px-5 py-2.5 bg-teal-600 hover:bg-teal-500 text-white font-bold rounded-lg shadow-lg shadow-teal-900/30"
        >
          {saving ? "Saving Media Settings..." : "Save Media Settings"}
        </button>
      </div>
    </form>
  );
}
