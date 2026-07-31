import { useState } from "react";
import { Page } from "@/shared/types";
import { Btn, Input } from "@/shared/components/primitives";
import { Zap } from "lucide-react";
import { useAuth } from "../AuthContext";

export function SignupPage({ navigate }: { navigate: (p: Page) => void }) {
  const { signup } = useAuth();
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const mail = email.trim().toLowerCase();
    if (!mail.endsWith("@gmail.com") && !mail.endsWith("@googlemail.com")) {
      setError("Only Gmail addresses (@gmail.com) can create an account");
      return;
    }
    setLoading(true);
    try {
      await signup({
        email: mail,
        password,
        first_name: firstName.trim(),
        last_name: lastName.trim(),
      });
      navigate("dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Signup failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="min-h-screen flex items-center justify-center bg-[#F8F8F6] p-8"
      style={{ fontFamily: "Inter, sans-serif" }}
    >
      <div className="w-full max-w-[440px]">
        <div className="flex items-center gap-2.5 mb-8">
          <div className="w-8 h-8 rounded-lg bg-[#0F766E] flex items-center justify-center">
            <Zap className="w-4 h-4 text-white" />
          </div>
          <span className="font-semibold text-[#111827]">PostPilot</span>
        </div>
        <h1 className="text-2xl font-semibold text-[#111827] mb-8">Create your account</h1>

        {error && (
          <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
            {error}
          </div>
        )}

        <form className="flex flex-col gap-4" onSubmit={handleSubmit}>
          <div className="grid grid-cols-2 gap-3">
            <Input label="First name" placeholder="Sarah" value={firstName} onChange={setFirstName} />
            <Input label="Last name" placeholder="Chen" value={lastName} onChange={setLastName} />
          </div>
          <Input
            label="Gmail"
            type="email"
            placeholder="you@gmail.com"
            value={email}
            onChange={setEmail}
            hint="Only @gmail.com addresses are allowed"
          />
          <Input
            label="Password"
            type="password"
            placeholder="Min. 8 characters"
            value={password}
            onChange={setPassword}
            hint="Use 8+ characters with at least one uppercase letter and one number."
          />
          <Btn
            variant="primary"
            size="lg"
            type="submit"
            className="w-full justify-center mt-1"
            disabled={loading}
          >
            {loading ? "Creating account…" : "Create account"}
          </Btn>
        </form>
        <p className="text-center text-xs text-[#9CA3AF] mt-4">
          By signing up, you agree to our{" "}
          <span className="text-[#6B7280] underline cursor-pointer">Terms of Service</span> and{" "}
          <span className="text-[#6B7280] underline cursor-pointer">Privacy Policy</span>.
        </p>
        <p className="text-center text-sm text-[#6B7280] mt-4">
          Already have an account?{" "}
          <button onClick={() => navigate("login")} className="text-[#0F766E] font-medium hover:underline">
            Sign in
          </button>
        </p>
      </div>
    </div>
  );
}
