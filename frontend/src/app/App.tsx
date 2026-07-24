import { useState, useEffect } from "react";
import { Page } from "@/shared/types";
import { AppLayout } from "@/shared/components/layout/AppLayout";

// Import Auth pages
import { LoginPage, SignupPage, ForgotPasswordPage, TwoFAPage } from "@/features/auth";

// Import Onboarding
import { OnboardingPage } from "@/features/onboarding";

// Import Dashboard
import { DashboardPage } from "@/features/dashboard";

// Import Posts pages
import { CreatePostPage, ContentCalendarPage, PublishingQueuePage } from "@/features/posts";

// Import Analytics
import { AnalyticsPage } from "@/features/analytics";

// Import Team pages
import { ConnectedAccountsPage, NotificationsPage, TeamPage } from "@/features/team";

// Import Settings pages
import { WorkspacePage, SettingsPage, AdminPage } from "@/features/settings";

// Import OAuth pages
import { OAuthSuccessPage } from "@/pages/OAuthSuccess";
import { OAuthErrorPage } from "@/pages/OAuthError";

export default function App() {
  const [page, setPage] = useState<Page>("login");
  const navigate = (p: Page) => setPage(p);

  // Check URL for OAuth callbacks
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (window.location.pathname === "/oauth-success") {
      setPage("oauth-success" as Page);
    } else if (window.location.pathname === "/oauth-error") {
      setPage("oauth-error" as Page);
    }
  }, []);

  const AUTH_PAGES: Page[] = [
    "login",
    "signup",
    "forgot-password",
    "verify-email",
    "reset-password",
    "2fa",
    "session-expired",
  ];

  const isAuth = AUTH_PAGES.includes(page);
  const isOnboarding = page === "onboarding";
  const isOAuthCallback = page === "oauth-success" || page === "oauth-error";

  // Handle OAuth callback pages
  if (isOAuthCallback) {
    return page === "oauth-success" ? <OAuthSuccessPage /> : <OAuthErrorPage />;
  }

  if (isAuth) {
    return (
      <>
        {page === "login" && <LoginPage navigate={navigate} />}
        {page === "signup" && <SignupPage navigate={navigate} />}
        {page === "forgot-password" && <ForgotPasswordPage navigate={navigate} />}
        {page === "2fa" && <TwoFAPage navigate={navigate} />}
        {(page === "verify-email" || page === "reset-password" || page === "session-expired") && (
          <div className="min-h-screen flex items-center justify-center bg-[#F8F8F6]">
            <div className="text-center">
              <h1 className="text-2xl font-semibold text-[#111827] mb-4">Page Under Development</h1>
              <p className="text-sm text-[#6B7280] mb-6">This page is coming soon.</p>
              <button
                onClick={() => navigate("login")}
                className="px-4 py-2 bg-[#0F766E] text-white rounded-lg hover:bg-[#0D6960]"
              >
                Back to Login
              </button>
            </div>
          </div>
        )}
      </>
    );
  }

  if (isOnboarding) {
    return <OnboardingPage navigate={navigate} />;
  }

  const PAGE_TITLES: Record<string, string> = {
    dashboard: "Dashboard",
    "create-post": "Create Post",
    "content-calendar": "Content Calendar",
    "publishing-queue": "Publishing Queue",
    analytics: "Analytics",
    "connected-accounts": "Connected Accounts",
    notifications: "Notifications",
    team: "Team",
    workspace: "Workspace",
    settings: "Settings",
    admin: "Admin",
  };

  return (
    <AppLayout current={page} navigate={navigate} title={PAGE_TITLES[page] || page}>
      {page === "dashboard" && <DashboardPage navigate={navigate} />}
      {page === "create-post" && <CreatePostPage navigate={navigate} />}
      {page === "content-calendar" && <ContentCalendarPage navigate={navigate} />}
      {page === "publishing-queue" && <PublishingQueuePage navigate={navigate} />}
      {page === "scheduled-posts" && <PublishingQueuePage navigate={navigate} />}
      {page === "analytics" && <AnalyticsPage navigate={navigate} />}
      {page === "connected-accounts" && <ConnectedAccountsPage navigate={navigate} />}
      {page === "notifications" && <NotificationsPage navigate={navigate} />}
      {page === "team" && <TeamPage navigate={navigate} />}
      {page === "workspace" && <WorkspacePage navigate={navigate} />}
      {page === "settings" && <SettingsPage navigate={navigate} />}
      {page === "admin" && <AdminPage navigate={navigate} />}
    </AppLayout>
  );
}
