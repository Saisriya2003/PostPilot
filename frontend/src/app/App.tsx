import { useState, useEffect } from "react";
import { Page } from "@/shared/types";
import { AppLayout } from "@/shared/components/layout/AppLayout";
import { PlatformLayout } from "@/shared/components/layout/PlatformLayout";

// Import Auth pages
import {
  LoginPage,
  SignupPage,
  ForgotPasswordPage,
  TwoFAPage,
  ResetPasswordPage,
  VerifyEmailPage,
  SessionExpiredPage,
} from "@/features/auth";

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

// Import Super Admin Platform Control Plane
import { PlatformControlPlanePage } from "@/features/platform/pages/PlatformControlPlanePage";

// Import OAuth pages
import { OAuthSuccessPage } from "@/pages/OAuthSuccess";
import { OAuthErrorPage } from "@/pages/OAuthError";

import { apiClient } from "@/shared/utils/apiClient";

export default function App() {
  const [page, setPage] = useState<Page>("login");
  const [userRole, setUserRole] = useState<string | null>(null);
  const navigate = (p: Page) => setPage(p);

  // Check URL for OAuth callbacks & platform routes
  useEffect(() => {
    if (window.location.pathname === "/oauth-success") {
      setPage("oauth-success" as Page);
    } else if (window.location.pathname === "/oauth-error") {
      setPage("oauth-error" as Page);
    } else if (window.location.pathname.startsWith("/platform")) {
      setPage("platform-dashboard");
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
  const isPlatformPage = page.startsWith("platform-");

  useEffect(() => {
    if (!isAuth && !isOnboarding && !isOAuthCallback) {
      apiClient("/api/v1/auth/me")
        .then((me) => {
          if (me && me.role) setUserRole(me.role);
        })
        .catch(() => {});
    }
  }, [page, isAuth, isOnboarding, isOAuthCallback]);

  // Role-aware route guard: redirect unauthorized manual navigations to dashboard
  useEffect(() => {
    if (!userRole || isAuth || isOnboarding || isOAuthCallback) return;

    if (userRole === "analyst" && ["create-post", "publishing-queue", "team", "admin"].includes(page)) {
      setPage("dashboard");
    } else if ((userRole === "editor" || userRole === "publisher") && ["team", "admin"].includes(page)) {
      setPage("dashboard");
    } else if (isPlatformPage && userRole !== "super_admin") {
      setPage("dashboard");
    }
  }, [page, userRole, isPlatformPage, isAuth, isOnboarding, isOAuthCallback]);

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
        {page === "reset-password" && <ResetPasswordPage navigate={navigate} />}
        {page === "verify-email" && <VerifyEmailPage navigate={navigate} />}
        {page === "session-expired" && <SessionExpiredPage navigate={navigate} />}
      </>
    );
  }

  if (isOnboarding) {
    return <OnboardingPage navigate={navigate} />;
  }

  // Super Admin Platform Control Plane Routing
  if (isPlatformPage) {
    const PLATFORM_TITLES: Record<string, string> = {
      "platform-dashboard": "Platform Operations Center",
      "platform-organizations": "Customer Organizations",
      "platform-users": "Platform Operators",
      "platform-licenses": "Subscriptions & Licensing",
      "platform-audit": "System Audit Trail",
      "platform-health": "Infrastructure Health",
      "platform-workers": "Workers & Task Queues",
      "platform-storage": "Storage & Media Breakdown",
      "platform-oauth": "OAuth Provider Status",
      "platform-feature-flags": "Platform Feature Toggles",
      "platform-settings": "Platform Configuration",
    };

    return (
      <PlatformLayout current={page} navigate={navigate} title={PLATFORM_TITLES[page] || "Platform Operations Center"}>
        <PlatformControlPlanePage currentTab={page} navigate={navigate} />
      </PlatformLayout>
    );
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
      {page === "workspace" && <SettingsPage navigate={navigate} />}
      {page === "settings" && <SettingsPage navigate={navigate} />}
      {page === "admin" && <AdminPage navigate={navigate} />}
    </AppLayout>
  );
}
