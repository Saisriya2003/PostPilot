import { useState } from "react";
import { Page } from "@/shared/types";
import { Btn, Input } from "@/shared/components/primitives";
import { ChevronLeft, Mail, Zap } from "lucide-react";

export function ForgotPasswordPage({ navigate }: { navigate: (p: Page) => void }) {
  const [sent, setSent] = useState(false);
  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F8F8F6] p-8" style={{ fontFamily: "Inter, sans-serif" }}>
      <div className="w-full max-w-[400px]">
        <div className="flex items-center gap-2.5 mb-8">
          <div className="w-8 h-8 rounded-lg bg-[#0F766E] flex items-center justify-center">
            <Zap className="w-4 h-4 text-white" />
          </div>
          <span className="font-semibold text-[#111827]">PostPilot</span>
        </div>
        {!sent ? (
          <>
            <h1 className="text-2xl font-semibold text-[#111827] mb-1">Reset your password</h1>
            <p className="text-sm text-[#6B7280] mb-8">We'll send a reset link to your email address.</p>
            <form className="flex flex-col gap-4" onSubmit={e => { e.preventDefault(); setSent(true); }}>
              <Input label="Work email" type="email" placeholder="you@company.com" />
              <Btn variant="primary" size="lg" type="submit" className="w-full justify-center">Send reset link</Btn>
            </form>
          </>
        ) : (
          <div className="text-center">
            <div className="w-14 h-14 rounded-full bg-[#ECFDF5] flex items-center justify-center mx-auto mb-4">
              <Mail className="w-7 h-7 text-[#0F766E]" />
            </div>
            <h1 className="text-xl font-semibold text-[#111827] mb-2">Check your email</h1>
            <p className="text-sm text-[#6B7280] mb-6">We sent a password reset link to <strong>you@company.com</strong></p>
            <Btn variant="secondary" className="w-full justify-center" onClick={() => setSent(false)}>Resend email</Btn>
          </div>
        )}
        <button onClick={() => navigate("login")} className="flex items-center gap-1.5 text-sm text-[#6B7280] hover:text-[#111827] mt-6 mx-auto">
          <ChevronLeft className="w-4 h-4" /> Back to sign in
        </button>
      </div>
    </div>
  );
}
