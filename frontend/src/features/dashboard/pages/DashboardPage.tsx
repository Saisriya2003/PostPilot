import { Page } from "@/shared/types";
import { Btn, StatusBadge, Card, StatCard, PlatformLogo } from "@/shared/components/primitives";
import { BarChart2, ChevronRight, Plus, Calendar, TrendingUp, Activity, FileText, Clock, RefreshCw } from "lucide-react";
import { Area, AreaChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useState, useEffect, useCallback } from "react";
import { getAuthUserId } from "@/features/auth/api";

interface OverviewData {
  total_followers: number;
  total_posts: number;
  total_engagement: number;
  connected_accounts_count: number;
  platforms: {
    [key: string]: Array<{
      account_id: number;
      username: string;
      display_name: string;
      followers: number;
      posts: number;
      engagement: number;
    }>;
  };
  postpilot_published?: number;
  postpilot_scheduled?: number;
  postpilot_total?: number;
  last_updated?: string;
  message?: string;
}

type RecentPost = {
  id: number;
  title: string;
  status: string;
  date: string;
  platforms: string[];
};

type ConnectedAccount = {
  id: number;
  provider: string;
  username: string;
  display_name?: string;
  followers_count?: number;
  is_connected?: boolean;
};

const PLATFORM_COLORS: Record<string, string> = {
  instagram: "#E1306C",
  youtube: "#FF0000",
  facebook: "#1877F2",
  linkedin: "#0077B5",
  twitter: "#1DA1F2",
  tiktok: "#010101",
};

function formatPostDate(iso?: string | null) {
  if (!iso) return "—";
  const normalized = /Z$|[+-]\d{2}:\d{2}$/.test(iso) ? iso : `${iso}Z`;
  const d = new Date(normalized);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleString("en-IN", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
    timeZone: "Asia/Kolkata",
  });
}

const EMPTY_OVERVIEW: OverviewData = {
  total_followers: 0,
  total_posts: 0,
  total_engagement: 0,
  connected_accounts_count: 0,
  platforms: {},
};

export function DashboardPage({ navigate }: { navigate: (p: Page) => void }) {
  const [overviewData, setOverviewData] = useState<OverviewData>(EMPTY_OVERVIEW);
  const [recentPosts, setRecentPosts] = useState<RecentPost[]>([]);
  const [accounts, setAccounts] = useState<ConnectedAccount[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchDashboard = useCallback(async (forceRefresh = false) => {
    try {
      if (forceRefresh) setRefreshing(true);
      else setLoading(true);

      const userId = getAuthUserId();
      const [overviewRes, postsRes, accountsRes] = await Promise.all([
        fetch(
          `http://127.0.0.1:8000/api/v1/analytics-v2/overview?user_id=${userId}${forceRefresh ? "&force_refresh=true" : ""}`
        ),
        fetch(`http://127.0.0.1:8000/api/v1/posts/?user_id=${userId}&limit=20`),
        fetch(`http://127.0.0.1:8000/api/v1/social-accounts/?user_id=${userId}`),
      ]);

      let overview: OverviewData = { ...EMPTY_OVERVIEW };
      if (overviewRes.ok) {
        overview = { ...EMPTY_OVERVIEW, ...(await overviewRes.json()) };
        setError(null);
      } else {
        setError("Some analytics could not be loaded");
      }

      let posts: any[] = [];
      if (postsRes.ok) {
        const raw = await postsRes.json();
        posts = Array.isArray(raw) ? raw : [];
        setRecentPosts(
          posts.map((post: any) => ({
            id: post.id,
            title: post.title || "Untitled Post",
            status: post.status,
            date: formatPostDate(post.published_at || post.scheduled_for || post.created_at),
            platforms: Array.isArray(post.platforms)
              ? post.platforms
              : Object.keys(post.post_metadata?.platform_captions || {}),
          }))
        );
      } else {
        setRecentPosts([]);
      }

      let connected: ConnectedAccount[] = [];
      if (accountsRes.ok) {
        const raw = await accountsRes.json();
        connected = (Array.isArray(raw) ? raw : []).filter((a: any) => a.is_connected !== false);
        setAccounts(connected);
      } else {
        setAccounts([]);
      }

      // Dynamic totals from this user's posts when overview is thin
      const publishedCount = posts.filter((p) => p.status === "published").length;
      const scheduledCount = posts.filter((p) => p.status === "scheduled").length;
      if ((overview.total_posts || 0) < publishedCount) {
        overview.total_posts = publishedCount;
      }
      overview.postpilot_published = overview.postpilot_published ?? publishedCount;
      overview.postpilot_scheduled = overview.postpilot_scheduled ?? scheduledCount;
      overview.connected_accounts_count = Math.max(
        overview.connected_accounts_count || 0,
        connected.length
      );

      // Build platform bars from connected accounts if overview platforms empty
      if (Object.keys(overview.platforms || {}).length === 0 && connected.length > 0) {
        const platforms: OverviewData["platforms"] = {};
        for (const a of connected) {
          const key = String(a.provider || "other").toLowerCase();
          if (!platforms[key]) platforms[key] = [];
          const postsForPlatform = posts.filter((p) => {
            const list = Array.isArray(p.platforms)
              ? p.platforms
              : Object.keys(p.post_metadata?.platform_captions || {});
            return list.map((x: string) => x.toLowerCase()).includes(key);
          }).length;
          platforms[key].push({
            account_id: a.id,
            username: a.username,
            display_name: a.display_name || a.username,
            followers: a.followers_count || 0,
            posts: postsForPlatform,
            engagement: 0,
          });
          overview.total_followers += a.followers_count || 0;
        }
        overview.platforms = platforms;
        if (!overview.total_posts) {
          overview.total_posts = publishedCount;
        }
      }

      setOverviewData(overview);
    } catch (err) {
      console.error("Failed to fetch dashboard:", err);
      setError("Failed to connect to server");
      setOverviewData(EMPTY_OVERVIEW);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboard();
  }, [fetchDashboard]);

  const formatNumber = (num: number): string => {
    if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
    if (num >= 1000) return `${(num / 1000).toFixed(1)}K`;
    return String(num || 0);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <div className="w-8 h-8 border-4 border-[#0F766E] border-t-transparent rounded-full animate-spin mx-auto mb-3" />
          <p className="text-sm text-[#6B7280]">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  const engagementRate =
    overviewData.total_followers > 0
      ? ((overviewData.total_engagement / overviewData.total_followers) * 100).toFixed(1)
      : "0";

  const platformDist = Object.entries(overviewData.platforms || {}).map(([name, accounts]) => {
    const followers = accounts.reduce((sum, a) => sum + (a.followers || 0), 0);
    const posts = accounts.reduce((sum, a) => sum + (a.posts || 0), 0);
    return {
      name: name.charAt(0).toUpperCase() + name.slice(1),
      key: name,
      value: followers,
      posts,
      color: PLATFORM_COLORS[name] || "#6B7280",
    };
  });
  const followerTotal = platformDist.reduce((s, p) => s + p.value, 0);
  const pieSource = platformDist.map((p) => ({
    ...p,
    value: followerTotal > 0 ? p.value : p.posts || 1,
  }));
  const pieTotal = pieSource.reduce((s, p) => s + p.value, 0) || 1;
  const platformPie = pieSource.map((p) => ({
    ...p,
    percent: Math.round((p.value / pieTotal) * 100),
  }));

  const accountBars = Object.entries(overviewData.platforms || {}).flatMap(([platform, list]) =>
    list.map((account) => ({
      name: account.username || platform,
      followers: account.followers || 0,
      posts: account.posts || 0,
      platform,
    }))
  );
  const chartMetric = accountBars.some((a) => a.followers > 0) ? "followers" : "posts";
  const connectedList =
    accounts.length > 0
      ? accounts
      : Object.entries(overviewData.platforms || {}).flatMap(([provider, list]) =>
          list.map((a) => ({
            id: a.account_id,
            provider,
            username: a.username,
            display_name: a.display_name,
            followers_count: a.followers,
            is_connected: true,
          }))
        );

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-[#111827]">Dashboard</h1>
          <p className="text-sm text-[#6B7280]">
            {error
              ? error
              : overviewData.last_updated
                ? `Last updated: ${new Date(overviewData.last_updated).toLocaleTimeString()}`
                : "Live data for your account"}
          </p>
        </div>
        <Btn variant="secondary" onClick={() => fetchDashboard(true)} disabled={refreshing}>
          <RefreshCw className={`w-4 h-4 ${refreshing ? "animate-spin" : ""}`} />
          {refreshing ? "Refreshing..." : "Refresh"}
        </Btn>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Total Followers"
          value={formatNumber(overviewData.total_followers)}
          change={`${overviewData.connected_accounts_count} accounts connected`}
          icon={TrendingUp}
        />
        <StatCard
          label="Engagement Rate"
          value={`${engagementRate}%`}
          change="Across all platforms"
          icon={Activity}
        />
        <StatCard
          label="Total Posts"
          value={formatNumber(overviewData.total_posts)}
          change={
            overviewData.postpilot_scheduled
              ? `${overviewData.postpilot_scheduled} scheduled`
              : "Published from PostPilot"
          }
          icon={FileText}
        />
        <StatCard
          label="Total Engagement"
          value={formatNumber(overviewData.total_engagement)}
          change="Likes + Comments"
          icon={Clock}
          trend="up"
        />
      </div>

      <div className="grid grid-cols-3 gap-6">
        <Card className="col-span-2 p-6">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h3 className="font-semibold text-[#111827]">
                {chartMetric === "followers" ? "Followers by Account" : "Posts by Account"}
              </h3>
              <p className="text-sm text-[#6B7280]">Live data from your connected accounts</p>
            </div>
          </div>
          {accountBars.length === 0 ? (
            <p className="text-sm text-[#9CA3AF] py-16 text-center">No connected accounts yet</p>
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={accountBars}>
                <defs>
                  <linearGradient id="colorFollowers" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0F766E" stopOpacity={0.12} />
                    <stop offset="95%" stopColor="#0F766E" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#F3F4F6" />
                <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#9CA3AF" }} axisLine={false} tickLine={false} />
                <YAxis
                  tick={{ fontSize: 11, fill: "#9CA3AF" }}
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(v) => formatNumber(v)}
                />
                <Tooltip
                  formatter={(v: number) => [
                    formatNumber(v),
                    chartMetric === "followers" ? "Followers" : "Posts",
                  ]}
                  contentStyle={{ borderRadius: "8px", border: "1px solid #E7E5E4", fontSize: "12px" }}
                />
                <Area
                  type="monotone"
                  dataKey={chartMetric}
                  stroke="#0F766E"
                  strokeWidth={2}
                  fill="url(#colorFollowers)"
                />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </Card>

        <Card className="p-6">
          <h3 className="font-semibold text-[#111827] mb-1">Platform Breakdown</h3>
          <p className="text-sm text-[#6B7280] mb-4">
            {followerTotal > 0 ? "Share of total followers" : "Share of analyzed posts"}
          </p>
          {platformPie.length === 0 ? (
            <p className="text-sm text-[#9CA3AF] py-10 text-center">No platforms</p>
          ) : (
            <>
              <ResponsiveContainer width="100%" height={140}>
                <PieChart>
                  <Pie
                    data={platformPie}
                    cx="50%"
                    cy="50%"
                    innerRadius={40}
                    outerRadius={60}
                    dataKey="value"
                    strokeWidth={0}
                  >
                    {platformPie.map((entry, i) => (
                      <Cell key={i} fill={entry.color} />
                    ))}
                  </Pie>
                </PieChart>
              </ResponsiveContainer>
              <div className="flex flex-col gap-2 mt-2">
                {platformPie.map((p) => (
                  <div key={p.key} className="flex items-center justify-between text-sm">
                    <div className="flex items-center gap-2">
                      <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: p.color }} />
                      <span className="text-[#6B7280]">{p.name}</span>
                    </div>
                    <span className="font-medium text-[#111827]">{p.percent}%</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </Card>
      </div>

      <div className="grid grid-cols-3 gap-6">
        <Card className="col-span-2 overflow-hidden">
          <div className="flex items-center justify-between p-6 pb-0">
            <h3 className="font-semibold text-[#111827]">Recent Posts</h3>
            <Btn variant="ghost" size="sm" onClick={() => navigate("publishing-queue")}>
              View all <ChevronRight className="w-3.5 h-3.5" />
            </Btn>
          </div>
          <div className="divide-y divide-[#F3F4F6] mt-4">
            {recentPosts.length === 0 ? (
              <p className="px-6 py-10 text-sm text-[#9CA3AF] text-center">No posts yet</p>
            ) : (
              recentPosts.slice(0, 6).map((post) => (
                <div
                  key={post.id}
                  className="flex items-center gap-4 px-6 py-3.5 hover:bg-[#FAFAFA] transition-colors"
                >
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-[#111827] truncate">{post.title}</p>
                    <div className="flex items-center gap-2 mt-1">
                      <span className="text-xs text-[#9CA3AF]">{post.date}</span>
                      <span className="text-[#E7E5E4]">·</span>
                      <div className="flex gap-1">
                        {post.platforms.map((p) => (
                          <PlatformLogo key={p} platform={p} size={16} rounded="md" />
                        ))}
                      </div>
                    </div>
                  </div>
                  <StatusBadge status={post.status} />
                </div>
              ))
            )}
          </div>
        </Card>

        <div className="flex flex-col gap-4">
          <Card className="p-5">
            <h3 className="font-semibold text-[#111827] mb-3">Quick Actions</h3>
            <div className="flex flex-col gap-2">
              <Btn variant="primary" className="w-full justify-start" onClick={() => navigate("create-post")}>
                <Plus className="w-4 h-4" /> Create new post
              </Btn>
              <Btn
                variant="secondary"
                className="w-full justify-start"
                onClick={() => navigate("content-calendar")}
              >
                <Calendar className="w-4 h-4" /> View calendar
              </Btn>
              <Btn variant="secondary" className="w-full justify-start" onClick={() => navigate("analytics")}>
                <BarChart2 className="w-4 h-4" /> View analytics
              </Btn>
            </div>
          </Card>

          <Card className="p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-semibold text-[#111827]">Connected Accounts</h3>
              <Btn variant="ghost" size="sm" onClick={() => navigate("connected-accounts")}>
                Manage
              </Btn>
            </div>
            {connectedList.length === 0 ? (
              <div className="text-center py-6">
                <p className="text-sm text-[#6B7280] mb-3">No accounts connected</p>
                <Btn variant="primary" size="sm" onClick={() => navigate("connected-accounts")}>
                  <Plus className="w-3 h-3" /> Connect Account
                </Btn>
              </div>
            ) : (
              <div className="flex flex-col gap-2">
                {connectedList.map((account) => (
                  <div key={account.id} className="flex items-center gap-2.5 py-2">
                    <PlatformLogo platform={account.provider} size={28} />
                    <div className="flex-1 min-w-0">
                      <p className="text-xs font-medium text-[#111827]">{account.username}</p>
                      <p className="text-[10px] text-[#9CA3AF]">
                        {formatNumber(account.followers_count || 0)} followers
                      </p>
                    </div>
                    <div className="w-2 h-2 rounded-full bg-[#15803D]" />
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}
