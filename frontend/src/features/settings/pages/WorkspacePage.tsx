import { Page } from "@/shared/types";
import { Btn, Card, Input, SectionHeader } from "@/shared/components/primitives";
import { Download, Upload, X } from "lucide-react";

export function WorkspacePage({ navigate }: { navigate: (p: Page) => void }) {
  return (
    <div>
      <SectionHeader title="Workspace" description="Manage your organization settings and brand assets" />
      <div className="grid grid-cols-3 gap-6">
        <div className="col-span-2 flex flex-col gap-5">
          <Card className="p-6">
            <h3 className="font-semibold text-[#111827] mb-4">Organization</h3>
            <div className="flex flex-col gap-4">
              <div className="flex items-center gap-4 pb-4 border-b border-[#F3F4F6]">
                <div className="w-16 h-16 rounded-2xl bg-[#ECFDF5] border border-emerald-100 flex items-center justify-center">
                  <span className="text-2xl font-bold text-[#0F766E]">AC</span>
                </div>
                <div>
                  <p className="font-medium text-[#111827]">Acme Corporation</p>
                  <p className="text-sm text-[#6B7280]">acme-corp.postpilot.io</p>
                  <Btn variant="ghost" size="sm" className="mt-1 pl-0">Change logo</Btn>
                </div>
              </div>
              <Input label="Workspace name" value="Acme Corporation" />
              <Input label="Website" value="https://acme.com" />
              <div className="flex flex-col gap-1.5">
                <label className="text-sm font-medium text-[#111827]">Industry</label>
                <select className="bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm focus:outline-none">
                  <option selected>Technology & Software</option>
                </select>
              </div>
              <div className="flex flex-col gap-1.5">
                <label className="text-sm font-medium text-[#111827]">Default timezone</label>
                <select className="bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm focus:outline-none">
                  <option selected>UTC-8 — Pacific Time</option>
                </select>
              </div>
              <Btn variant="primary" className="w-fit">Save changes</Btn>
            </div>
          </Card>

          <Card className="p-6">
            <h3 className="font-semibold text-[#111827] mb-4">Brand Voice</h3>
            <div className="flex flex-col gap-4">
              <div className="flex flex-col gap-1.5">
                <label className="text-sm font-medium text-[#111827]">Brand description</label>
                <textarea rows={3} defaultValue="Acme Corporation is an enterprise software company focused on productivity and collaboration. We are professional, innovative, and customer-centric." className="w-full bg-white border border-[#E7E5E4] rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all resize-none" />
              </div>
              <div className="flex flex-col gap-1.5">
                <label className="text-sm font-medium text-[#111827]">Tone keywords</label>
                <div className="flex gap-2 flex-wrap p-3 border border-[#E7E5E4] rounded-xl min-h-[56px]">
                  {["professional", "innovative", "trustworthy", "data-driven", "human"].map(t => (
                    <span key={t} className="flex items-center gap-1 bg-[#F1F0EE] text-[#6B7280] text-xs px-2.5 py-1 rounded-lg">
                      {t} <button className="hover:text-red-500"><X className="w-2.5 h-2.5" /></button>
                    </span>
                  ))}
                </div>
              </div>
              <div className="flex flex-col gap-1.5">
                <label className="text-sm font-medium text-[#111827]">Default hashtags</label>
                <input defaultValue="#AcmeCorp #Enterprise #Innovation #B2B" className="w-full bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all" />
              </div>
              <Btn variant="primary" className="w-fit">Save brand voice</Btn>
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
                    AC
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-[#111827]">{a.label}</p>
                    <p className="text-xs text-[#9CA3AF]">{a.size} · PNG</p>
                  </div>
                  <button className="text-[#9CA3AF] hover:text-[#111827]"><Download className="w-4 h-4" /></button>
                </div>
              ))}
              <Btn variant="secondary" size="sm" className="w-full justify-center mt-1"><Upload className="w-3.5 h-3.5" /> Upload asset</Btn>
            </div>
          </Card>

          <Card className="p-5">
            <h3 className="font-semibold text-[#111827] mb-3">Usage</h3>
            {[
              { label: "Posts this month", used: 47, total: 100 },
              { label: "Storage used", used: 272, total: 1024, unit: "MB" },
              { label: "AI credits", used: 184, total: 500 },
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
  );
}

// ─── Settings ─────────────────────────────────────────────────────────────────
