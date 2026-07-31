import { useState, useEffect, useCallback } from "react";
import { Page } from "@/shared/types";
import { getAuthUserId } from "@/features/auth/api";
import { Btn, Card, SectionHeader } from "@/shared/components/primitives";
import { AlertTriangle, CheckCircle, Inbox, Info, RefreshCw, XCircle } from "lucide-react";

type UiNotification = {
  id: number;
  type: "success" | "error" | "warning" | "info" | string;
  notification_type?: string;
  title: string;
  message: string;
  read: boolean;
  created_at?: string | null;
  action_url?: string | null;
  related_entity_type?: string | null;
};

function relativeTime(iso?: string | null) {
  if (!iso) return "";
  const normalized = /Z$|[+-]\d{2}:\d{2}$/.test(iso) ? iso : `${iso}Z`;
  const ms = Date.parse(normalized);
  if (!Number.isFinite(ms)) return "";
  const diff = Date.now() - ms;
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return "Just now";
  if (mins < 60) return `${mins} min ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours} hour${hours === 1 ? "" : "s"} ago`;
  const days = Math.floor(hours / 24);
  if (days < 7) return `${days} day${days === 1 ? "" : "s"} ago`;
  return new Date(ms).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function NotificationsPage({ navigate }: { navigate: (p: Page) => void }) {
  const [notifs, setNotifs] = useState<UiNotification[]>([]);
  const [unread, setUnread] = useState(0);
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState<string | null>(null);

  const fetchNotifications = useCallback(async () => {
    setLoading(true);
    try {
      const userId = getAuthUserId();
      const response = await fetch(
        `http://127.0.0.1:8000/api/v1/notifications/?user_id=${userId}&limit=50&sync=true`
      );
      if (!response.ok) throw new Error("Failed to load notifications");
      const data = await response.json();
      setNotifs(data.notifications || []);
      setUnread(data.unread_count ?? 0);
      window.dispatchEvent(
        new CustomEvent("notifications:unread", { detail: data.unread_count ?? 0 })
      );
    } catch (error) {
      console.error(error);
      setFeedback("Could not load notifications");
      setNotifs([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchNotifications();
  }, [fetchNotifications]);

  const markRead = async (id: number) => {
    setNotifs((prev) => prev.map((n) => (n.id === id ? { ...n, read: true } : n)));
    setUnread((c) => Math.max(0, c - 1));
    try {
      const userId = getAuthUserId();
      await fetch(`http://127.0.0.1:8000/api/v1/notifications/${id}/read?user_id=${userId}`, {
        method: "POST",
      });
      const nextUnread = Math.max(0, unread - 1);
      window.dispatchEvent(new CustomEvent("notifications:unread", { detail: nextUnread }));
    } catch {
      /* ignore */
    }
  };

  const markAllRead = async () => {
    setNotifs((prev) => prev.map((n) => ({ ...n, read: true })));
    setUnread(0);
    window.dispatchEvent(new CustomEvent("notifications:unread", { detail: 0 }));
    try {
      const userId = getAuthUserId();
      await fetch(`http://127.0.0.1:8000/api/v1/notifications/mark-all-read?user_id=${userId}`, {
        method: "POST",
      });
    } catch {
      /* ignore */
    }
  };

  const iconMap: Record<string, React.ReactNode> = {
    success: <CheckCircle className="w-5 h-5 text-[#15803D]" />,
    error: <XCircle className="w-5 h-5 text-[#B91C1C]" />,
    warning: <AlertTriangle className="w-5 h-5 text-[#CA8A04]" />,
    info: <Info className="w-5 h-5 text-[#1D4ED8]" />,
  };

  const handleAction = (n: UiNotification) => {
    if (n.type === "warning" || n.notification_type === "account_disconnected") {
      navigate("connected-accounts");
      return;
    }
    navigate("publishing-queue");
  };

  return (
    <div>
      <SectionHeader
        title="Notifications"
        description={`${unread} unread notification${unread !== 1 ? "s" : ""}`}
        action={
          <div className="flex gap-2">
            <Btn variant="ghost" size="sm" onClick={markAllRead} disabled={unread === 0}>
              Mark all read
            </Btn>
            <Btn variant="secondary" size="sm" onClick={fetchNotifications} disabled={loading}>
              <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} /> Refresh
            </Btn>
          </div>
        }
      />

      {feedback && (
        <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
          {feedback}
        </div>
      )}

      <Card className="overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <div className="w-8 h-8 border-4 border-[#0F766E] border-t-transparent rounded-full animate-spin" />
          </div>
        ) : notifs.length === 0 ? (
          <div className="text-center py-16">
            <Inbox className="w-10 h-10 text-[#E7E5E4] mx-auto mb-3" />
            <p className="text-sm font-medium text-[#9CA3AF]">No notifications yet</p>
            <p className="text-xs text-[#9CA3AF] mt-1">
              Publish or schedule a post to see updates here.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-[#F3F4F6]">
            {notifs.map((n) => (
              <div
                key={n.id}
                className={`flex items-start gap-4 px-6 py-4 hover:bg-[#FAFAFA] transition-colors cursor-pointer ${
                  !n.read ? "bg-[#ECFDF5]/20" : ""
                }`}
                onClick={() => !n.read && markRead(n.id)}
              >
                <div className="mt-0.5 flex-shrink-0">{iconMap[n.type] || iconMap.info}</div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p
                        className={`text-sm font-medium ${
                          !n.read ? "text-[#111827]" : "text-[#374151]"
                        }`}
                      >
                        {n.title}
                      </p>
                      <p className="text-sm text-[#6B7280] mt-0.5">{n.message}</p>
                    </div>
                    <div className="flex items-center gap-2 flex-shrink-0">
                      <span className="text-xs text-[#9CA3AF] whitespace-nowrap">
                        {relativeTime(n.created_at)}
                      </span>
                      {!n.read && <div className="w-2 h-2 rounded-full bg-[#0F766E]" />}
                    </div>
                  </div>
                  {(n.type === "error" || n.type === "warning") && (
                    <div className="mt-2" onClick={(e) => e.stopPropagation()}>
                      <Btn variant={n.type === "error" ? "outline" : "secondary"} size="sm" onClick={() => handleAction(n)}>
                        {n.type === "error" ? (
                          <>
                            <RefreshCw className="w-3.5 h-3.5" /> View in queue
                          </>
                        ) : (
                          "Reconnect account"
                        )}
                      </Btn>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
