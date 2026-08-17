import React, { useState } from "react";

interface OrganizationBrandingPageProps {
  branding: any;
  onSave: (data: any) => Promise<void>;
}

export function OrganizationBrandingPage({ branding, onSave }: OrganizationBrandingPageProps) {
  const [logoUrl, setLogoUrl] = useState(branding?.logo_url || "");
  const [brandName, setBrandName] = useState(branding?.brand_name || "");
  const [colors, setColors] = useState({
    primary: branding?.colors?.primary || "#2563EB",
    secondary: branding?.colors?.secondary || "#0F172A",
    accent: branding?.colors?.accent || "#14B8A6",
    success: branding?.colors?.success || "#16A34A",
    warning: branding?.colors?.warning || "#F59E0B",
    danger: branding?.colors?.danger || "#DC2626",
    background: branding?.colors?.background || "#FFFFFF",
    surface: branding?.colors?.surface || "#F8FAFC",
    text: branding?.colors?.text || "#0F172A"
  });
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setMsg("");
    try {
      await onSave({
        logo_url: logoUrl,
        brand_name: brandName,
        theme: "custom",
        colors
      });
      setMsg("✓ Branding and Theme Tokens updated successfully.");
    } catch (err: any) {
      setMsg(`❌ Error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6 text-xs">
      {msg && (
        <div className={`p-3 rounded-lg border text-xs font-medium ${
          msg.startsWith("✓") ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300" : "bg-red-500/10 border-red-500/30 text-red-300"
        }`}>
          {msg}
        </div>
      )}

      {/* Brand Profile */}
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-4">
        <h4 className="font-bold text-white text-sm">Brand Identity & Assets</h4>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="text-slate-300 block mb-1">Brand Name</label>
            <input
              type="text"
              value={brandName}
              onChange={(e) => setBrandName(e.target.value)}
              className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white"
            />
          </div>
          <div>
            <label className="text-slate-300 block mb-1">Company Logo URL</label>
            <input
              type="text"
              value={logoUrl}
              onChange={(e) => setLogoUrl(e.target.value)}
              placeholder="https://acme.com/logo.png"
              className="w-full bg-[#1E293B] border border-slate-700 rounded-lg p-2.5 text-white font-mono"
            />
          </div>
        </div>
      </div>

      {/* Theme Tokens Palette */}
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-4">
        <h4 className="font-bold text-white text-sm">Theme Tokens Palette</h4>
        <div className="grid grid-cols-3 md:grid-cols-3 gap-3">
          {Object.entries(colors).map(([key, val]) => (
            <div key={key} className="p-3 bg-[#1E293B] border border-slate-700/60 rounded-lg space-y-1">
              <span className="text-[10px] uppercase font-bold text-slate-400 block capitalize">{key}</span>
              <div className="flex items-center space-x-2">
                <input
                  type="color"
                  value={val}
                  onChange={(e) => setColors({ ...colors, [key]: e.target.value })}
                  className="w-7 h-7 bg-transparent border-0 rounded cursor-pointer"
                />
                <input
                  type="text"
                  value={val}
                  onChange={(e) => setColors({ ...colors, [key]: e.target.value })}
                  className="w-full bg-[#0F172A] border border-slate-800 rounded p-1 text-[11px] font-mono text-white"
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Live Preview Card */}
      <div className="bg-[#0F172A] border border-slate-800 rounded-xl p-5 space-y-3">
        <h4 className="font-bold text-white text-xs">Live Theme Preview</h4>
        <div
          style={{ backgroundColor: colors.surface, color: colors.text, borderColor: colors.primary }}
          className="p-4 rounded-xl border space-y-2 shadow-lg"
        >
          <div className="flex justify-between items-center">
            <span className="font-bold text-sm" style={{ color: colors.primary }}>
              {brandName || "Brand Name Preview"}
            </span>
            <button
              type="button"
              style={{ backgroundColor: colors.accent, color: "#FFF" }}
              className="px-3 py-1 text-xs font-bold rounded-lg"
            >
              Action Button
            </button>
          </div>
          <p className="text-xs">
            This card previews live UI rendering using your custom organization theme tokens.
          </p>
        </div>
      </div>

      <div className="flex justify-end">
        <button
          type="submit"
          disabled={saving}
          className="px-5 py-2.5 bg-teal-600 hover:bg-teal-500 text-white font-bold rounded-lg shadow-lg shadow-teal-900/30 transition-colors"
        >
          {saving ? "Saving Branding..." : "Save Branding & Theme"}
        </button>
      </div>
    </form>
  );
}
