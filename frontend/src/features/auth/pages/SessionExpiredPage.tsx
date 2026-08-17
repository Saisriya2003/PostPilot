import { Page } from "@/shared/types";
import { LogOut, ArrowRight } from "lucide-react";
import { Btn } from "@/shared/components/primitives";
import { clearTokens } from "@/shared/utils/apiClient";

export function SessionExpiredPage({ navigate }: { navigate: (p: Page) => void }) {
  const handleReLogin = () => {
    clearTokens();
    navigate("login");
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F8F8F6] p-6" style={{ fontFamily: "Inter, sans-serif" }}>
      <div className="w-full max-w-[420px] bg-white border border-[#E7E5E4] rounded-2xl p-8 shadow-sm text-center">
        <div className="flex items-center justify-center w-12 h-12 rounded-xl bg-amber-50 text-amber-600 mb-6 mx-auto">
          <LogOut className="w-6 h-6" />
        </div>
        <h1 className="text-2xl font-semibold text-[#111827] mb-2">Session Expired</h1>
        <p className="text-sm text-[#6B7280] mb-6 leading-relaxed">
          Your security session has expired or been revoked. Please sign in again to continue accessing your workspace.
        </p>
        <Btn variant="primary" size="lg" className="w-full justify-center" onClick={handleReLogin}>
          Sign In Again
          <ArrowRight className="w-4 h-4 ml-2" />
        </Btn>
      </div>
    </div>
  );
}
