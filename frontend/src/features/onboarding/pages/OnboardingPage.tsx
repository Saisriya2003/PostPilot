import { useState } from "react";
import { Page } from "@/shared/types";
import { Btn, Card, Input, PlatformLogo } from "@/shared/components/primitives";
import { ArrowRight, Check, CheckCircle, ChevronLeft, PlusCircle, Star, Zap } from "lucide-react";

export function OnboardingPage({ navigate }: { navigate: (p: Page) => void }) {
  const [step, setStep] = useState(0);
  const steps = [
    "Welcome",
    "Workspace",
    "Organization",
    "Invite Members",
    "Connect Accounts",
    "Complete Setup",
  ];

  const next = () => step < steps.length - 1 ? setStep(s => s + 1) : navigate("dashboard");
  const back = () => setStep(s => s - 1);

  return (
    <div className="min-h-screen flex bg-[#F8F8F6]" style={{ fontFamily: "Inter, sans-serif" }}>
      {/* Progress sidebar */}
      <div className="w-[280px] bg-white border-r border-[#E7E5E4] flex flex-col p-8">
        <div className="flex items-center gap-2.5 mb-10">
          <div className="w-8 h-8 rounded-lg bg-[#0F766E] flex items-center justify-center">
            <Zap className="w-4 h-4 text-white" />
          </div>
          <span className="font-semibold text-[#111827]">PostPilot</span>
        </div>
        <div className="flex flex-col gap-2">
          {steps.map((s, i) => (
            <div key={s} className="flex items-center gap-3">
              <div className={`w-6 h-6 rounded-full flex items-center justify-center flex-shrink-0 text-xs font-semibold transition-all ${
                i < step ? "bg-[#0F766E] text-white" : i === step ? "bg-[#0F766E] text-white ring-4 ring-[#0F766E]/20" : "bg-[#F1F0EE] text-[#9CA3AF]"
              }`}>
                {i < step ? <Check className="w-3.5 h-3.5" /> : i + 1}
              </div>
              <span className={`text-sm font-medium ${i === step ? "text-[#111827]" : i < step ? "text-[#6B7280]" : "text-[#9CA3AF]"}`}>{s}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 flex items-center justify-center p-12">
        <div className="w-full max-w-[500px]">
          {step === 0 && (
            <div className="text-center">
              <div className="w-16 h-16 rounded-2xl bg-[#ECFDF5] flex items-center justify-center mx-auto mb-6">
                <Star className="w-8 h-8 text-[#0F766E]" />
              </div>
              <h1 className="text-3xl font-semibold text-[#111827] mb-3">Welcome to PostPilot</h1>
              <p className="text-[#6B7280] mb-8">Let's set up your workspace in a few quick steps. This usually takes less than 3 minutes.</p>
              <Btn variant="primary" size="lg" onClick={next} className="mx-auto">Get started <ArrowRight className="w-4 h-4" /></Btn>
            </div>
          )}
          {step === 1 && (
            <div>
              <h1 className="text-2xl font-semibold text-[#111827] mb-1">Create your workspace</h1>
              <p className="text-sm text-[#6B7280] mb-8">Your workspace is where your team collaborates on content.</p>
              <div className="flex flex-col gap-4">
                <Input label="Workspace name" placeholder="Acme Corp Marketing" />
                <Input label="Workspace URL" placeholder="acme-corp" hint="postpilot.io/w/acme-corp" />
                <div className="flex flex-col gap-1.5">
                  <label className="text-sm font-medium text-[#111827]">Industry</label>
                  <select className="w-full bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm text-[#111827] focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E]">
                    <option>Technology & Software</option>
                    <option>E-Commerce & Retail</option>
                    <option>Healthcare</option>
                    <option>Finance</option>
                    <option>Media & Entertainment</option>
                    <option>Other</option>
                  </select>
                </div>
              </div>
            </div>
          )}
          {step === 2 && (
            <div>
              <h1 className="text-2xl font-semibold text-[#111827] mb-1">Organization setup</h1>
              <p className="text-sm text-[#6B7280] mb-8">Tell us about your organization to personalize your experience.</p>
              <div className="flex flex-col gap-4">
                <Input label="Company website" placeholder="https://acme.com" />
                <div className="flex flex-col gap-1.5">
                  <label className="text-sm font-medium text-[#111827]">Team size</label>
                  <select className="w-full bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm text-[#111827] focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E]">
                    <option>Just me</option>
                    <option>2–10 people</option>
                    <option>11–50 people</option>
                    <option>51–200 people</option>
                    <option>200+ people</option>
                  </select>
                </div>
                <div className="flex flex-col gap-1.5">
                  <label className="text-sm font-medium text-[#111827]">Primary goal</label>
                  <div className="grid grid-cols-2 gap-2">
                    {["Brand awareness", "Lead generation", "Customer engagement", "Product promotion"].map(g => (
                      <button key={g} className="border border-[#E7E5E4] rounded-lg p-3 text-sm text-left text-[#6B7280] hover:border-[#0F766E] hover:text-[#0F766E] hover:bg-[#ECFDF5] transition-all">
                        {g}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}
          {step === 3 && (
            <div>
              <h1 className="text-2xl font-semibold text-[#111827] mb-1">Invite your team</h1>
              <p className="text-sm text-[#6B7280] mb-8">Collaborate with your teammates. You can always invite more people later.</p>
              <div className="flex flex-col gap-3">
                {[0, 1, 2].map(i => (
                  <div key={i} className="flex gap-2">
                    <input placeholder="colleague@company.com" className="flex-1 bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all" />
                    <select className="bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm focus:outline-none">
                      <option>Editor</option>
                      <option>Viewer</option>
                      <option>Admin</option>
                    </select>
                  </div>
                ))}
                <button className="flex items-center gap-2 text-sm text-[#0F766E] hover:underline">
                  <PlusCircle className="w-4 h-4" /> Add another
                </button>
              </div>
            </div>
          )}
          {step === 4 && (
            <div>
              <h1 className="text-2xl font-semibold text-[#111827] mb-1">Connect social accounts</h1>
              <p className="text-sm text-[#6B7280] mb-8">Connect at least one account to start scheduling posts.</p>
              <div className="flex flex-col gap-3">
                {[
                  { platform: "Instagram", desc: "Connect your Instagram Business account" },
                  { platform: "Facebook", desc: "Connect your Facebook Page" },
                  { platform: "LinkedIn", desc: "Connect your LinkedIn Company Page" },
                  { platform: "YouTube", desc: "Connect your YouTube Channel" },
                ].map(acc => (
                  <button key={acc.platform} className="flex items-center gap-4 p-4 bg-white border border-[#E7E5E4] rounded-xl hover:border-[#0F766E]/40 hover:shadow-sm transition-all text-left">
                    <PlatformLogo platform={acc.platform} size={40} rounded="lg" />
                    <div className="flex-1">
                      <p className="text-sm font-medium text-[#111827]">{acc.platform}</p>
                      <p className="text-xs text-[#6B7280]">{acc.desc}</p>
                    </div>
                    <ArrowRight className="w-4 h-4 text-[#9CA3AF]" />
                  </button>
                ))}
              </div>
            </div>
          )}
          {step === 5 && (
            <div className="text-center">
              <div className="w-16 h-16 rounded-full bg-[#ECFDF5] flex items-center justify-center mx-auto mb-6">
                <CheckCircle className="w-9 h-9 text-[#0F766E]" />
              </div>
              <h1 className="text-3xl font-semibold text-[#111827] mb-3">You&apos;re all set!</h1>
              <p className="text-[#6B7280] mb-8">Your workspace is ready. Start creating and scheduling posts right away.</p>
              <div className="grid grid-cols-3 gap-3 mb-8">
                {[["1", "Social account connected"], ["5", "Team members invited"], ["∞", "Posts to schedule"]].map(([n, l]) => (
                  <Card key={l} className="p-4 text-center">
                    <p className="text-2xl font-semibold text-[#0F766E]">{n}</p>
                    <p className="text-xs text-[#6B7280] mt-1">{l}</p>
                  </Card>
                ))}
              </div>
              <Btn variant="primary" size="lg" onClick={next} className="mx-auto">
                Go to dashboard <ArrowRight className="w-4 h-4" />
              </Btn>
            </div>
          )}

          {step > 0 && step < steps.length - 1 && (
            <div className="flex items-center justify-between mt-8 pt-6 border-t border-[#E7E5E4]">
              <Btn variant="ghost" onClick={back}><ChevronLeft className="w-4 h-4" /> Back</Btn>
              <Btn variant="primary" onClick={next}>
                {step === steps.length - 2 ? "Complete setup" : "Continue"} <ArrowRight className="w-4 h-4" />
              </Btn>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
