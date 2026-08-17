import { useEffect, useState } from "react";
import { Page } from "@/shared/types";
import { apiClient } from "@/shared/utils/apiClient";
import { resolveHomeRoute, UserProfile } from "../utils/authNavigation";

interface PostLoginRouterProps {
  navigate: (p: Page) => void;
  onUserLoaded?: (user: UserProfile) => void;
}

export function PostLoginRouter({ navigate, onUserLoaded }: PostLoginRouterProps) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let isMounted = true;

    async function routePostLogin() {
      try {
        const user: UserProfile = await apiClient("/api/v1/auth/me");
        if (isMounted) {
          if (onUserLoaded) {
            onUserLoaded(user);
          }
          const targetRoute = resolveHomeRoute(user);
          navigate(targetRoute);
        }
      } catch (err: any) {
        if (isMounted) {
          setError("Failed to resolve user session.");
          navigate("login");
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    }

    routePostLogin();

    return () => {
      isMounted = false;
    };
  }, [navigate, onUserLoaded]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F8F8F6]">
        <div className="flex flex-col items-center gap-3">
          <div className="w-8 h-8 border-3 border-[#0F766E]/20 border-t-[#0F766E] rounded-full animate-spin" />
          <p className="text-sm font-medium text-[#6B7280]">Authenticating workspace...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F8F8F6]">
        <p className="text-sm text-red-600">{error}</p>
      </div>
    );
  }

  return null;
}
