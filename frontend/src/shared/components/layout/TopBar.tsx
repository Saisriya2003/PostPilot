import { useEffect, useState } from "react";
import { Search, Bell } from "lucide-react";
import { Page } from "@/shared/types";
import { Avatar } from "../primitives";
import { apiClient } from "@/shared/utils/apiClient";

interface TopBarProps {
  title: string;
  navigate: (p: Page) => void;
  notifCount?: number;
  actions?: React.ReactNode;
}

export function TopBar({ title, navigate, notifCount, actions }: TopBarProps) {
  const [unread, setUnread] = useState(notifCount ?? 0);

  useEffect(() => {
    if (typeof notifCount === "number") setUnread(notifCount);
  }, [notifCount]);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const data = await apiClient("/api/v1/notifications/unread-count");
        if (!cancelled && data) {
          setUnread(data.unread_count || 0);
        }
      } catch {
        /* Ignore background polling errors gracefully */
      }
    };
    load();
    const onUnread = (e: Event) => {
      const detail = (e as CustomEvent).detail;
      if (typeof detail === "number") setUnread(detail);
    };
    window.addEventListener("notifications:unread", onUnread);
    return () => {
      cancelled = true;
      window.removeEventListener("notifications:unread", onUnread);
    };
  }, []);

  return (
    <header className="h-14 bg-white border-b border-[#E7E5E4] flex items-center px-6 gap-4 flex-shrink-0">
      <div className="flex-1">
        <nav className="flex items-center gap-2 text-sm text-[#6B7280]">
          <span className="text-[#111827] font-medium">{title}</span>
        </nav>
      </div>
      <div className="flex items-center gap-2">
        {actions}
        <button className="w-9 h-9 rounded-lg border border-[#E7E5E4] flex items-center justify-center text-[#6B7280] hover:text-[#111827] hover:bg-[#F8F8F6] transition-all">
          <Search className="w-4 h-4" />
        </button>
        <button
          onClick={() => navigate("notifications")}
          className="relative w-9 h-9 rounded-lg border border-[#E7E5E4] flex items-center justify-center text-[#6B7280] hover:text-[#111827] hover:bg-[#F8F8F6] transition-all"
        >
          <Bell className="w-4 h-4" />
          {unread > 0 && (
            <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-[#0F766E] text-white text-[10px] font-medium flex items-center justify-center">
              {unread > 9 ? "9+" : unread}
            </span>
          )}
        </button>
        <Avatar name="User" size="sm" onClick={() => navigate("settings")} className="cursor-pointer" />
      </div>
    </header>
  );
}
