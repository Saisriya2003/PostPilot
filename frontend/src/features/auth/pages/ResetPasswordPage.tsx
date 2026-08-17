import { useState } from "react";
import { Page } from "@/shared/types";
import { Btn, Input } from "@/shared/components/primitives";
import { KeyRound, CheckCircle, AlertCircle, ShieldCheck } from "lucide-react";
import { apiClient } from "@/shared/utils/apiClient";
import { resolveHomeRoute } from "../utils/authNavigation";

export function ResetPasswordPage({ navigate }: { navigate: (p: Page) => void }) {
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  // Password strength calculator
  const getPasswordStrength = (pass: string) => {
    let score = 0;
    if (pass.length >= 8) score++;
    if (/[A-Z]/.test(pass)) score++;
    if (/[0-9]/.test(pass)) score++;
    if (/[^A-Za-z0-9]/.test(pass)) score++;
    return score;
  };

  const strength = getPasswordStrength(newPassword);

  const getStrengthLabel = (score: number) => {
    if (score <= 1) return { label: "Weak", color: "bg-red-500", text: "text-red-600" };
    if (score === 2) return { label: "Fair", color: "bg-yellow-500", text: "text-yellow-600" };
    if (score === 3) return { label: "Good", color: "bg-blue-500", text: "text-blue-600" };
    return { label: "Strong", color: "bg-emerald-500", text: "text-emerald-600" };
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (newPassword !== confirmPassword) {
      setError("New passwords do not match.");
      return;
    }

    if (newPassword.length < 8) {
      setError("New password must be at least 8 characters long.");
      return;
    }

    setLoading(true);

    try {
      await apiClient("/api/v1/auth/change-password", {
        method: "POST",
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });

      setSuccess(true);

      // Fetch fresh profile from /auth/me to get updated must_change_password flag
      const updatedUser = await apiClient("/api/v1/auth/me");
      const nextRoute = resolveHomeRoute(updatedUser);

      setTimeout(() => {
        navigate(nextRoute);
      }, 1200);
    } catch (err: any) {
      setError(err.message || "Failed to update password. Please check your current password.");
    } finally {
      setLoading(false);
    }
  };

  const strengthInfo = getStrengthLabel(strength);

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F8F8F6] p-6" style={{ fontFamily: "Inter, sans-serif" }}>
      <div className="w-full max-w-[440px] bg-white border border-[#E7E5E4] rounded-2xl p-8 shadow-sm">
        <div className="flex items-center justify-center w-12 h-12 rounded-xl bg-[#0F766E]/10 text-[#0F766E] mb-6 mx-auto">
          <KeyRound className="w-6 h-6" />
        </div>

        <h1 className="text-2xl font-semibold text-[#111827] text-center mb-1">Set New Password</h1>
        <p className="text-sm text-[#6B7280] text-center mb-6">
          Your account requires a password update before proceeding to your workspace.
        </p>

        {error && (
          <div className="mb-6 p-3 bg-red-50 border border-red-200 rounded-lg flex items-center gap-2 text-sm text-red-700">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {success && (
          <div className="mb-6 p-3 bg-emerald-50 border border-emerald-200 rounded-lg flex items-center gap-2 text-sm text-emerald-700">
            <CheckCircle className="w-4 h-4 flex-shrink-0" />
            <span>Password updated successfully! Redirecting...</span>
          </div>
        )}

        <form className="flex flex-col gap-4" onSubmit={handleSubmit}>
          <div>
            <label className="block text-sm font-medium text-[#111827] mb-1.5">Current Password</label>
            <input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="w-full bg-white border border-[#E7E5E4] rounded-lg px-3.5 py-2.5 text-sm text-[#111827] focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all"
              placeholder="Enter current temporary password"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-[#111827] mb-1.5">New Password</label>
            <input
              type="password"
              required
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full bg-white border border-[#E7E5E4] rounded-lg px-3.5 py-2.5 text-sm text-[#111827] focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all"
              placeholder="Min. 8 characters"
            />

            {/* Password Strength Indicator */}
            {newPassword && (
              <div className="mt-2.5">
                <div className="flex items-center justify-between text-xs mb-1">
                  <span className="text-[#6B7280]">Password Strength:</span>
                  <span className={`font-semibold ${strengthInfo.text}`}>{strengthInfo.label}</span>
                </div>
                <div className="grid grid-cols-4 gap-1.5 h-1.5">
                  {[1, 2, 3, 4].map((step) => (
                    <div
                      key={step}
                      className={`h-full rounded-full transition-all duration-300 ${
                        step <= strength ? strengthInfo.color : "bg-[#E7E5E4]"
                      }`}
                    />
                  ))}
                </div>
              </div>
            )}
          </div>

          <div>
            <label className="block text-sm font-medium text-[#111827] mb-1.5">Confirm New Password</label>
            <input
              type="password"
              required
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className="w-full bg-white border border-[#E7E5E4] rounded-lg px-3.5 py-2.5 text-sm text-[#111827] focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all"
              placeholder="Re-enter new password"
            />
          </div>

          <div className="pt-2">
            <Btn variant="primary" size="lg" type="submit" className="w-full justify-center" disabled={loading || success}>
              <ShieldCheck className="w-4 h-4 mr-2" />
              {loading ? "Updating Password..." : "Update Password & Continue"}
            </Btn>
          </div>
        </form>
      </div>
    </div>
  );
}
