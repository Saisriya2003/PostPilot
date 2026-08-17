import { Page } from "@/shared/types";
import { Mail, ArrowLeft } from "lucide-react";
import { Btn } from "@/shared/components/primitives";

export function VerifyEmailPage({ navigate }: { navigate: (p: Page) => void }) {
  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F8F8F6] p-6" style={{ fontFamily: "Inter, sans-serif" }}>
      <div className="w-full max-w-[420px] bg-white border border-[#E7E5E4] rounded-2xl p-8 shadow-sm text-center">
        <div className="flex items-center justify-center w-12 h-12 rounded-xl bg-[#0F766E]/10 text-[#0F766E] mb-6 mx-auto">
          <Mail className="w-6 h-6" />
        </div>
        <h1 className="text-2xl font-semibold text-[#111827] mb-2">Check Your Inbox</h1>
        <p className="text-sm text-[#6B7280] mb-6 leading-relaxed">
          We sent a verification link to your email address. Please click the link in your email to activate your PostPilot workspace account.
        </p>
        <Btn variant="primary" size="lg" className="w-full justify-center" onClick={() => navigate("login")}>
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Login
        </Btn>
      </div>
    </div>
  );
}
