import { useState } from "react";
import { Page } from "@/shared/types";
import { Btn, Input } from "@/shared/components/primitives";
import { Zap } from "lucide-react";
import { useAuth } from "../AuthContext";

export function LoginPage({ navigate }: { navigate: (p: Page) => void }) {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const mail = email.trim().toLowerCase();
    if (!mail.endsWith("@gmail.com") && !mail.endsWith("@googlemail.com")) {
      setError("Only Gmail addresses (@gmail.com) can sign in");
      return;
    }
    setLoading(true);
    try {
      await login(mail, password);
      navigate("dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex" style={{ fontFamily: "Inter, sans-serif" }}>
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

      <div className="flex-1 flex items-center justify-center bg-[#F8F8F6] p-8">
        <div className="w-full max-w-[400px]">
          <div className="mb-8">
            <div className="flex items-center gap-2.5 mb-8 lg:hidden">
              <div className="w-8 h-8 rounded-lg bg-[#0F766E] flex items-center justify-center">
                <Zap className="w-4 h-4 text-white" />
              </div>
              <span className="font-semibold text-[#111827]">PostPilot</span>
            </div>
            <h1 className="text-2xl font-semibold text-[#111827] mb-1">Welcome</h1>
          </div>

          {error && (
            <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
              {error}
            </div>
          )}

          <form className="flex flex-col gap-4" onSubmit={handleSubmit}>
            <Input
              label="Gmail"
              type="email"
              placeholder="you@gmail.com"
              value={email}
              onChange={setEmail}
            />
            <div className="flex flex-col gap-1.5">
              <div className="flex items-center justify-between">
                <label className="text-sm font-medium text-[#111827]">Password</label>
                <button
                  type="button"
                  onClick={() => navigate("forgot-password")}
                  className="text-xs text-[#0F766E] hover:underline"
                >
                  Forgot password?
                </button>
              </div>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                autoComplete="current-password"
                className="w-full bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm text-[#111827] focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all"
              />
            </div>
            <Btn
              variant="primary"
              size="lg"
              type="submit"
              className="w-full justify-center mt-1"
              disabled={loading}
            >
              {loading ? "Signing in…" : "Sign in"}
            </Btn>
          </form>

          <p className="text-center text-xs text-[#9CA3AF] mt-4">
            Use a Gmail address (<span className="text-[#6B7280]">@gmail.com</span>) only
          </p>

          <p className="text-center text-sm text-[#6B7280] mt-6">
            Don&apos;t have an account?{" "}
            <button onClick={() => navigate("signup")} className="text-[#0F766E] font-medium hover:underline">
              Create account
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}
