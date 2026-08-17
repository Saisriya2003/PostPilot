import { Page } from "@/shared/types";
import { Btn, Input } from "@/shared/components/primitives";
import { Zap } from "lucide-react";

export function SignupPage({ navigate }: { navigate: (p: Page) => void }) {
  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F8F8F6] p-8" style={{ fontFamily: "Inter, sans-serif" }}>
      <div className="w-full max-w-[440px]">
        <div className="flex items-center gap-2.5 mb-8">
          <div className="w-8 h-8 rounded-lg bg-[#0F766E] flex items-center justify-center">
            <Zap className="w-4 h-4 text-white" />
          </div>
          <span className="font-semibold text-[#111827]">PostPilot</span>
        </div>
        <h1 className="text-2xl font-semibold text-[#111827] mb-1">Create your account</h1>
        <p className="text-sm text-[#6B7280] mb-8">14-day free trial · No credit card required</p>

        <form className="flex flex-col gap-4" onSubmit={e => { e.preventDefault(); navigate("onboarding"); }}>
          <div className="grid grid-cols-2 gap-3">
            <Input label="First name" placeholder="Sarah" />
            <Input label="Last name" placeholder="Chen" />
          </div>
          <Input label="Work email" type="email" placeholder="you@company.com" />
          <Input label="Company name" placeholder="Acme Corporation" />
          <Input label="Password" type="password" placeholder="Min. 8 characters" hint="Use 8+ characters with a mix of letters, numbers & symbols." />
          <Btn variant="primary" size="lg" type="submit" className="w-full justify-center mt-1">
            Create account
          </Btn>
        </form>
        <p className="text-center text-xs text-[#9CA3AF] mt-4">
          By signing up, you agree to our{" "}
          <span className="text-[#6B7280] underline cursor-pointer">Terms of Service</span> and{" "}
          <span className="text-[#6B7280] underline cursor-pointer">Privacy Policy</span>.
        </p>
        <p className="text-center text-sm text-[#6B7280] mt-4">
          Already have an account?{" "}
          <button onClick={() => navigate("login")} className="text-[#0F766E] font-medium hover:underline">Sign in</button>
        </p>
      </div>
    </div>
  );
}
