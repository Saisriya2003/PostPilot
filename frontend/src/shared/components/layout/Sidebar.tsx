import { useState, useEffect } from "react";
import { Zap, HelpCircle, ChevronRight, ChevronLeft } from "lucide-react";
import { Page } from "@/shared/types";
import { Avatar } from "../primitives";
import { NAV_ITEMS } from "@/shared/constants/navigation";

interface SidebarProps {
  current: Page;
  navigate: (p: Page) => void;
}

export function Sidebar({ current, navigate }: SidebarProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [unread, setUnread] = useState(0);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const res = await fetch("http://127.0.0.1:8000/api/v1/notifications/unread-count?user_id=1");
        if (!res.ok) return;
        const data = await res.json();
        if (!cancelled) setUnread(data.unread_count || 0);
      } catch {
        /* ignore */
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

  return (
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
        {NAV_ITEMS.map((item) => {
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
          onClick={() => navigate("settings")}
          className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-[#9CA3AF] hover:text-white hover:bg-[#262626] transition-all"
        >
          <HelpCircle className="w-4 h-4 flex-shrink-0" />
          {!collapsed && <span>Help Center</span>}
        </button>
        <button
          onClick={() => setCollapsed((c) => !c)}
          className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-[#9CA3AF] hover:text-white hover:bg-[#262626] transition-all"
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          {!collapsed && <span>Collapse</span>}
        </button>
        <div className="flex items-center gap-2.5 px-3 py-2 mt-1">
          <Avatar initials="SC" color="#0F766E" size="sm" />
          {!collapsed && (
            <div className="flex-1 min-w-0">
              <p className="text-xs font-medium text-white truncate">Sarah Chen</p>
              <p className="text-[10px] text-[#6B7280] truncate">Acme Corp</p>
            </div>
          )}
        </div>
      </div>
    </aside>
  );
}
