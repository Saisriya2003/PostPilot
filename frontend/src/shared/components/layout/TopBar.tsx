import { useEffect, useRef, useState } from "react";
import { Search, Bell } from "lucide-react";
import { Page } from "@/shared/types";
import { getAuthUserId } from "@/features/auth/api";
import { Avatar } from "../primitives";
import { useProfileDisplay } from "@/shared/hooks/useProfileDisplay";
import { NotificationDropdown } from "./NotificationDropdown";

interface TopBarProps {
  title: string;
  navigate: (p: Page) => void;
  notifCount?: number;
  actions?: React.ReactNode;
}

export function TopBar({ title, navigate, notifCount, actions }: TopBarProps) {
  const [unread, setUnread] = useState(notifCount ?? 0);
  const [notifOpen, setNotifOpen] = useState(false);
  const notifRef = useRef<HTMLDivElement>(null);
  const profile = useProfileDisplay();

  useEffect(() => {
    if (typeof notifCount === "number") setUnread(notifCount);
  }, [notifCount]);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const userId = getAuthUserId();
        const res = await fetch(
          `http://127.0.0.1:8000/api/v1/notifications/unread-count?user_id=${userId}`
        );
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
        <button className="w-9 h-9 rounded-lg border border-[#E7E5E4] flex items-center justify-center text-[#6B7280] hover:text-[#111827] hover:bg-[#F8F8F6] transition-all">
          <Search className="w-4 h-4" />
        </button>
        <div className="relative" ref={notifRef}>
          <button
            type="button"
            onClick={() => setNotifOpen((o) => !o)}
            aria-expanded={notifOpen}
            aria-haspopup="dialog"
            className={`relative w-9 h-9 rounded-lg border flex items-center justify-center transition-all ${
              notifOpen
                ? "border-[#0F766E]/40 bg-[#ECFDF5] text-[#0F766E]"
                : "border-[#E7E5E4] text-[#6B7280] hover:text-[#111827] hover:bg-[#F8F8F6]"
            }`}
          >
            <Bell className="w-4 h-4" />
            {unread > 0 && (
              <span className="absolute -top-0.5 -right-0.5 min-w-4 h-4 px-0.5 bg-[#0F766E] rounded-full text-white text-[9px] font-bold flex items-center justify-center">
                {unread > 9 ? "9+" : unread}
              </span>
            )}
          </button>
          <NotificationDropdown
            open={notifOpen}
            onClose={() => setNotifOpen(false)}
            navigate={navigate}
            onUnreadChange={setUnread}
            containerRef={notifRef}
          />
        </div>
        {actions}
        <button
          onClick={() => {
            setNotifOpen(false);
            navigate("profile");
          }}
          title={profile.name || "Profile"}
          className="flex items-center gap-2 ml-1 hover:opacity-80 transition-opacity"
        >
          <Avatar initials={profile.initials} color="#0F766E" size="sm" src={profile.avatarUrl} />
        </button>
      </div>
    </header>
  );
}
