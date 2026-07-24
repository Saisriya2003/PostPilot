import { useState } from "react";
import { Page } from "@/shared/types";
import { Btn } from "@/shared/components/primitives";
import { ChevronLeft, Key, Zap } from "lucide-react";

export function TwoFAPage({ navigate }: { navigate: (p: Page) => void }) {
  const [code, setCode] = useState("");
  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F8F8F6] p-8" style={{ fontFamily: "Inter, sans-serif" }}>
      <div className="w-full max-w-[400px] text-center">
        <div className="flex items-center gap-2.5 mb-8 justify-center">
          <div className="w-8 h-8 rounded-lg bg-[#0F766E] flex items-center justify-center">
            <Zap className="w-4 h-4 text-white" />
          </div>
          <span className="font-semibold text-[#111827]">PostPilot</span>
        </div>
        <div className="w-14 h-14 rounded-full bg-[#ECFDF5] flex items-center justify-center mx-auto mb-4">
          <Key className="w-7 h-7 text-[#0F766E]" />
        </div>
        <h1 className="text-2xl font-semibold text-[#111827] mb-1">Two-factor authentication</h1>
        <p className="text-sm text-[#6B7280] mb-8">Enter the 6-digit code from your authenticator app.</p>
        <form className="flex flex-col gap-4" onSubmit={e => { e.preventDefault(); navigate("dashboard"); }}>
          <input
            type="text"
            maxLength={6}
            placeholder="000000"
            value={code}
            onChange={e => setCode(e.target.value)}
            className="w-full text-center text-2xl font-mono tracking-[0.5em] bg-white border border-[#E7E5E4] rounded-xl px-4 py-4 focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all"
          />
          <Btn variant="primary" size="lg" type="submit" className="w-full justify-center" disabled={code.length < 6}>
            Verify code
          </Btn>
        </form>
        <p className="text-sm text-[#6B7280] mt-4">
          Lost access?{" "}
          <span className="text-[#0F766E] cursor-pointer hover:underline">Use a recovery code</span>
        </p>
        <button onClick={() => navigate("login")} className="flex items-center gap-1.5 text-sm text-[#6B7280] hover:text-[#111827] mt-4 mx-auto">
          <ChevronLeft className="w-4 h-4" /> Back to sign in
        </button>
      </div>
    </div>
  );
}
