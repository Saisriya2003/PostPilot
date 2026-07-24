import { useState } from "react";
import { Page } from "@/shared/types";
import { Btn, Input } from "@/shared/components/primitives";
import { Zap } from "lucide-react";

export function LoginPage({ navigate }: { navigate: (p: Page) => void }) {
  const [email, setEmail] = useState("sarah.chen@acme.com");
  const [password, setPassword] = useState("••••••••••");

  return (
    <div className="min-h-screen flex" style={{ fontFamily: "Inter, sans-serif" }}>
      {/* Left panel */}
      <div className="hidden lg:flex w-[480px] flex-shrink-0 bg-[#171717] flex-col justify-between p-12">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-[#0F766E] flex items-center justify-center">
            <Zap className="w-5 h-5 text-white" />
          </div>
          <span className="text-white font-semibold text-lg">PostPilot</span>
        </div>
        <div>
          <blockquote className="text-[#E5E7EB] text-xl font-light leading-relaxed mb-6">
            "PostPilot cut our social media workflow from 8 hours a week to under 90 minutes. The AI caption generation is exceptional."
          </blockquote>
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-[#0F766E] flex items-center justify-center text-white font-semibold text-sm">JK</div>
            <div>
              <p className="text-white text-sm font-medium">James Kim</p>
              <p className="text-[#6B7280] text-xs">Head of Marketing, TechCorp Global</p>
            </div>
          </div>
        </div>
        <div className="grid grid-cols-3 gap-4">
          {[["150K+", "Active users"], ["4.2M", "Posts published"], ["99.9%", "Uptime SLA"]].map(([val, lbl]) => (
            <div key={lbl}>
              <p className="text-white text-xl font-semibold">{val}</p>
              <p className="text-[#6B7280] text-xs mt-0.5">{lbl}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Right panel */}
      <div className="flex-1 flex items-center justify-center bg-[#F8F8F6] p-8">
        <div className="w-full max-w-[400px]">
          <div className="mb-8">
            <div className="flex items-center gap-2.5 mb-8 lg:hidden">
              <div className="w-8 h-8 rounded-lg bg-[#0F766E] flex items-center justify-center">
                <Zap className="w-4 h-4 text-white" />
              </div>
              <span className="font-semibold text-[#111827]">PostPilot</span>
            </div>
            <h1 className="text-2xl font-semibold text-[#111827] mb-1">Welcome back</h1>
            <p className="text-sm text-[#6B7280]">Sign in to your workspace</p>
          </div>

          <form className="flex flex-col gap-4" onSubmit={e => { e.preventDefault(); navigate("dashboard"); }}>
            <Input label="Work email" type="email" placeholder="you@company.com" value={email} onChange={setEmail} />
            <div className="flex flex-col gap-1.5">
              <div className="flex items-center justify-between">
                <label className="text-sm font-medium text-[#111827]">Password</label>
                <button type="button" onClick={() => navigate("forgot-password")} className="text-xs text-[#0F766E] hover:underline">
                  Forgot password?
                </button>
              </div>
              <input
                type="password"
                value={password}
                onChange={e => setPassword(e.target.value)}
                className="w-full bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm text-[#111827] focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all"
              />
            </div>
            <Btn variant="primary" size="lg" type="submit" className="w-full justify-center mt-1">
              Sign in
            </Btn>
          </form>

          <div className="flex items-center gap-3 my-5">
            <div className="flex-1 h-px bg-[#E7E5E4]" />
            <span className="text-xs text-[#9CA3AF]">or continue with</span>
            <div className="flex-1 h-px bg-[#E7E5E4]" />
          </div>

          <Btn variant="secondary" size="lg" className="w-full justify-center" onClick={() => navigate("2fa")}>
            <svg className="w-4 h-4" viewBox="0 0 24 24"><path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/><path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/><path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/><path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/></svg>
            Continue with Google
          </Btn>

          <p className="text-center text-sm text-[#6B7280] mt-6">
            Don&apos;t have an account?{" "}
            <button onClick={() => navigate("signup")} className="text-[#0F766E] font-medium hover:underline">
              Start free trial
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}
