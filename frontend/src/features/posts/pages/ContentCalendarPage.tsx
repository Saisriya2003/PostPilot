import { useState, useEffect, useCallback } from "react";
import { Page } from "@/shared/types";
import { getAuthUserId } from "@/features/auth/api";
import { Btn, Card, SectionHeader, TabNav } from "@/shared/components/primitives";
import { ChevronLeft, ChevronRight, Plus } from "lucide-react";

type CalPost = {
  id: number;
  title: string;
  color: string;
  time: string;
  caption?: string;
  status: string;
};

function dayKeyFromIso(iso: string) {
  // Group by IST calendar day so schedule matches Create Post / Queue
  const normalized = /Z$|[+-]\d{2}:\d{2}$/.test(iso) ? iso : `${iso}Z`;
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(new Date(normalized));
  const get = (type: string) => parts.find((p) => p.type === type)?.value || "00";
  return {
    year: parseInt(get("year"), 10),
    month: parseInt(get("month"), 10) - 1,
    day: parseInt(get("day"), 10),
    time: new Date(normalized).toLocaleTimeString("en-IN", {
      hour: "numeric",
      minute: "2-digit",
      hour12: true,
      timeZone: "Asia/Kolkata",
    }),
  };
}

export function ContentCalendarPage({ navigate }: { navigate: (p: Page) => void }) {
  const [calView, setCalView] = useState("Monthly");
  const [currentDate, setCurrentDate] = useState(new Date());
  const [scheduledPosts, setScheduledPosts] = useState<Record<number, CalPost[]>>({});
  const [loading, setLoading] = useState(true);

  const year = currentDate.getFullYear();
  const month = currentDate.getMonth();
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const firstDay = new Date(year, month, 1).getDay();

  const monthNames = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
  ];

  const getPlatformColor = (platformCaptions: any, platforms?: string[]) => {
    const keys =
      (platforms && platforms.length > 0
        ? platforms
        : platformCaptions
          ? Object.keys(platformCaptions)
          : []) || [];
    if (keys.length === 0) return "#6B7280";

    const colorMap: Record<string, string> = {
      instagram: "#E1306C",
      youtube: "#FF0000",
      linkedin: "#0077B5",
      facebook: "#1877F2",
      twitter: "#1DA1F2",
      tiktok: "#010101",
    };

    return colorMap[String(keys[0]).toLowerCase()] || "#6B7280";
  };

  const fetchMonthPosts = useCallback(async () => {
    setLoading(true);
    try {
      const userId = getAuthUserId();
      const startDate = new Date(year, month, 1);
      const endDate = new Date(year, month + 1, 0, 23, 59, 59);

      // Scheduled for this month + published/draft activity so calendar matches Queue
      const urls = [
        `http://127.0.0.1:8000/api/v1/posts/?status=scheduled&start_date=${startDate.toISOString()}&end_date=${endDate.toISOString()}&user_id=${userId}&limit=200`,
        `http://127.0.0.1:8000/api/v1/posts/?status=published&user_id=${userId}&limit=200`,
        `http://127.0.0.1:8000/api/v1/posts/?status=draft&user_id=${userId}&limit=100`,
      ];

      const results = await Promise.all(
        urls.map(async (url) => {
          const response = await fetch(url);
          if (!response.ok) return [];
          const data = await response.json();
          return Array.isArray(data) ? data : [];
        })
      );

      const merged = results.flat();
      const seen = new Set<number>();
      const grouped: Record<number, CalPost[]> = {};

      for (const post of merged) {
        if (seen.has(post.id)) continue;
        seen.add(post.id);

        const when =
          post.status === "scheduled"
            ? post.scheduled_for
            : post.status === "published"
              ? post.published_at || post.scheduled_for || post.created_at
              : post.scheduled_for || post.created_at;
        if (!when) continue;

        const parts = dayKeyFromIso(when);
        if (parts.year !== year || parts.month !== month) continue;

        const day = parts.day;
        if (!grouped[day]) grouped[day] = [];
        grouped[day].push({
          id: post.id,
          title: post.title || "Untitled Post",
          color: getPlatformColor(
            post.post_metadata?.platform_captions,
            Array.isArray(post.platforms) ? post.platforms : undefined
          ),
          time: parts.time,
          caption: post.caption,
          status: post.status,
        });
      }

      // Sort each day by time label roughly by keeping fetch order; reverse chronological titles first
      Object.values(grouped).forEach((list) =>
        list.sort((a, b) => a.time.localeCompare(b.time))
      );

      setScheduledPosts(grouped);
    } catch (error) {
      console.error("Error fetching calendar posts:", error);
      setScheduledPosts({});
    } finally {
      setLoading(false);
    }
  }, [year, month]);

  useEffect(() => {
    fetchMonthPosts();
  }, [fetchMonthPosts]);

  const handlePreviousMonth = () => {
    setCurrentDate(new Date(year, month - 1, 1));
  };

  const handleNextMonth = () => {
    setCurrentDate(new Date(year, month + 1, 1));
  };

  const handlePostClick = () => {
    navigate("publishing-queue");
  };

  return (
    <div>
      <SectionHeader
        title="Content Calendar"
        description={`${monthNames[month]} ${year}`}
        action={
          <div className="flex items-center gap-2">
            <TabNav tabs={["Monthly", "Weekly", "Daily"]} active={calView} onChange={setCalView} />
            <Btn variant="primary" size="sm" onClick={() => navigate("create-post")}>
              <Plus className="w-4 h-4" /> New post
            </Btn>
          </div>
        }
      />

      <Card className="overflow-hidden">
        <div className="flex items-center justify-between p-5 border-b border-[#E7E5E4]">
          <button
            onClick={handlePreviousMonth}
            className="w-8 h-8 flex items-center justify-center rounded-lg hover:bg-[#F1F0EE] text-[#6B7280] transition-colors"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <h3 className="font-semibold text-[#111827]">
            {monthNames[month]} {year}
          </h3>
          <button
            onClick={handleNextMonth}
            className="w-8 h-8 flex items-center justify-center rounded-lg hover:bg-[#F1F0EE] text-[#6B7280] transition-colors"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>

        <div className="grid grid-cols-7 border-b border-[#E7E5E4]">
          {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((d) => (
            <div key={d} className="py-2.5 text-center text-xs font-medium text-[#9CA3AF]">
              {d}
            </div>
          ))}
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-20">
            <div className="w-8 h-8 border-4 border-[#0F766E] border-t-transparent rounded-full animate-spin" />
          </div>
        ) : (
          <div className="grid grid-cols-7">
            {Array.from({ length: firstDay }).map((_, i) => (
              <div key={`empty-${i}`} className="min-h-[110px] border-b border-r border-[#F3F4F6] bg-[#FAFAFA]" />
            ))}

            {Array.from({ length: daysInMonth }).map((_, i) => {
              const day = i + 1;
              const posts = scheduledPosts[day] || [];
              const today = new Date();
              const isToday =
                day === today.getDate() &&
                month === today.getMonth() &&
                year === today.getFullYear();

              return (
                <div
                  key={day}
                  className={`min-h-[110px] border-b border-r border-[#F3F4F6] p-2 group cursor-pointer hover:bg-[#FAFAFA] transition-colors ${
                    isToday ? "bg-[#ECFDF5]/30" : ""
                  }`}
                >
                  <div
                    className={`w-7 h-7 rounded-full flex items-center justify-center text-sm font-medium mb-1.5 ${
                      isToday
                        ? "bg-[#0F766E] text-white"
                        : "text-[#6B7280] group-hover:text-[#111827]"
                    }`}
                  >
                    {day}
                  </div>

                  <div className="flex flex-col gap-1">
                    {posts.map((post) => (
                      <div
                        key={post.id}
                        className="px-1.5 py-0.5 rounded-md text-[10px] font-medium text-white truncate cursor-pointer hover:opacity-90 transition-opacity"
                        style={{ backgroundColor: post.color }}
                        onClick={handlePostClick}
                        title={`${post.time} · ${post.status} · ${post.title}`}
                      >
                        {post.time} - {post.title}
                      </div>
                    ))}
                  </div>

                  {posts.length === 0 && (
                    <button
                      className="opacity-0 group-hover:opacity-100 mt-1 text-[10px] text-[#0F766E] flex items-center gap-0.5 transition-opacity"
                      onClick={() => navigate("create-post")}
                    >
                      <Plus className="w-2.5 h-2.5" /> Add
                    </button>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </Card>

      <div className="flex gap-4 mt-4 items-center flex-wrap">
        <span className="text-xs text-[#6B7280] font-medium">Platforms:</span>
        {[
          { label: "Instagram", color: "#E1306C" },
          { label: "LinkedIn", color: "#0077B5" },
          { label: "Facebook", color: "#1877F2" },
          { label: "YouTube", color: "#FF0000" },
        ].map((p) => (
          <div key={p.label} className="flex items-center gap-1.5 text-xs text-[#6B7280]">
            <div className="w-3 h-3 rounded-sm" style={{ backgroundColor: p.color }} />
            {p.label}
          </div>
        ))}
      </div>
    </div>
  );
}
