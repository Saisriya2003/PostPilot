import { useCallback, useEffect, useState } from "react";
import { Page } from "@/shared/types";
import { getAuthUserId } from "@/features/auth/api";
import {
  AlertTriangle,
  CheckCircle,
  Inbox,
  Info,
  RefreshCw,
  XCircle,
} from "lucide-react";

type UiNotification = {
  id: number;
  type: "success" | "error" | "warning" | "info" | string;
  notification_type?: string;
  title: string;
  message: string;
  read: boolean;
  created_at?: string | null;
};

function relativeTime(iso?: string | null) {
  if (!iso) return "";
  const normalized = /Z$|[+-]\d{2}:\d{2}$/.test(iso) ? iso : `${iso}Z`;
  const ms = Date.parse(normalized);
  if (!Number.isFinite(ms)) return "";
  const diff = Date.now() - ms;
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return "Just now";
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  if (days < 7) return `${days}d ago`;
  return new Date(ms).toLocaleDateString("en-IN", { day: "numeric", month: "short" });
}

const iconMap: Record<string, React.ReactNode> = {
  success: <CheckCircle className="w-4 h-4 text-[#15803D]" />,
  error: <XCircle className="w-4 h-4 text-[#B91C1C]" />,
  warning: <AlertTriangle className="w-4 h-4 text-[#CA8A04]" />,
  info: <Info className="w-4 h-4 text-[#1D4ED8]" />,
};

interface NotificationDropdownProps {
  open: boolean;
  onClose: () => void;
  navigate: (p: Page) => void;
  onUnreadChange?: (count: number) => void;
  /** Wrapper that includes both the bell button and the panel */
  containerRef: React.RefObject<HTMLElement | null>;
}

export function NotificationDropdown({
  open,
  onClose,
  navigate,
  onUnreadChange,
  containerRef,
}: NotificationDropdownProps) {
  const [notifs, setNotifs] = useState<UiNotification[]>([]);
  const [unread, setUnread] = useState(0);
  const [loading, setLoading] = useState(false);

  const setUnreadBoth = (count: number) => {
    setUnread(count);
    onUnreadChange?.(count);
    window.dispatchEvent(new CustomEvent("notifications:unread", { detail: count }));
  };

  const fetchNotifications = useCallback(async () => {
    setLoading(true);
    try {
      const userId = getAuthUserId();
      const response = await fetch(
        `http://127.0.0.1:8000/api/v1/notifications/?user_id=${userId}&limit=20&sync=true`
      );
      if (!response.ok) throw new Error("Failed to load");
      const data = await response.json();
      setNotifs(data.notifications || []);
      setUnreadBoth(data.unread_count ?? 0);
    } catch {
      setNotifs([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!open) return;
    fetchNotifications();
  }, [open, fetchNotifications]);

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        onClose();
      }
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [open, onClose, containerRef]);

  const markRead = async (id: number) => {
    const wasUnread = notifs.find((n) => n.id === id && !n.read);
    setNotifs((prev) => prev.map((n) => (n.id === id ? { ...n, read: true } : n)));
    if (wasUnread) setUnreadBoth(Math.max(0, unread - 1));
    try {
      const userId = getAuthUserId();
      await fetch(`http://127.0.0.1:8000/api/v1/notifications/${id}/read?user_id=${userId}`, {
        method: "POST",
      });
    } catch {
      /* ignore */
    }
  };

  const markAllRead = async () => {
    setNotifs((prev) => prev.map((n) => ({ ...n, read: true })));
    setUnreadBoth(0);
    try {
      const userId = getAuthUserId();
      await fetch(`http://127.0.0.1:8000/api/v1/notifications/mark-all-read?user_id=${userId}`, {
        method: "POST",
      });
    } catch {
      /* ignore */
    }
  };

  const handleAction = (n: UiNotification) => {
    onClose();
    if (
      n.type === "warning" ||
      n.notification_type === "account_disconnected" ||
      n.notification_type === "account_connected" ||
      n.notification_type === "user_signup"
    ) {
      navigate("connected-accounts");
      return;
    }
    if (n.notification_type === "user_login") {
      navigate("dashboard");
      return;
    }
    navigate("publishing-queue");
  };

  if (!open) return null;

  return (
    <div
      className="absolute right-0 top-full mt-2 w-[380px] max-w-[calc(100vw-2rem)] bg-white border border-[#E7E5E4] rounded-xl shadow-lg z-50 overflow-hidden"
      role="dialog"
      aria-label="Notifications"
    >
      <div className="flex items-center justify-between px-4 py-3 border-b border-[#F3F4F6]">
        <div>
          <p className="text-sm font-semibold text-[#111827]">Notifications</p>
          <p className="text-xs text-[#9CA3AF]">
            {unread > 0 ? `${unread} unread` : "You're all caught up"}
          </p>
        </div>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={fetchNotifications}
            disabled={loading}
            className="p-1.5 rounded-md text-[#6B7280] hover:bg-[#F8F8F6] hover:text-[#111827] transition-colors"
            title="Refresh"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          </button>
          <button
            type="button"
            onClick={markAllRead}
            disabled={unread === 0}
            className="px-2 py-1 rounded-md text-xs font-medium text-[#0F766E] hover:bg-[#ECFDF5] disabled:opacity-40 disabled:hover:bg-transparent transition-colors"
          >
            Mark all read
          </button>
        </div>
      </div>

      <div className="max-h-[420px] overflow-y-auto">
        {loading && notifs.length === 0 ? (
          <div className="flex items-center justify-center py-12">
            <div className="w-6 h-6 border-2 border-[#0F766E] border-t-transparent rounded-full animate-spin" />
          </div>
        ) : notifs.length === 0 ? (
          <div className="text-center py-10 px-4">
            <Inbox className="w-8 h-8 text-[#E7E5E4] mx-auto mb-2" />
            <p className="text-sm font-medium text-[#9CA3AF]">No notifications yet</p>
            <p className="text-xs text-[#9CA3AF] mt-1">Updates will show up here.</p>
          </div>
        ) : (
          <ul className="divide-y divide-[#F3F4F6]">
            {notifs.map((n) => (
              <li key={n.id}>
                <button
                  type="button"
                  onClick={() => !n.read && markRead(n.id)}
                  className={`w-full text-left flex items-start gap-3 px-4 py-3 hover:bg-[#FAFAFA] transition-colors ${
                    !n.read ? "bg-[#ECFDF5]/40" : ""
                  }`}
                >
                  <div className="mt-0.5 flex-shrink-0">
                    {iconMap[n.type] || iconMap.info}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2">
                      <p
                        className={`text-sm leading-snug ${
                          !n.read ? "font-semibold text-[#111827]" : "font-medium text-[#374151]"
                        }`}
                      >
                        {n.title}
                      </p>
                      <div className="flex items-center gap-1.5 flex-shrink-0 pt-0.5">
                        <span className="text-[11px] text-[#9CA3AF] whitespace-nowrap">
                          {relativeTime(n.created_at)}
                        </span>
                        {!n.read && <span className="w-1.5 h-1.5 rounded-full bg-[#0F766E]" />}
                      </div>
                    </div>
                    <p className="text-xs text-[#6B7280] mt-0.5 line-clamp-2">{n.message}</p>
                    {(n.type === "error" || n.type === "warning") && (
                      <span
                        role="link"
                        tabIndex={0}
                        onClick={(e) => {
                          e.stopPropagation();
                          handleAction(n);
                        }}
                        onKeyDown={(e) => {
                          if (e.key === "Enter") {
                            e.stopPropagation();
                            handleAction(n);
                          }
                        }}
                        className="inline-block mt-1.5 text-xs font-medium text-[#0F766E] hover:underline"
                      >
                        {n.type === "error" ? "View in queue" : "Reconnect account"}
                      </span>
                    )}
                  </div>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
