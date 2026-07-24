import { Page } from "@/shared/types";
import { Btn, StatusBadge, Card, StatCard, PlatformLogo } from "@/shared/components/primitives";
import { BarChart2, ChevronRight, Plus, Calendar, TrendingUp, Activity, FileText, Clock, RefreshCw } from "lucide-react";
import { Area, AreaChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useState, useEffect } from "react";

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
  last_updated?: string;
}

type RecentPost = {
  id: number;
  title: string;
  status: string;
  date: string;
  platforms: string[];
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

export function DashboardPage({ navigate }: { navigate: (p: Page) => void }) {
  const [overviewData, setOverviewData] = useState<OverviewData | null>(null);
  const [recentPosts, setRecentPosts] = useState<RecentPost[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchOverviewData = async (forceRefresh = false) => {
    try {
      if (forceRefresh) setRefreshing(true);
      else setLoading(true);

      const userId = 1;
      const [overviewRes, postsRes] = await Promise.all([
        fetch(
          `http://127.0.0.1:8000/api/v1/analytics-v2/overview?user_id=${userId}${forceRefresh ? "&force_refresh=true" : ""}`
        ),
        fetch(`http://127.0.0.1:8000/api/v1/posts/?user_id=${userId}&limit=8`),
      ]);

      if (overviewRes.ok) {
        const data = await overviewRes.json();
        setOverviewData(data);
        setError(null);
      } else {
        setError("Failed to load analytics data");
      }

      if (postsRes.ok) {
        const posts = await postsRes.json();
        setRecentPosts(
          (Array.isArray(posts) ? posts : []).map((post: any) => ({
            id: post.id,
            title: post.title || "Untitled Post",
            status: post.status,
            date: formatPostDate(post.published_at || post.scheduled_for || post.created_at),
            platforms: Array.isArray(post.platforms)
              ? post.platforms
              : Object.keys(post.post_metadata?.platform_captions || {}),
          }))
        );
      }
    } catch (err) {
      console.error("Failed to fetch overview:", err);
      setError("Failed to connect to server");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchOverviewData();
  }, []);

  const formatNumber = (num: number): string => {
    if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
    if (num >= 1000) return `${(num / 1000).toFixed(1)}K`;
    return num.toString();
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <div className="w-8 h-8 border-4 border-[#0F766E] border-t-transparent rounded-full animate-spin mx-auto mb-3" />
          <p className="text-sm text-[#6B7280]">Loading analytics...</p>
        </div>
      </div>
    );
  }

  if (error || !overviewData) {
    return (
      <div className="flex items-center justify-center h-64">
        <Card className="p-6 text-center max-w-md">
          <div className="text-red-500 mb-2">⚠️ {error || "No data available"}</div>
          <p className="text-sm text-[#6B7280] mb-4">Unable to load analytics data</p>
          <div className="flex gap-2 justify-center">
            <Btn variant="secondary" onClick={() => fetchOverviewData()}>
              Try Again
            </Btn>
            <Btn variant="primary" onClick={() => navigate("connected-accounts")}>
              Connect Accounts
            </Btn>
          </div>
        </Card>
      </div>
    );
  }

  const engagementRate =
    overviewData.total_followers > 0
      ? ((overviewData.total_engagement / overviewData.total_followers) * 100).toFixed(1)
      : "0";

  const platformDist = Object.entries(overviewData.platforms).map(([name, accounts]) => {
    const followers = accounts.reduce((sum, a) => sum + (a.followers || 0), 0);
    return {
      name: name.charAt(0).toUpperCase() + name.slice(1),
      key: name,
      value: followers,
      color: PLATFORM_COLORS[name] || "#6B7280",
    };
  });
  const totalPlatformFollowers = platformDist.reduce((s, p) => s + p.value, 0) || 1;
  const platformPie = platformDist.map((p) => ({
    ...p,
    percent: Math.round((p.value / totalPlatformFollowers) * 100),
  }));

  const accountBars = Object.entries(overviewData.platforms).flatMap(([platform, accounts]) =>
    accounts.map((account) => ({
      name: account.username || platform,
      followers: account.followers || 0,
      platform,
    }))
  );

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-[#111827]">Dashboard</h1>
          <p className="text-sm text-[#6B7280]">
            {overviewData.last_updated &&
              `Last updated: ${new Date(overviewData.last_updated).toLocaleTimeString()}`}
          </p>
        </div>
        <Btn variant="secondary" onClick={() => fetchOverviewData(true)} disabled={refreshing}>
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
          change="All platforms combined"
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
              <h3 className="font-semibold text-[#111827]">Followers by Account</h3>
              <p className="text-sm text-[#6B7280]">Live data from connected accounts</p>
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
                  formatter={(v: number) => [formatNumber(v), "Followers"]}
                  contentStyle={{ borderRadius: "8px", border: "1px solid #E7E5E4", fontSize: "12px" }}
                />
                <Area type="monotone" dataKey="followers" stroke="#0F766E" strokeWidth={2} fill="url(#colorFollowers)" />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </Card>

        <Card className="p-6">
          <h3 className="font-semibold text-[#111827] mb-1">Platform Breakdown</h3>
          <p className="text-sm text-[#6B7280] mb-4">Share of total followers</p>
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
            {Object.entries(overviewData.platforms).length === 0 ? (
              <div className="text-center py-6">
                <p className="text-sm text-[#6B7280] mb-3">No accounts connected</p>
                <Btn variant="primary" size="sm" onClick={() => navigate("connected-accounts")}>
                  <Plus className="w-3 h-3" /> Connect Account
                </Btn>
              </div>
            ) : (
              <div className="flex flex-col gap-2">
                {Object.entries(overviewData.platforms).map(([platform, accounts]) =>
                  accounts.map((account) => (
                    <div key={account.account_id} className="flex items-center gap-2.5 py-2">
                      <PlatformLogo platform={platform} size={28} />
                      <div className="flex-1 min-w-0">
                        <p className="text-xs font-medium text-[#111827]">{account.username}</p>
                        <p className="text-[10px] text-[#9CA3AF]">
                          {formatNumber(account.followers)} followers
                        </p>
                      </div>
                      <div className="w-2 h-2 rounded-full bg-[#15803D]" />
                    </div>
                  ))
                )}
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}
