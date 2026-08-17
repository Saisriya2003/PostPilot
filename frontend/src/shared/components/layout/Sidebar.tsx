import { useState, useEffect } from "react";
import { Zap, HelpCircle, ChevronRight, ChevronLeft, LogOut } from "lucide-react";
import { Page } from "@/shared/types";
import { Avatar, Btn } from "../primitives";
import { NAV_ITEMS } from "@/shared/constants/navigation";
import { apiClient, performLogout } from "@/shared/utils/apiClient";

interface SidebarProps {
  current: Page;
  navigate: (p: Page) => void;
}

export function Sidebar({ current, navigate }: SidebarProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [unread, setUnread] = useState(0);
  const [showLogoutModal, setShowLogoutModal] = useState(false);
  const [logoutAll, setLogoutAll] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);

  const [userRole, setUserRole] = useState<string>("admin");

  useEffect(() => {
    let cancelled = false;
    apiClient("/api/v1/auth/me")
      .then((me) => {
        if (!cancelled && me && me.role) setUserRole(me.role);
      })
      .catch(() => {});

    const load = async () => {
      try {
        const data = await apiClient("/api/v1/notifications/unread-count");
        if (!cancelled && data) {
          setUnread(data.unread_count || 0);
        }
      } catch {
        /* Ignore notification load errors */
      }
    };
    load();
    const onUnread = (e: Event) => {
      const detail = (e as CustomEvent).detail;
      if (typeof detail === "number") setUnread(detail);
    };
    window.addEventListener("notifications:unread", onUnread);
    const id = window.setInterval(load, 60000);
    return () => {
      cancelled = true;
      window.clearInterval(id);
      window.removeEventListener("notifications:unread", onUnread);
    };
  }, []);

  const handleConfirmLogout = async () => {
    setLoggingOut(true);
    await performLogout(logoutAll);
    setLoggingOut(false);
    setShowLogoutModal(false);
    navigate("login");
  };

  const filteredNavItems = NAV_ITEMS.filter((item) => {
    if (userRole === "analyst") {
      return !["create-post", "publishing-queue", "team", "admin"].includes(item.id);
    }
    if (userRole === "editor" || userRole === "publisher") {
      return !["team", "admin"].includes(item.id);
    }
    return true;
  });

  return (
    <>
      <aside
        className={`flex flex-col flex-shrink-0 bg-[#171717] h-screen transition-all duration-200 ${collapsed ? "w-[60px]" : "w-[220px]"}`}
      >
        <div className="flex items-center gap-3 px-4 py-5 border-b border-[#2A2A2A]">
          <div className="w-8 h-8 rounded-lg bg-[#0F766E] flex items-center justify-center flex-shrink-0">
            <Zap className="w-4 h-4 text-white" />
          </div>
          {!collapsed && <span className="text-white font-semibold text-base tracking-tight">PostPilot</span>}
        </div>

        <nav className="flex-1 overflow-y-auto py-3 px-2 flex flex-col gap-0.5">
          {filteredNavItems.map((item) => {
            const active = current === item.id;
            const badge = item.id === "notifications" ? unread : (item as { badge?: number }).badge;
            return (
              <button
                key={item.id}
                onClick={() => navigate(item.id as Page)}
                title={collapsed ? item.label : undefined}
                className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-all group relative ${
                  active ? "bg-[#0F766E] text-white" : "text-[#9CA3AF] hover:text-white hover:bg-[#262626]"
                }`}
              >
                <item.icon className="w-4 h-4 flex-shrink-0" />
                {!collapsed && (
                  <>
                    <span className="flex-1 text-left leading-none">{item.label}</span>
                    {!!badge && badge > 0 && !active && (
                      <span className="bg-[#0F766E] text-white text-[10px] font-bold px-1.5 py-0.5 rounded-full">
                        {badge > 99 ? "99+" : badge}
                      </span>
                    )}
                  </>
                )}
              </button>
            );
          })}
        </nav>

        <div className="border-t border-[#2A2A2A] p-3 flex flex-col gap-1">
          <button
            onClick={() => setShowLogoutModal(true)}
            className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-red-400 hover:text-red-300 hover:bg-[#262626] transition-all"
          >
            <LogOut className="w-4 h-4 flex-shrink-0" />
            {!collapsed && <span>Sign Out</span>}
          </button>

          <button
            onClick={() => setCollapsed((c) => !c)}
            className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-[#9CA3AF] hover:text-white hover:bg-[#262626] transition-all"
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
            {!collapsed && <span>Collapse</span>}
          </button>
        </div>
      </aside>

      {/* Logout Confirmation Modal */}
      {showLogoutModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <div className="bg-white border border-[#E7E5E4] rounded-2xl max-w-sm w-full p-6 shadow-xl text-center">
            <div className="w-12 h-12 rounded-full bg-red-100 text-red-600 flex items-center justify-center mx-auto mb-4">
              <LogOut className="w-6 h-6" />
            </div>
            <h3 className="text-lg font-semibold text-[#111827] mb-1">Confirm Sign Out</h3>
            <p className="text-sm text-[#6B7280] mb-5">
              Are you sure you want to end your current session?
            </p>

            <label className="flex items-center gap-2 justify-center text-xs text-[#4B5563] mb-6 cursor-pointer">
              <input
                type="checkbox"
                checked={logoutAll}
                onChange={(e) => setLogoutAll(e.target.checked)}
                className="rounded border-gray-300 text-[#0F766E] focus:ring-[#0F766E]"
              />
              Sign out of all devices
            </label>

            <div className="flex items-center gap-3">
              <Btn variant="secondary" className="flex-1 justify-center" onClick={() => setShowLogoutModal(false)} disabled={loggingOut}>
                Cancel
              </Btn>
              <Btn variant="danger" className="flex-1 justify-center bg-red-600 hover:bg-red-700 text-white" onClick={handleConfirmLogout} disabled={loggingOut}>
                {loggingOut ? "Signing Out..." : "Sign Out"}
              </Btn>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
