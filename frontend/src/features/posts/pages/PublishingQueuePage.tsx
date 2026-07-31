import { useState, useEffect, useCallback } from "react";
import { Page } from "@/shared/types";
import { getAuthUserId } from "@/features/auth/api";
import { Btn, StatusBadge, Card, SectionHeader, PlatformLogo } from "@/shared/components/primitives";
import {
  Archive,
  Copy,
  Edit2,
  Filter,
  Inbox,
  Search,
  SlidersHorizontal,
  Trash2,
  Calendar,
  RefreshCw,
} from "lucide-react";

type PostTab = "Scheduled" | "Published" | "Drafts" | "Archived";

const TAB_STATUS: Record<PostTab, string> = {
  Scheduled: "scheduled",
  Published: "published",
  Drafts: "draft",
  Archived: "archived",
};

function formatPostDate(iso?: string | null) {
  if (!iso) return "—";
  const normalized = /Z$|[+-]\d{2}:\d{2}$/.test(iso) ? iso : `${iso}Z`;
  const d = new Date(normalized);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleString("en-IN", {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
    timeZone: "Asia/Kolkata",
  });
}

function isOverdue(iso?: string | null, status?: string) {
  if (status !== "scheduled" || !iso) return false;
  const normalized = /Z$|[+-]\d{2}:\d{2}$/.test(iso) ? iso : `${iso}Z`;
  const ms = Date.parse(normalized);
  return Number.isFinite(ms) && ms <= Date.now();
}

function transformPost(post: any) {
  return {
    id: post.id,
    title: post.title || "Untitled Post",
    caption: post.caption,
    status: post.status,
    scheduled_for: post.scheduled_for,
    created_at: post.created_at,
    published_at: post.published_at,
    date: formatPostDate(
      post.status === "published"
        ? post.published_at || post.scheduled_for || post.created_at
        : post.status === "scheduled"
          ? post.scheduled_for || post.created_at
          : post.created_at
    ),
    reach: "—",
    platforms: Array.isArray(post.platforms)
      ? post.platforms
      : Object.keys(post.post_metadata?.platform_captions || {}),
    overdue: isOverdue(post.scheduled_for, post.status),
  };
}

export function PublishingQueuePage({ navigate }: { navigate: (p: Page) => void }) {
  const [activeTab, setActiveTab] = useState<PostTab>("Scheduled");
  const [posts, setPosts] = useState<any[]>([]);
  const [counts, setCounts] = useState<Record<PostTab, number>>({
    Scheduled: 0,
    Published: 0,
    Drafts: 0,
    Archived: 0,
  });
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [processingDue, setProcessingDue] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);

  const showFeedback = (msg: string) => {
    setFeedback(msg);
    setTimeout(() => setFeedback(null), 4000);
  };

  const fetchPosts = useCallback(async (tab: PostTab = activeTab) => {
    setLoading(true);
    try {
      const userId = getAuthUserId();
      const status = TAB_STATUS[tab];
      // Drafts also lists failed posts (unfinished). Archived is archived only.
      const fetchUrls =
        tab === "Drafts"
          ? [
              `http://127.0.0.1:8000/api/v1/posts/?status=draft&user_id=${userId}&limit=100`,
              `http://127.0.0.1:8000/api/v1/posts/?status=failed&user_id=${userId}&limit=100`,
            ]
          : [`http://127.0.0.1:8000/api/v1/posts/?status=${status}&user_id=${userId}&limit=100`];

      const results = await Promise.all(
        fetchUrls.map(async (url) => {
          const response = await fetch(url);
          if (!response.ok) return [];
          const data = await response.json();
          return Array.isArray(data) ? data : [];
        })
      );

      const merged = results.flat();
      const seen = new Set<number>();
      const unique = merged.filter((p) => {
        if (seen.has(p.id)) return false;
        seen.add(p.id);
        return true;
      });

      setPosts(unique.map(transformPost));
    } catch (error) {
      console.error("Error fetching posts:", error);
      setPosts([]);
    } finally {
      setLoading(false);
    }
  }, [activeTab]);

  const fetchCounts = useCallback(async () => {
    try {
      const userId = getAuthUserId();
      const next: Record<PostTab, number> = {
        Scheduled: 0,
        Published: 0,
        Drafts: 0,
        Archived: 0,
      };
      await Promise.all(
        (Object.keys(TAB_STATUS) as PostTab[]).map(async (tab) => {
          if (tab === "Drafts") {
            const [drafts, failed] = await Promise.all([
              fetch(`http://127.0.0.1:8000/api/v1/posts/?status=draft&user_id=${userId}&limit=100`).then((r) =>
                r.ok ? r.json() : []
              ),
              fetch(`http://127.0.0.1:8000/api/v1/posts/?status=failed&user_id=${userId}&limit=100`).then((r) =>
                r.ok ? r.json() : []
              ),
            ]);
            next.Drafts = (Array.isArray(drafts) ? drafts.length : 0) + (Array.isArray(failed) ? failed.length : 0);
            return;
          }
          const status = TAB_STATUS[tab];
          const response = await fetch(
            `http://127.0.0.1:8000/api/v1/posts/?status=${status}&user_id=${userId}&limit=100`
          );
          if (!response.ok) return;
          const data = await response.json();
          next[tab] = Array.isArray(data) ? data.length : 0;
        })
      );
      setCounts(next);
    } catch (error) {
      console.error("Failed to fetch post counts:", error);
    }
  }, []);

  const processDueInBackground = useCallback(async () => {
    try {
      setProcessingDue(true);
      const response = await fetch("http://127.0.0.1:8000/api/v1/scheduler/process-due", {
        method: "POST",
      });
      if (!response.ok) return;
      const result = await response.json();
      if (result?.processed > 0) {
        showFeedback(
          `${result.processed} scheduled post${result.processed === 1 ? "" : "s"} published — check the Published tab.`
        );
        await Promise.all([fetchPosts(activeTab), fetchCounts()]);
      }
    } catch (error) {
      console.error("Failed to process due schedules:", error);
    } finally {
      setProcessingDue(false);
    }
  }, [activeTab, fetchPosts, fetchCounts]);

  useEffect(() => {
    fetchPosts(activeTab);
    fetchCounts();
  }, [activeTab]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    // Don't block the list — publish due posts in the background
    processDueInBackground();
    const id = window.setInterval(() => processDueInBackground(), 60000);
    return () => window.clearInterval(id);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const patchStatus = async (postId: number, status: string, successMsg: string) => {
    try {
      const response = await fetch(`http://127.0.0.1:8000/api/v1/posts/${postId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status }),
      });
      if (response.ok) {
        showFeedback(successMsg);
        await Promise.all([fetchPosts(activeTab), fetchCounts()]);
      } else {
        showFeedback("Update failed");
      }
    } catch (error) {
      console.error("Error updating post:", error);
      showFeedback("Update failed");
    }
  };

  const handleCancelSchedule = (postId: number) => {
    if (!confirm("Cancel this scheduled post? It will be moved to Drafts.")) return;
    patchStatus(postId, "draft", "Schedule cancelled — moved to Drafts.");
  };

  const handleArchive = (postId: number) => {
    if (!confirm("Archive this post?")) return;
    patchStatus(postId, "archived", "Post archived.");
  };

  const handleUnarchive = (postId: number) => {
    patchStatus(postId, "draft", "Post restored to Drafts.");
  };

  const handleDelete = async (postId: number) => {
    if (!confirm("Delete this post permanently?")) return;
    try {
      const response = await fetch(`http://127.0.0.1:8000/api/v1/posts/${postId}`, {
        method: "DELETE",
      });
      if (response.ok) {
        showFeedback("Post deleted.");
        await Promise.all([fetchPosts(activeTab), fetchCounts()]);
      } else {
        showFeedback("Failed to delete post");
      }
    } catch (error) {
      console.error("Error deleting post:", error);
      showFeedback("Failed to delete post");
    }
  };

  const handleRefresh = async () => {
    await Promise.all([fetchPosts(activeTab), fetchCounts(), processDueInBackground()]);
  };

  const filtered = posts.filter((post) => {
    if (!search.trim()) return true;
    const q = search.toLowerCase();
    return (
      (post.title || "").toLowerCase().includes(q) ||
      (post.caption || "").toLowerCase().includes(q)
    );
  });

  const tabs: PostTab[] = ["Scheduled", "Published", "Drafts", "Archived"];

  return (
    <div>
      <SectionHeader
        title="Publishing Queue"
        description="Scheduled, published, draft, and archived posts in one place."
        action={
          <Btn variant="secondary" onClick={handleRefresh} disabled={processingDue || loading}>
            <RefreshCw className={`w-4 h-4 ${processingDue ? "animate-spin" : ""}`} /> Refresh
          </Btn>
        }
      />
      {feedback && (
        <div className="mb-4 rounded-lg border border-[#0F766E]/20 bg-[#ECFDF5] px-3 py-2 text-sm text-[#0F766E]">
          {feedback}
        </div>
      )}

      <div className="flex gap-0.5 bg-[#F1F0EE] p-1 rounded-lg w-fit mb-6">
        {tabs.map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setActiveTab(tab)}
            className={`px-4 py-1.5 rounded-md text-sm font-medium transition-all inline-flex items-center gap-2 ${
              activeTab === tab
                ? "bg-white text-[#111827] shadow-sm"
                : "text-[#6B7280] hover:text-[#111827]"
            }`}
          >
            {tab}
            <span
              className={`text-[11px] min-w-[1.25rem] px-1.5 py-0.5 rounded-full ${
                activeTab === tab ? "bg-[#ECFDF5] text-[#0F766E]" : "bg-[#E7E5E4] text-[#6B7280]"
              }`}
            >
              {counts[tab]}
            </span>
          </button>
        ))}
      </div>

      <Card className="overflow-hidden">
        <div className="flex items-center gap-3 p-5 border-b border-[#E7E5E4]">
          <div className="relative flex-1 max-w-xs">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#9CA3AF]" />
            <input
              placeholder="Search posts..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full bg-[#F8F8F6] border border-[#E7E5E4] rounded-lg pl-9 pr-4 py-2 text-sm focus:outline-none"
            />
          </div>
          <Btn variant="secondary" size="sm">
            <Filter className="w-4 h-4" /> Filter
          </Btn>
          <Btn variant="secondary" size="sm">
            <SlidersHorizontal className="w-4 h-4" /> Sort
          </Btn>
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-20">
            <div className="w-8 h-8 border-4 border-[#0F766E] border-t-transparent rounded-full animate-spin" />
          </div>
        ) : (
          <>
            <table className="w-full">
              <thead>
                <tr className="border-b border-[#E7E5E4] bg-[#FAFAFA]">
                  <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Post</th>
                  <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Platforms</th>
                  <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Status</th>
                  <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Date</th>
                  <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Reach</th>
                  <th className="px-5 py-3" />
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F3F4F6]">
                {filtered.map((post) => (
                  <tr key={post.id} className="hover:bg-[#FAFAFA] transition-colors">
                    <td className="px-5 py-4">
                      <p className="text-sm font-medium text-[#111827]">{post.title}</p>
                      <p className="text-xs text-[#6B7280] mt-0.5 truncate max-w-md">{post.caption}</p>
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex items-center gap-1.5">
                        {post.platforms.length > 0 ? (
                          post.platforms.map((p: string) => (
                            <PlatformLogo key={p} platform={p} size={22} rounded="md" title={p} />
                          ))
                        ) : (
                          <span className="text-xs text-[#9CA3AF]">No platforms</span>
                        )}
                      </div>
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex flex-col gap-1 items-start">
                        <StatusBadge status={post.status} />
                        {post.overdue && (
                          <span className="text-[10px] font-medium text-[#B45309] bg-[#FFF7ED] px-1.5 py-0.5 rounded">
                            Due — publishing soon
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex items-center gap-1.5 text-sm text-[#6B7280]">
                        <Calendar className="w-3.5 h-3.5" />
                        {post.date}
                      </div>
                    </td>
                    <td className="px-5 py-4 text-sm text-[#6B7280]">{post.reach}</td>
                    <td className="px-5 py-4">
                      <div className="flex gap-1 justify-end">
                        {post.status === "scheduled" && (
                          <button
                            onClick={() => handleCancelSchedule(post.id)}
                            className="w-7 h-7 rounded-lg text-[#9CA3AF] hover:text-red-500 hover:bg-red-50 flex items-center justify-center"
                            title="Cancel schedule"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        )}
                        {(post.status === "published" || post.status === "draft" || post.status === "failed") && (
                          <button
                            onClick={() => handleArchive(post.id)}
                            className="w-7 h-7 rounded-lg text-[#9CA3AF] hover:text-[#111827] hover:bg-[#F1F0EE] flex items-center justify-center"
                            title="Archive"
                          >
                            <Archive className="w-3.5 h-3.5" />
                          </button>
                        )}
                        {post.status === "archived" && (
                          <button
                            onClick={() => handleUnarchive(post.id)}
                            className="w-7 h-7 rounded-lg text-[#9CA3AF] hover:text-[#0F766E] hover:bg-[#ECFDF5] flex items-center justify-center"
                            title="Restore to drafts"
                          >
                            <Archive className="w-3.5 h-3.5" />
                          </button>
                        )}
                        {(post.status === "draft" || post.status === "failed" || post.status === "archived") && (
                          <button
                            onClick={() => handleDelete(post.id)}
                            className="w-7 h-7 rounded-lg text-[#9CA3AF] hover:text-red-500 hover:bg-red-50 flex items-center justify-center"
                            title="Delete post"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        )}
                        <button
                          className="w-7 h-7 rounded-lg text-[#9CA3AF] hover:text-[#111827] hover:bg-[#F1F0EE] flex items-center justify-center"
                          title="Edit"
                          onClick={() => navigate("create-post")}
                        >
                          <Edit2 className="w-3.5 h-3.5" />
                        </button>
                        <button
                          className="w-7 h-7 rounded-lg text-[#9CA3AF] hover:text-[#111827] hover:bg-[#F1F0EE] flex items-center justify-center"
                          title="Duplicate"
                        >
                          <Copy className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {filtered.length === 0 && (
              <div className="text-center py-16">
                <Inbox className="w-10 h-10 text-[#E7E5E4] mx-auto mb-3" />
                <p className="text-sm font-medium text-[#9CA3AF]">No {activeTab.toLowerCase()} posts</p>
              </div>
            )}
          </>
        )}
      </Card>
    </div>
  );
}
