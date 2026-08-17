import React, { useState, useEffect } from "react";
import { Page } from "@/shared/types";
import { apiClient, performLogout } from "@/shared/utils/apiClient";
import { LogOut } from "lucide-react";

interface PlatformLayoutProps {
  current: Page;
  navigate: (page: Page) => void;
  title: string;
  children: React.ReactNode;
}

export function PlatformLayout({ current, navigate, title, children }: PlatformLayoutProps) {
  const [currentUser, setCurrentUser] = useState<any>(null);
  const [isSuperAdmin, setIsSuperAdmin] = useState<boolean | null>(null);
  const [loading, setLoading] = useState(true);
  const [showLogoutModal, setShowLogoutModal] = useState(false);
  const [logoutAll, setLogoutAll] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);

  useEffect(() => {
    async function checkSuperAdmin() {
      try {
        const user = await apiClient("/api/v1/auth/me");
        setCurrentUser(user);
        const hasRootAuth = user.role === "super_admin" || user.is_superuser;
        setIsSuperAdmin(hasRootAuth);
      } catch (err) {
        setIsSuperAdmin(false);
      } finally {
        setLoading(false);
      }
    }
    checkSuperAdmin();
  }, []);

  const handleConfirmLogout = async () => {
    setLoggingOut(true);
    await performLogout(logoutAll);
    setLoggingOut(false);
    setShowLogoutModal(false);
    navigate("login");
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#0F172A] text-white flex items-center justify-center">
        <div className="flex items-center space-x-3">
          <div className="w-5 h-5 border-2 border-teal-400 border-t-transparent rounded-full animate-spin"></div>
          <span className="text-sm text-slate-300 font-medium">Verifying Platform Control Plane Access...</span>
        </div>
      </div>
    );
  }

  if (!isSuperAdmin) {
    return (
      <div className="min-h-screen bg-[#0F172A] text-white flex items-center justify-center p-6">
        <div className="max-w-md w-full bg-[#1E293B] border border-red-500/30 rounded-xl p-8 text-center shadow-2xl">
          <div className="w-16 h-16 bg-red-500/10 text-red-400 rounded-full flex items-center justify-center mx-auto mb-4 border border-red-500/20">
            <svg className="w-8 h-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          </div>
          <h2 className="text-2xl font-bold text-white mb-2">403 Forbidden</h2>
          <p className="text-sm text-slate-300 mb-6">
            Access to the Platform Control Plane is strictly restricted to Super Administrators. Your role does not possess root authority.
          </p>
          <button
            onClick={() => navigate("dashboard")}
            className="w-full py-2.5 px-4 bg-teal-600 hover:bg-teal-500 text-white font-medium rounded-lg transition-colors shadow-lg shadow-teal-900/40"
          >
            Return to Workspace Dashboard
          </button>
        </div>
      </div>
    );
  }

  const sidebarItems: { key: Page; label: string; icon: string }[] = [
    { key: "platform-dashboard", label: "Dashboard", icon: "📊" },
    { key: "platform-organizations", label: "Organizations", icon: "🏢" },
    { key: "platform-users", label: "Platform Users", icon: "🛡️" },
    { key: "platform-licenses", label: "Subscriptions & Licenses", icon: "💳" },
    { key: "platform-audit", label: "Audit Logs", icon: "📜" },
    { key: "platform-health", label: "System Health", icon: "💓" },
    { key: "platform-workers", label: "Workers & Queues", icon: "⚙️" },
    { key: "platform-storage", label: "Storage & Media", icon: "💾" },
    { key: "platform-oauth", label: "OAuth Providers", icon: "🔑" },
    { key: "platform-feature-flags", label: "Feature Flags", icon: "🚩" },
    { key: "platform-settings", label: "Platform Settings", icon: "⚙️" },
  ];

  return (
    <div className="min-h-screen bg-[#090D16] text-slate-100 flex font-sans antialiased">
      {/* Platform Sidebar */}
      <aside className="w-64 bg-[#0F172A] border-r border-slate-800/80 flex flex-col justify-between shrink-0">
        <div>
          {/* Header Branding */}
          <div className="px-6 py-5 border-b border-slate-800/80 flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-8 h-8 bg-gradient-to-tr from-teal-500 to-emerald-400 rounded-lg flex items-center justify-center text-slate-950 font-bold shadow-md shadow-teal-500/20">
                P
              </div>
              <div>
                <h1 className="text-sm font-bold text-white tracking-wide">POSTPILOT</h1>
                <span className="text-[10px] uppercase font-bold tracking-widest text-teal-400 block -mt-0.5">Control Plane</span>
              </div>
            </div>
          </div>

          {/* Navigation Section */}
          <nav className="p-3 space-y-1">
            <div className="px-3 py-2 text-[10px] font-bold uppercase tracking-wider text-slate-500">
              Platform Administration
            </div>
            {sidebarItems.map((item) => {
              const active = current === item.key;
              return (
                <button
                  key={item.key}
                  onClick={() => navigate(item.key)}
                  className={`w-full flex items-center space-x-3 px-3 py-2 rounded-lg text-xs font-medium transition-all ${
                    active
                      ? "bg-teal-500/10 text-teal-300 border border-teal-500/20 shadow-sm"
                      : "text-slate-400 hover:text-white hover:bg-slate-800/50"
                  }`}
                >
                  <span className="text-base">{item.icon}</span>
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        {/* Sidebar Footer: Exit to Customer Workspace & Sign Out */}
        <div className="p-4 border-t border-slate-800/80 space-y-2">
          <button
            onClick={() => navigate("dashboard")}
            className="w-full flex items-center justify-center space-x-2 py-2 px-3 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-medium rounded-lg transition-colors border border-slate-700/60"
          >
            <span>Workspace Dashboard</span>
            <svg className="w-4 h-4 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14 5l7 7m0 0l-7 7m7-7H3" />
            </svg>
          </button>
          <button
            onClick={() => setShowLogoutModal(true)}
            className="w-full flex items-center justify-center space-x-2 py-2 px-3 bg-red-950/40 hover:bg-red-900/60 text-red-300 text-xs font-medium rounded-lg transition-colors border border-red-800/50"
          >
            <LogOut className="w-3.5 h-3.5" />
            <span>Sign Out Platform</span>
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Navbar */}
        <header className="h-16 bg-[#0F172A] border-b border-slate-800/80 px-8 flex items-center justify-between shrink-0">
          <div className="flex items-center space-x-4">
            <h2 className="text-base font-bold text-white">{title}</h2>
            <div className="flex items-center space-x-2 px-2.5 py-1 bg-emerald-500/10 border border-emerald-500/20 rounded-full">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
              <span className="text-[11px] font-semibold text-emerald-400 uppercase tracking-wider">Operational</span>
            </div>
          </div>

          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-3 px-3 py-1.5 bg-slate-800/60 border border-slate-700/50 rounded-lg">
              <div className="w-7 h-7 bg-teal-600 text-white rounded-full flex items-center justify-center text-xs font-bold shadow-inner">
                SA
              </div>
              <div className="text-left">
                <span className="text-xs font-bold text-white block leading-tight">{currentUser?.name || "Super Admin"}</span>
                <span className="text-[10px] text-teal-400 font-semibold uppercase tracking-wider">SUPER_ADMIN</span>
              </div>
            </div>
            <button
              onClick={() => setShowLogoutModal(true)}
              className="p-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg transition-colors border border-slate-700"
              title="Sign Out"
            >
              <LogOut className="w-4 h-4 text-red-400" />
            </button>
          </div>
        </header>

        {/* Content Body */}
        <main className="flex-1 overflow-y-auto p-8 bg-[#090D16]">
          {children}
        </main>
      </div>

      {/* Logout Confirmation Modal */}
      {showLogoutModal && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <div className="bg-[#1E293B] border border-slate-700 rounded-2xl max-w-sm w-full p-6 shadow-2xl text-center text-slate-100">
            <div className="w-12 h-12 rounded-full bg-red-500/10 text-red-400 flex items-center justify-center mx-auto mb-4 border border-red-500/20">
              <LogOut className="w-6 h-6" />
            </div>
            <h3 className="text-lg font-semibold text-white mb-1">Confirm Platform Sign Out</h3>
            <p className="text-sm text-slate-300 mb-5">
              End your Super Admin platform session?
            </p>

            <label className="flex items-center gap-2 justify-center text-xs text-slate-400 mb-6 cursor-pointer">
              <input
                type="checkbox"
                checked={logoutAll}
                onChange={(e) => setLogoutAll(e.target.checked)}
                className="rounded border-slate-600 bg-slate-800 text-teal-500 focus:ring-teal-500"
              />
              Sign out of all devices
            </label>

            <div className="flex items-center gap-3">
              <button
                onClick={() => setShowLogoutModal(false)}
                disabled={loggingOut}
                className="flex-1 py-2 px-4 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-lg transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmLogout}
                disabled={loggingOut}
                className="flex-1 py-2 px-4 bg-red-600 hover:bg-red-500 text-white text-xs font-semibold rounded-lg transition-colors shadow-lg shadow-red-900/40"
              >
                {loggingOut ? "Signing Out..." : "Sign Out"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
