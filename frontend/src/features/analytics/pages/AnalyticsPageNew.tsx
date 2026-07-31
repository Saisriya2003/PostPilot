import { useState, useEffect, useRef } from "react";
import { Page } from "@/shared/types";
import { Btn, Card, StatCard, SectionHeader, PlatformLogo } from "@/shared/components/primitives";
import { platformDisplayName } from "@/shared/components/PlatformLogo";
import { Download, RefreshCw, TrendingUp, Eye, Activity, Users2, Video, MessageSquare, ThumbsUp, BarChart3, Calendar, Clock, TrendingDown, Minus } from "lucide-react";
import { getAuthUserId } from "@/features/auth/api";

interface ConnectedAccount {
  account_id: number;
  username: string;
  display_name: string;
}

interface OverviewData {
  platforms: {
    [key: string]: ConnectedAccount[];
  };
}

interface YouTubeAnalytics {
  channel: {
    title: string;
    subscriber_count: number;
    video_count: number;
    view_count: number;
    thumbnail: string;
  };
  videos: Array<{
    video_id: string;
    title: string;
    published_at: string;
    statistics: {
      view_count: number;
      like_count: number;
      comment_count: number;
    };
  }>;
  top_videos: Array<any>;
  recent_comments: Array<{
    author: string;
    text: string;
    like_count: number;
    published_at: string;
    video_title: string;
  }>;
  engagement_metrics: {
    total_views: number;
    total_likes: number;
    total_comments: number;
    average_views: number;
    engagement_rate: number;
  };
  last_updated?: string;
}

interface InstagramAnalytics {
  account: {
    username: string;
    followers_count: number;
    following_count: number;
    media_count: number;
    profile_picture: string;
  };
  media_posts: Array<any>;
  top_posts: Array<{
    id: string;
    caption: string;
    media_type: string;
    media_url?: string;
    thumbnail_url?: string;
    permalink: string;
    timestamp: string;
    like_count: number;
    comments_count: number;
    total_engagement?: number;
  }>;
  recent_comments: Array<{
    username: string;
    text: string;
    timestamp: string;
    media_caption: string;
  }>;
  engagement_metrics: {
    total_likes: number;
    total_comments: number;
    total_engagement: number;
    average_likes: number;
    average_comments?: number;
    average_engagement?: number;
    total_shares?: number;
    post_count: number;
  };
  permission_notice?: string | null;
  last_updated?: string;
}

export function AnalyticsPageNew({ navigate }: { navigate: (p: Page) => void }) {
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [allAccounts, setAllAccounts] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);
  
  // Selected account (from all connected accounts)
  const [selectedAccountId, setSelectedAccountId] = useState<number | null>(null);
  const [selectedAccountData, setSelectedAccountData] = useState<any>(null);
  
  // Platform-specific analytics
  const [youtubeAnalytics, setYoutubeAnalytics] = useState<YouTubeAnalytics | null>(null);
  const [instagramAnalytics, setInstagramAnalytics] = useState<InstagramAnalytics | null>(null);
  const [facebookAnalytics, setFacebookAnalytics] = useState<InstagramAnalytics | null>(null);
  const [linkedinAnalytics, setLinkedinAnalytics] = useState<InstagramAnalytics | null>(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);
  const [analyticsError, setAnalyticsError] = useState<string | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  
  // UI State for enhanced features
  const [videoSortBy, setVideoSortBy] = useState<'date' | 'views' | 'likes' | 'comments'>('views');
  const [videoFilterSearch, setVideoFilterSearch] = useState('');
  const [showAllVideos, setShowAllVideos] = useState(false);
  const fetchSeqRef = useRef(0);
  const abortRef = useRef<AbortController | null>(null);

  // Fetch all connected accounts on mount
  useEffect(() => {
    fetchAllAccounts();
  }, []);

  // Fetch analytics when account selection changes (force refresh so LinkedIn/DB posts aren't stale)
  useEffect(() => {
    if (selectedAccountId && selectedAccountData) {
      fetchAccountAnalytics(true);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedAccountId]);

  // Auto-refresh every 5 minutes when enabled
  useEffect(() => {
    if (!autoRefresh || !selectedAccountId || !selectedAccountData) return;

    const interval = setInterval(() => {
      fetchAccountAnalytics(true);
    }, 5 * 60 * 1000);

    return () => clearInterval(interval);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoRefresh, selectedAccountId]);

  const fetchAllAccounts = async () => {
    try {
      setLoading(true);
      setError(null);
      const userId = getAuthUserId();
      const response = await fetch(`http://127.0.0.1:8000/api/v1/social-accounts/?user_id=${userId}`);

      if (response.ok) {
        const accounts = await response.json();
        setAllAccounts(accounts);

        // Auto-select first account
        if (accounts.length > 0) {
          setSelectedAccountId(accounts[0].id);
          setSelectedAccountData(accounts[0]);
        }
      } else {
        setError('Failed to load accounts');
      }
    } catch (error) {
      console.error('Failed to fetch accounts:', error);
      setError('Network error - check if backend is running');
    } finally {
      setLoading(false);
    }
  };

  const parseErrorDetail = (payload: any): string => {
    const detail = payload?.detail;
    if (!detail) return 'Failed to load analytics';
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) {
      return detail.map((d) => d?.msg || JSON.stringify(d)).join('; ');
    }
    return String(detail);
  };

  const fetchAccountAnalytics = async (forceRefresh = false) => {
    if (!selectedAccountId || !selectedAccountData) return;

    const provider = String(selectedAccountData.provider || '').toLowerCase();
    const accountId = selectedAccountId;
    const seq = ++fetchSeqRef.current;

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    try {
      if (forceRefresh) setRefreshing(true);
      else setAnalyticsLoading(true);
      setAnalyticsError(null);

      const response = await fetch(
        `http://127.0.0.1:8000/api/v1/analytics-v2/${provider}/${accountId}${
          forceRefresh ? '?force_refresh=true' : ''
        }`,
        { signal: controller.signal }
      );

      if (seq !== fetchSeqRef.current) return;

      if (response.ok) {
        const data = await response.json();
        if (seq !== fetchSeqRef.current) return;

        if (provider === 'youtube') {
          setYoutubeAnalytics(data);
          setInstagramAnalytics(null);
          setFacebookAnalytics(null);
          setLinkedinAnalytics(null);
        } else if (provider === 'instagram') {
          setInstagramAnalytics(data);
          setYoutubeAnalytics(null);
          setFacebookAnalytics(null);
          setLinkedinAnalytics(null);
        } else if (provider === 'facebook') {
          setFacebookAnalytics(data);
          setYoutubeAnalytics(null);
          setInstagramAnalytics(null);
          setLinkedinAnalytics(null);
        } else if (provider === 'linkedin') {
          setLinkedinAnalytics(data);
          setYoutubeAnalytics(null);
          setInstagramAnalytics(null);
          setFacebookAnalytics(null);
        } else {
          setYoutubeAnalytics(null);
          setInstagramAnalytics(null);
          setFacebookAnalytics(null);
          setLinkedinAnalytics(null);
        }

        setAnalyticsError(null);
        setLastUpdated(new Date());
      } else {
        let message = 'Failed to load analytics';
        try {
          message = parseErrorDetail(await response.json());
        } catch {
          /* ignore */
        }
        if (seq === fetchSeqRef.current) {
          setAnalyticsError(message);
        }
      }
    } catch (error: any) {
      if (error?.name === 'AbortError') return;
      console.error('Failed to fetch analytics:', error);
      if (seq === fetchSeqRef.current) {
        setAnalyticsError('Network error - check if backend is running');
      }
    } finally {
      if (seq === fetchSeqRef.current) {
        setAnalyticsLoading(false);
        setRefreshing(false);
      }
    }
  };

  const handleAccountChange = (accountId: number) => {
    const account = allAccounts.find((acc) => acc.id === accountId);
    if (account) {
      setSelectedAccountId(accountId);
      setSelectedAccountData(account);
      setYoutubeAnalytics(null);
      setInstagramAnalytics(null);
      setFacebookAnalytics(null);
      setLinkedinAnalytics(null);
      setAnalyticsError(null);
    }
  };

  const formatNumber = (num: number): string => {
    if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
    if (num >= 1000) return `${(num / 1000).toFixed(1)}K`;
    return num.toString();
  };

  const formatDate = (dateString: string): string => {
    return new Date(dateString).toLocaleDateString();
  };

  const getEngagementLevel = (rate: number): { label: string; color: string; icon: any } => {
    if (rate >= 5) return { label: "Excellent", color: "#10B981", icon: TrendingUp };
    if (rate >= 3) return { label: "Good", color: "#0F766E", icon: TrendingUp };
    if (rate >= 1) return { label: "Fair", color: "#F59E0B", icon: Minus };
    return { label: "Low", color: "#EF4444", icon: TrendingDown };
  };

  const getPerformanceScore = (video: any, avgViews: number): number => {
    const viewScore = (video.statistics.view_count / avgViews) * 50;
    const engagementRate = video.statistics.view_count > 0 
      ? ((video.statistics.like_count + video.statistics.comment_count) / video.statistics.view_count * 100)
      : 0;
    const engagementScore = Math.min(engagementRate * 10, 50);
    return Math.round(viewScore + engagementScore);
  };

  const getDaysAgo = (dateString: string): string => {
    const date = new Date(dateString);
    const now = new Date();
    const diffTime = Math.abs(now.getTime() - date.getTime());
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    
    if (diffDays === 0) return 'Today';
    if (diffDays === 1) return '1 day ago';
    if (diffDays < 7) return `${diffDays} days ago`;
    if (diffDays < 30) return `${Math.floor(diffDays / 7)} weeks ago`;
    if (diffDays < 365) return `${Math.floor(diffDays / 30)} months ago`;
    return `${Math.floor(diffDays / 365)} years ago`;
  };

  const getInstagramPreviewUrl = (post: {
    media_type?: string;
    media_url?: string;
    thumbnail_url?: string;
  }) => {
    const type = (post.media_type || "").toUpperCase();
    if (type === "VIDEO" || type === "REELS") {
      return post.thumbnail_url || post.media_url || "";
    }
    return post.thumbnail_url || post.media_url || "";
  };

  const truncateText = (text: string, max = 90) => {
    const clean = (text || "").replace(/\s+/g, " ").trim();
    if (!clean) return "No caption";
    return clean.length > max ? `${clean.slice(0, max).trim()}…` : clean;
  };

  const sortVideos = (videos: any[]) => {
    const sorted = [...videos];
    switch (videoSortBy) {
      case 'views':
        return sorted.sort((a, b) => b.statistics.view_count - a.statistics.view_count);
      case 'likes':
        return sorted.sort((a, b) => b.statistics.like_count - a.statistics.like_count);
      case 'comments':
        return sorted.sort((a, b) => b.statistics.comment_count - a.statistics.comment_count);
      case 'date':
        return sorted.sort((a, b) => new Date(b.published_at).getTime() - new Date(a.published_at).getTime());
      default:
        return sorted;
    }
  };

  const filterVideos = (videos: any[]) => {
    if (!videoFilterSearch.trim()) return videos;
    return videos.filter(v => 
      v.title.toLowerCase().includes(videoFilterSearch.toLowerCase())
    );
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <div className="w-8 h-8 border-4 border-[#0F766E] border-t-transparent rounded-full animate-spin mx-auto mb-3" />
          <p className="text-sm text-[#6B7280]">Loading connected accounts...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-64">
        <Card className="p-6 text-center max-w-md">
          <div className="text-red-500 mb-2">⚠️ {error}</div>
          <p className="text-sm text-[#6B7280] mb-4">
            Please check your backend connection and try again
          </p>
          <Btn variant="primary" onClick={() => fetchAllAccounts()}>
            Retry
          </Btn>
        </Card>
      </div>
    );
  }

  if (!allAccounts || allAccounts.length === 0) {
    return (
      <div className="flex items-center justify-center h-64">
        <Card className="p-6 text-center max-w-md">
          <div className="text-[#6B7280] mb-2">No connected accounts</div>
          <p className="text-sm text-[#9CA3AF] mb-4">
            Connect your social media accounts to view detailed analytics
          </p>
          <Btn variant="primary" onClick={() => navigate("connected-accounts")}>
            Connect Accounts
          </Btn>
        </Card>
      </div>
    );
  }

  const currentProvider = selectedAccountData?.provider || '';

  return (
    <div>
      <SectionHeader
        title="Analytics"
        description={`Viewing analytics for ${allAccounts.length} connected ${allAccounts.length === 1 ? 'account' : 'accounts'}`}
        action={
          <div className="flex gap-2 items-center">
            <div className="flex items-center gap-2 mr-2">
              <label className="flex items-center gap-2 text-sm text-[#6B7280] cursor-pointer">
                <input
                  type="checkbox"
                  checked={autoRefresh}
                  onChange={(e) => setAutoRefresh(e.target.checked)}
                  className="w-4 h-4 text-[#0F766E] border-[#E7E5E4] rounded focus:ring-[#0F766E]"
                />
                <span>Auto-refresh (5 min)</span>
              </label>
              {lastUpdated && (
                <span className="text-xs text-[#9CA3AF]">
                  Updated: {lastUpdated.toLocaleTimeString()}
                </span>
              )}
            </div>
            <Btn 
              variant="secondary" 
              size="sm"
              onClick={() => fetchAccountAnalytics(true)}
              disabled={refreshing}
            >
              <RefreshCw className={`w-4 h-4 ${refreshing ? 'animate-spin' : ''}`} />
              {refreshing ? 'Refreshing...' : 'Refresh'}
            </Btn>
            <Btn variant="secondary" size="sm">
              <Download className="w-4 h-4" /> Export
            </Btn>
          </div>
        }
      />

      {/* Dropdown Account Selector */}
      <Card className="p-6 mb-6">
        <label className="block text-sm font-medium text-[#111827] mb-3">
          Select Account to View Analytics
        </label>
        <select
          className="w-full md:w-96 text-base border-2 border-[#E7E5E4] rounded-xl px-4 py-3 text-[#111827] bg-white focus:outline-none focus:ring-2 focus:ring-[#0F766E] focus:border-[#0F766E] transition-all"
          value={selectedAccountId || ''}
          onChange={(e) => handleAccountChange(Number(e.target.value))}
        >
          {allAccounts.map((account) => (
            <option key={account.id} value={account.id}>
              {platformDisplayName(account.provider)} - {account.username} ({formatNumber(account.followers_count)} {account.provider === 'youtube' ? 'subscribers' : 'followers'})
            </option>
          ))}
        </select>
        {selectedAccountData && (
          <div className="mt-3 flex items-center gap-2 text-sm text-[#6B7280]">
            <PlatformLogo platform={selectedAccountData.provider} size={22} />
            Viewing {platformDisplayName(selectedAccountData.provider)} analytics
          </div>
        )}
      </Card>

      {/* Analytics Content */}
      {analyticsError ? (
        <Card className="p-8 text-center">
          <div className="text-red-500 mb-3 text-lg">⚠️ Failed to Load Analytics</div>
          <p className="text-sm text-[#6B7280] mb-4">{analyticsError}</p>
          {analyticsError.includes('expired') || analyticsError.includes('revoked') ? (
            <div className="space-y-3">
              <p className="text-sm text-[#9CA3AF]">
                Your OAuth token has expired. Please reconnect your account.
              </p>
              <Btn variant="primary" onClick={() => navigate("connected-accounts")}>
                Go to Connected Accounts
              </Btn>
            </div>
          ) : (
            <Btn variant="secondary" onClick={() => fetchAccountAnalytics(true)}>
              Try Again
            </Btn>
          )}
        </Card>
      ) : analyticsLoading ? (
        <div className="flex items-center justify-center h-64">
          <div className="text-center">
            <div className="w-8 h-8 border-4 border-[#0F766E] border-t-transparent rounded-full animate-spin mx-auto mb-3" />
            <p className="text-sm text-[#6B7280]">Loading {currentProvider} analytics...</p>
            <p className="text-xs text-[#9CA3AF] mt-2">This may take a few seconds</p>
          </div>
        </div>
      ) : (
        <>
          {/* YouTube Analytics */}
          {currentProvider === 'youtube' && youtubeAnalytics && (
            <div className="flex flex-col gap-6">
              <Card className="p-5">
                <div className="flex flex-wrap items-center gap-4">
                  <PlatformLogo platform="youtube" size={48} />
                  <div className="min-w-0">
                    <p className="text-base font-semibold text-[#111827]">
                      {youtubeAnalytics.channel.title}
                    </p>
                    <p className="text-sm text-[#6B7280]">
                      YouTube channel overview · {youtubeAnalytics.videos.length} videos analyzed
                    </p>
                  </div>
                </div>
              </Card>

              {/* Channel Stats */}
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                <StatCard
                  label="Subscribers"
                  value={formatNumber(youtubeAnalytics.channel.subscriber_count)}
                  change={`${youtubeAnalytics.channel.title}`}
                  icon={Users2}
                />
                <StatCard
                  label="Total Views"
                  value={formatNumber(youtubeAnalytics.channel.view_count)}
                  change="All time"
                  icon={Eye}
                />
                <StatCard
                  label="Videos"
                  value={formatNumber(youtubeAnalytics.channel.video_count)}
                  change="Published"
                  icon={Video}
                />
                <StatCard
                  label="Engagement Rate"
                  value={`${youtubeAnalytics.engagement_metrics.engagement_rate}%`}
                  change="Likes + Comments / Views"
                  icon={Activity}
                />
              </div>

              {/* All Videos with Individual View Counts */}
              <Card className="p-6">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h3 className="font-semibold text-[#111827]">All Videos ({youtubeAnalytics.videos.length})</h3>
                    <p className="text-sm text-[#6B7280]">Complete list with individual metrics</p>
                  </div>
                </div>
                <div className="space-y-2">
                  {youtubeAnalytics.videos.map((video, idx) => (
                    <div key={video.video_id} className="flex items-center gap-4 p-4 border border-[#E7E5E4] rounded-lg hover:border-[#0F766E] transition-colors">
                      <div className="flex items-center justify-center w-8 h-8 bg-[#F3F4F6] rounded-full text-sm font-medium text-[#6B7280]">
                        {idx + 1}
                      </div>
                      {video.thumbnail && (
                        <img 
                          src={video.thumbnail} 
                          alt={video.title}
                          className="w-32 h-20 object-cover rounded"
                        />
                      )}
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-[#111827] mb-1 truncate">{video.title}</p>
                        <p className="text-xs text-[#6B7280] mb-2">{formatDate(video.published_at)}</p>
                        <div className="flex gap-6 text-sm">
                          <div className="flex items-center gap-1">
                            <Eye className="w-4 h-4 text-[#6B7280]" />
                            <span className="font-semibold text-[#111827]">{formatNumber(video.statistics.view_count)}</span>
                            <span className="text-[#9CA3AF]">views</span>
                          </div>
                          <div className="flex items-center gap-1">
                            <Activity className="w-4 h-4 text-[#6B7280]" />
                            <span className="font-semibold text-[#111827]">{formatNumber(video.statistics.like_count)}</span>
                            <span className="text-[#9CA3AF]">likes</span>
                          </div>
                          <div className="flex items-center gap-1">
                            <MessageSquare className="w-4 h-4 text-[#6B7280]" />
                            <span className="font-semibold text-[#111827]">{formatNumber(video.statistics.comment_count)}</span>
                            <span className="text-[#9CA3AF]">comments</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>

              {/* Top Videos */}
              <Card className="p-6">
                <h3 className="font-semibold text-[#111827] mb-4">Top 10 Performing Videos</h3>
                <div className="grid grid-cols-2 gap-4">
                  {youtubeAnalytics.top_videos.slice(0, 10).map((video) => (
                    <div key={video.video_id} className="flex items-start gap-3 p-4 border border-[#E7E5E4] rounded-lg hover:border-[#0F766E] transition-colors">
                      <img 
                        src={video.thumbnail} 
                        alt={video.title}
                        className="w-24 h-16 object-cover rounded flex-shrink-0"
                      />
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-sm text-[#111827] mb-1 line-clamp-2">{video.title}</p>
                        <div className="flex gap-3 text-xs text-[#6B7280]">
                          <span>{formatNumber(video.statistics.view_count)} views</span>
                          <span>{formatNumber(video.statistics.like_count)} likes</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>

              {/* Recent Comments */}
              <Card className="p-6">
                <h3 className="font-semibold text-[#111827] mb-4">Recent Comments</h3>
                <div className="space-y-3">
                  {youtubeAnalytics.recent_comments.slice(0, 15).map((comment, idx) => (
                    <div key={idx} className="p-4 bg-[#F9FAFB] rounded-lg">
                      <div className="flex items-start justify-between mb-2">
                        <p className="font-medium text-sm text-[#111827]">{comment.author}</p>
                        <span className="text-xs text-[#6B7280]">{formatDate(comment.published_at)}</span>
                      </div>
                      <p className="text-sm text-[#6B7280] mb-1">{comment.text}</p>
                      <div className="flex items-center gap-2 text-xs text-[#9CA3AF]">
                        <span>On: {comment.video_title}</span>
                        <span>·</span>
                        <span>{comment.like_count} likes</span>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          )}

          {/* Instagram Analytics */}
          {currentProvider === 'instagram' && instagramAnalytics && (
            <div className="flex flex-col gap-6">
              {/* Account summary */}
              <Card className="p-5">
                <div className="flex flex-wrap items-center gap-4">
                  <PlatformLogo platform="instagram" size={48} />
                  <div className="min-w-0">
                    <p className="text-base font-semibold text-[#111827]">
                      @{instagramAnalytics.account.username}
                    </p>
                    <p className="text-sm text-[#6B7280]">
                      Instagram account overview · last {instagramAnalytics.engagement_metrics.post_count || 0} posts analyzed
                    </p>
                  </div>
                  {instagramAnalytics.last_updated && (
                    <p className="ml-auto text-xs text-[#9CA3AF]">
                      Updated {new Date(instagramAnalytics.last_updated).toLocaleString()}
                    </p>
                  )}
                </div>
              </Card>

              {/* Clear labeled metrics */}
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                {[
                  {
                    label: "Followers",
                    value: formatNumber(instagramAnalytics.account.followers_count),
                    hint: "People following this account",
                    icon: Users2,
                  },
                  {
                    label: "Posts",
                    value: formatNumber(instagramAnalytics.account.media_count),
                    hint: "Total published media",
                    icon: Video,
                  },
                  {
                    label: "Total likes",
                    value: formatNumber(instagramAnalytics.engagement_metrics.total_likes),
                    hint: "Across analyzed posts",
                    icon: ThumbsUp,
                  },
                  {
                    label: "Total comments",
                    value: formatNumber(instagramAnalytics.engagement_metrics.total_comments),
                    hint: "Across analyzed posts",
                    icon: MessageSquare,
                  },
                ].map((metric) => (
                  <Card key={metric.label} className="p-5">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className="text-xs font-semibold uppercase tracking-wide text-[#6B7280]">
                          {metric.label}
                        </p>
                        <p className="mt-2 text-3xl font-semibold text-[#111827] tracking-tight">
                          {metric.value}
                        </p>
                        <p className="mt-1 text-xs text-[#9CA3AF]">{metric.hint}</p>
                      </div>
                      <div className="w-10 h-10 rounded-xl bg-[#FCE7F3] flex items-center justify-center shrink-0">
                        <metric.icon className="w-5 h-5 text-[#E1306C]" />
                      </div>
                    </div>
                  </Card>
                ))}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <Card className="p-5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#6B7280]">Total engagement</p>
                  <p className="mt-2 text-2xl font-semibold text-[#111827]">
                    {formatNumber(instagramAnalytics.engagement_metrics.total_engagement)}
                  </p>
                  <p className="mt-1 text-xs text-[#9CA3AF]">Likes + comments on analyzed posts</p>
                </Card>
                <Card className="p-5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#6B7280]">Avg likes / post</p>
                  <p className="mt-2 text-2xl font-semibold text-[#111827]">
                    {formatNumber(instagramAnalytics.engagement_metrics.average_likes)}
                  </p>
                  <p className="mt-1 text-xs text-[#9CA3AF]">Mean likes per post</p>
                </Card>
                <Card className="p-5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#6B7280]">Following</p>
                  <p className="mt-2 text-2xl font-semibold text-[#111827]">
                    {formatNumber(instagramAnalytics.account.following_count)}
                  </p>
                  <p className="mt-1 text-xs text-[#9CA3AF]">Accounts this profile follows</p>
                </Card>
              </div>

              {/* Top Posts */}
              <Card className="p-6">
                <div className="mb-4">
                  <h3 className="font-semibold text-[#111827]">Top performing posts</h3>
                  <p className="text-sm text-[#6B7280]">
                    Ranked by likes + comments from the last 30 days
                  </p>
                </div>
                {instagramAnalytics.top_posts.length === 0 ? (
                  <p className="text-sm text-[#6B7280]">No recent posts found for this account.</p>
                ) : (
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                    {instagramAnalytics.top_posts.slice(0, 9).map((post, index) => {
                      const previewUrl = getInstagramPreviewUrl(post);
                      const engagement =
                        post.total_engagement ??
                        (post.like_count || 0) + (post.comments_count || 0);
                      const typeLabel =
                        (post.media_type || "POST").charAt(0) +
                        (post.media_type || "POST").slice(1).toLowerCase();

                      return (
                        <a
                          key={post.id}
                          href={post.permalink || undefined}
                          target="_blank"
                          rel="noreferrer"
                          className="group rounded-xl border border-[#E7E5E4] overflow-hidden bg-white hover:border-[#E1306C]/50 hover:shadow-sm transition-all"
                        >
                          <div className="relative aspect-[4/5] bg-[#F3F4F6]">
                            {previewUrl ? (
                              <img
                                src={previewUrl}
                                alt=""
                                className="w-full h-full object-cover"
                                loading="lazy"
                                referrerPolicy="no-referrer"
                                onError={(e) => {
                                  (e.currentTarget as HTMLImageElement).style.display = "none";
                                }}
                              />
                            ) : (
                              <div className="w-full h-full flex items-center justify-center text-[#9CA3AF]">
                                <Video className="w-8 h-8" />
                              </div>
                            )}
                            <div className="absolute inset-0 bg-gradient-to-t from-black/55 via-transparent to-transparent pointer-events-none" />
                            <span className="absolute top-2 left-2 rounded-md bg-black/70 px-2 py-0.5 text-[10px] font-semibold text-white">
                              #{index + 1}
                            </span>
                            <span className="absolute top-2 right-2 rounded-md bg-black/70 px-2 py-0.5 text-[10px] font-semibold uppercase text-white">
                              {typeLabel}
                            </span>
                            <div className="absolute bottom-2 left-2 right-2 flex items-center justify-between text-xs font-medium text-white">
                              <span>{formatNumber(post.like_count || 0)} likes</span>
                              <span>{formatNumber(post.comments_count || 0)} comments</span>
                            </div>
                          </div>
                          <div className="p-3 space-y-2">
                            <p className="text-sm text-[#111827] leading-snug min-h-[2.5rem]">
                              {truncateText(post.caption, 100)}
                            </p>
                            <div className="flex items-center justify-between text-xs text-[#6B7280]">
                              <span>{post.timestamp ? getDaysAgo(post.timestamp) : "—"}</span>
                              <span className="font-medium text-[#111827]">
                                {formatNumber(engagement)} engagement
                              </span>
                            </div>
                          </div>
                        </a>
                      );
                    })}
                  </div>
                )}
              </Card>

              {/* Recent Comments */}
              <Card className="p-6">
                <h3 className="font-semibold text-[#111827] mb-1 flex items-center gap-2">
                  <MessageSquare className="w-5 h-5" />
                  Recent comments
                </h3>
                <p className="text-sm text-[#6B7280] mb-4">Latest audience replies on your posts</p>
                {instagramAnalytics.recent_comments.length === 0 ? (
                  <p className="text-sm text-[#6B7280]">No recent comments available.</p>
                ) : (
                  <div className="space-y-3">
                    {instagramAnalytics.recent_comments.slice(0, 10).map((comment, idx) => (
                      <div key={idx} className="p-4 bg-[#F9FAFB] rounded-lg">
                        <div className="flex items-start justify-between mb-2 gap-3">
                          <p className="font-medium text-sm text-[#111827]">@{comment.username}</p>
                          <span className="text-xs text-[#6B7280] shrink-0">
                            {comment.timestamp ? formatDate(comment.timestamp) : ""}
                          </span>
                        </div>
                        <p className="text-sm text-[#374151] mb-2">{comment.text}</p>
                        {comment.media_caption ? (
                          <p className="text-xs text-[#9CA3AF]">
                            On post: {truncateText(comment.media_caption, 70)}
                          </p>
                        ) : null}
                      </div>
                    ))}
                  </div>
                )}
              </Card>
            </div>
          )}

          {/* Facebook Analytics */}
          {currentProvider === 'facebook' && facebookAnalytics && (
            <div className="flex flex-col gap-6">
              <Card className="p-5">
                <div className="flex flex-wrap items-center gap-4">
                  {facebookAnalytics.account.profile_picture ? (
                    <img
                      src={facebookAnalytics.account.profile_picture}
                      alt=""
                      className="w-12 h-12 rounded-full object-cover"
                      referrerPolicy="no-referrer"
                    />
                  ) : (
                    <PlatformLogo platform="facebook" size={48} />
                  )}
                  <div className="min-w-0">
                    <p className="text-base font-semibold text-[#111827]">
                      {facebookAnalytics.account.username || "Facebook Page"}
                    </p>
                    <p className="text-sm text-[#6B7280]">
                      Facebook page overview · {facebookAnalytics.engagement_metrics.post_count || facebookAnalytics.top_posts?.length || 0} posts analyzed
                    </p>
                  </div>
                  {facebookAnalytics.last_updated && (
                    <p className="ml-auto text-xs text-[#9CA3AF]">
                      Updated {new Date(facebookAnalytics.last_updated).toLocaleString()}
                    </p>
                  )}
                </div>
              </Card>

              <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                {[
                  {
                    label: "Followers",
                    value: formatNumber(facebookAnalytics.account.followers_count),
                    hint: "Page followers / fans",
                    icon: Users2,
                  },
                  {
                    label: "Posts",
                    value: formatNumber(facebookAnalytics.account.media_count || facebookAnalytics.engagement_metrics.post_count),
                    hint: "Analyzed published posts",
                    icon: Video,
                  },
                  {
                    label: "Total reactions",
                    value: formatNumber(facebookAnalytics.engagement_metrics.total_likes),
                    hint: "Across analyzed posts",
                    icon: ThumbsUp,
                  },
                  {
                    label: "Total comments",
                    value: formatNumber(facebookAnalytics.engagement_metrics.total_comments),
                    hint: "Across analyzed posts",
                    icon: MessageSquare,
                  },
                ].map((metric) => (
                  <Card key={metric.label} className="p-5">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className="text-xs font-semibold uppercase tracking-wide text-[#6B7280]">
                          {metric.label}
                        </p>
                        <p className="mt-2 text-3xl font-semibold text-[#111827] tracking-tight">
                          {metric.value}
                        </p>
                        <p className="mt-1 text-xs text-[#9CA3AF]">{metric.hint}</p>
                      </div>
                      <div className="w-10 h-10 rounded-xl bg-[#EFF6FF] flex items-center justify-center shrink-0">
                        <metric.icon className="w-5 h-5 text-[#1877F2]" />
                      </div>
                    </div>
                  </Card>
                ))}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <Card className="p-5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#6B7280]">Total engagement</p>
                  <p className="mt-2 text-2xl font-semibold text-[#111827]">
                    {formatNumber(facebookAnalytics.engagement_metrics.total_engagement)}
                  </p>
                  <p className="mt-1 text-xs text-[#9CA3AF]">Reactions + comments + shares</p>
                </Card>
                <Card className="p-5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#6B7280]">Avg reactions / post</p>
                  <p className="mt-2 text-2xl font-semibold text-[#111827]">
                    {formatNumber(facebookAnalytics.engagement_metrics.average_likes)}
                  </p>
                  <p className="mt-1 text-xs text-[#9CA3AF]">Mean reactions per post</p>
                </Card>
                <Card className="p-5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#6B7280]">Shares</p>
                  <p className="mt-2 text-2xl font-semibold text-[#111827]">
                    {formatNumber((facebookAnalytics.engagement_metrics as any).total_shares || 0)}
                  </p>
                  <p className="mt-1 text-xs text-[#9CA3AF]">Total shares on analyzed posts</p>
                </Card>
              </div>

              <Card className="p-6">
                <div className="mb-4">
                  <h3 className="font-semibold text-[#111827]">Top performing posts</h3>
                  <p className="text-sm text-[#6B7280]">
                    Ranked by reactions + comments + shares from the last 30 days
                  </p>
                </div>
                {facebookAnalytics.top_posts.length === 0 ? (
                  <p className="text-sm text-[#6B7280]">No recent posts found for this page.</p>
                ) : (
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                    {facebookAnalytics.top_posts.slice(0, 9).map((post, index) => {
                      const previewUrl = post.thumbnail_url || post.media_url || "";
                      const engagement =
                        post.total_engagement ??
                        (post.like_count || 0) + (post.comments_count || 0);
                      return (
                        <a
                          key={post.id}
                          href={post.permalink || undefined}
                          target="_blank"
                          rel="noreferrer"
                          className="group rounded-xl border border-[#E7E5E4] overflow-hidden bg-white hover:border-[#1877F2]/50 hover:shadow-sm transition-all"
                        >
                          <div className="relative aspect-[4/5] bg-[#F3F4F6]">
                            {previewUrl ? (
                              <img
                                src={previewUrl}
                                alt=""
                                className="w-full h-full object-cover"
                                loading="lazy"
                                referrerPolicy="no-referrer"
                                onError={(e) => {
                                  (e.currentTarget as HTMLImageElement).style.display = "none";
                                }}
                              />
                            ) : (
                              <div className="w-full h-full flex items-center justify-center text-[#9CA3AF]">
                                <Video className="w-8 h-8" />
                              </div>
                            )}
                            <div className="absolute inset-0 bg-gradient-to-t from-black/55 via-transparent to-transparent pointer-events-none" />
                            <span className="absolute top-2 left-2 rounded-md bg-black/70 px-2 py-0.5 text-[10px] font-semibold text-white">
                              #{index + 1}
                            </span>
                            <div className="absolute bottom-2 left-2 right-2 flex items-center justify-between text-xs font-medium text-white">
                              <span>{formatNumber(post.like_count || 0)} reactions</span>
                              <span>{formatNumber(post.comments_count || 0)} comments</span>
                            </div>
                          </div>
                          <div className="p-3 space-y-2">
                            <p className="text-sm text-[#111827] leading-snug min-h-[2.5rem]">
                              {truncateText(post.caption, 100)}
                            </p>
                            <div className="flex items-center justify-between text-xs text-[#6B7280]">
                              <span>{post.timestamp ? getDaysAgo(post.timestamp) : "—"}</span>
                              <span className="font-medium text-[#111827]">
                                {formatNumber(engagement)} engagement
                              </span>
                            </div>
                          </div>
                        </a>
                      );
                    })}
                  </div>
                )}
              </Card>

              <Card className="p-6">
                <h3 className="font-semibold text-[#111827] mb-1 flex items-center gap-2">
                  <MessageSquare className="w-5 h-5" />
                  Recent comments
                </h3>
                <p className="text-sm text-[#6B7280] mb-4">Latest audience replies on your page posts</p>
                {facebookAnalytics.recent_comments.length === 0 ? (
                  <p className="text-sm text-[#6B7280]">No recent comments available.</p>
                ) : (
                  <div className="space-y-3">
                    {facebookAnalytics.recent_comments.slice(0, 10).map((comment, idx) => (
                      <div key={idx} className="p-4 bg-[#F9FAFB] rounded-lg">
                        <div className="flex items-start justify-between mb-2 gap-3">
                          <p className="font-medium text-sm text-[#111827]">{comment.username}</p>
                          <span className="text-xs text-[#6B7280] shrink-0">
                            {comment.timestamp ? formatDate(comment.timestamp) : ""}
                          </span>
                        </div>
                        <p className="text-sm text-[#374151] mb-2">{comment.text}</p>
                        {comment.media_caption ? (
                          <p className="text-xs text-[#9CA3AF]">
                            On post: {truncateText(comment.media_caption, 70)}
                          </p>
                        ) : null}
                      </div>
                    ))}
                  </div>
                )}
              </Card>
            </div>
          )}

          {currentProvider === 'facebook' && !analyticsLoading && !facebookAnalytics && !analyticsError && (
            <Card className="p-8 text-center">
              <p className="text-sm text-[#6B7280]">Loading Facebook analytics…</p>
            </Card>
          )}

          {/* LinkedIn Analytics */}
          {currentProvider === 'linkedin' && linkedinAnalytics && (() => {
            const liPosts =
              (linkedinAnalytics.top_posts?.length
                ? linkedinAnalytics.top_posts
                : linkedinAnalytics.media_posts) || [];
            const liPostCount =
              liPosts.length ||
              linkedinAnalytics.engagement_metrics?.post_count ||
              linkedinAnalytics.account?.media_count ||
              0;
            return (
            <div className="flex flex-col gap-6">
              {linkedinAnalytics.permission_notice && (
                <div className="rounded-lg border border-[#BFDBFE] bg-[#EFF6FF] px-4 py-3 text-sm text-[#1D4ED8]">
                  {linkedinAnalytics.permission_notice}
                </div>
              )}
              <Card className="p-5">
                <div className="flex flex-wrap items-center gap-4">
                  {linkedinAnalytics.account.profile_picture ? (
                    <img
                      src={linkedinAnalytics.account.profile_picture}
                      alt=""
                      className="w-12 h-12 rounded-full object-cover"
                      referrerPolicy="no-referrer"
                    />
                  ) : (
                    <PlatformLogo platform="linkedin" size={48} />
                  )}
                  <div className="min-w-0">
                    <p className="text-base font-semibold text-[#111827]">
                      {linkedinAnalytics.account.username || "LinkedIn"}
                    </p>
                    <p className="text-sm text-[#6B7280]">
                      LinkedIn overview · {liPostCount} posts analyzed
                    </p>
                  </div>
                  {linkedinAnalytics.last_updated && (
                    <p className="ml-auto text-xs text-[#9CA3AF]">
                      Updated {new Date(linkedinAnalytics.last_updated).toLocaleString()}
                    </p>
                  )}
                </div>
              </Card>

              <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                {[
                  {
                    label: "Followers",
                    value: formatNumber(linkedinAnalytics.account.followers_count || 0),
                    hint: "Not provided by LinkedIn for member accounts",
                    icon: Users2,
                  },
                  {
                    label: "Posts",
                    value: formatNumber(liPostCount),
                    hint: "Posts published from PostPilot",
                    icon: Video,
                  },
                  {
                    label: "Total reactions",
                    value: formatNumber(linkedinAnalytics.engagement_metrics?.total_likes || 0),
                    hint: "May be 0 without LinkedIn analytics access",
                    icon: ThumbsUp,
                  },
                  {
                    label: "Total comments",
                    value: formatNumber(linkedinAnalytics.engagement_metrics?.total_comments || 0),
                    hint: "May be 0 without LinkedIn analytics access",
                    icon: MessageSquare,
                  },
                ].map((metric) => (
                  <Card key={metric.label} className="p-5">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className="text-xs font-semibold uppercase tracking-wide text-[#6B7280]">
                          {metric.label}
                        </p>
                        <p className="mt-2 text-3xl font-semibold text-[#111827] tracking-tight">
                          {metric.value}
                        </p>
                        <p className="mt-1 text-xs text-[#9CA3AF]">{metric.hint}</p>
                      </div>
                      <div className="w-10 h-10 rounded-xl bg-[#EFF6FF] flex items-center justify-center shrink-0">
                        <metric.icon className="w-5 h-5 text-[#0A66C2]" />
                      </div>
                    </div>
                  </Card>
                ))}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <Card className="p-5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#6B7280]">Total engagement</p>
                  <p className="mt-2 text-2xl font-semibold text-[#111827]">
                    {formatNumber(linkedinAnalytics.engagement_metrics.total_engagement)}
                  </p>
                  <p className="mt-1 text-xs text-[#9CA3AF]">Reactions + comments + shares</p>
                </Card>
                <Card className="p-5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#6B7280]">Avg reactions / post</p>
                  <p className="mt-2 text-2xl font-semibold text-[#111827]">
                    {formatNumber(linkedinAnalytics.engagement_metrics.average_likes)}
                  </p>
                  <p className="mt-1 text-xs text-[#9CA3AF]">Mean reactions per post</p>
                </Card>
                <Card className="p-5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#6B7280]">Shares</p>
                  <p className="mt-2 text-2xl font-semibold text-[#111827]">
                    {formatNumber(linkedinAnalytics.engagement_metrics.total_shares || 0)}
                  </p>
                  <p className="mt-1 text-xs text-[#9CA3AF]">Total shares on analyzed posts</p>
                </Card>
              </div>

              <Card className="p-6">
                <div className="mb-4">
                  <h3 className="font-semibold text-[#111827]">Top performing posts</h3>
                  <p className="text-sm text-[#6B7280]">
                    Ranked by reactions + comments + shares from the last 30 days
                  </p>
                </div>
                {liPosts.length === 0 ? (
                  <p className="text-sm text-[#6B7280]">
                    No posts found yet. Publish to LinkedIn from PostPilot to see analytics here.
                  </p>
                ) : (
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                    {liPosts.slice(0, 9).map((post, index) => {
                      const previewUrl = post.thumbnail_url || post.media_url || "";
                      const engagement =
                        post.total_engagement ??
                        (post.like_count || 0) + (post.comments_count || 0);
                      return (
                        <a
                          key={post.id}
                          href={post.permalink || undefined}
                          target="_blank"
                          rel="noreferrer"
                          className="group rounded-xl border border-[#E7E5E4] overflow-hidden bg-white hover:border-[#0A66C2]/50 hover:shadow-sm transition-all"
                        >
                          <div className="relative aspect-[4/5] bg-[#F3F4F6]">
                            {previewUrl ? (
                              <img
                                src={previewUrl}
                                alt=""
                                className="w-full h-full object-cover"
                                loading="lazy"
                                referrerPolicy="no-referrer"
                                onError={(e) => {
                                  (e.currentTarget as HTMLImageElement).style.display = "none";
                                }}
                              />
                            ) : (
                              <div className="w-full h-full flex items-center justify-center text-[#9CA3AF]">
                                <PlatformLogo platform="linkedin" size={40} />
                              </div>
                            )}
                            <div className="absolute inset-0 bg-gradient-to-t from-black/55 via-transparent to-transparent pointer-events-none" />
                            <span className="absolute top-2 left-2 rounded-md bg-black/70 px-2 py-0.5 text-[10px] font-semibold text-white">
                              #{index + 1}
                            </span>
                            <div className="absolute bottom-2 left-2 right-2 flex items-center justify-between text-xs font-medium text-white">
                              <span>{formatNumber(post.like_count || 0)} reactions</span>
                              <span>{formatNumber(post.comments_count || 0)} comments</span>
                            </div>
                          </div>
                          <div className="p-3 space-y-2">
                            <p className="text-sm text-[#111827] leading-snug min-h-[2.5rem]">
                              {truncateText(post.caption, 100)}
                            </p>
                            <div className="flex items-center justify-between text-xs text-[#6B7280]">
                              <span>{post.timestamp ? getDaysAgo(post.timestamp) : "—"}</span>
                              <span className="font-medium text-[#111827]">
                                {formatNumber(engagement)} engagement
                              </span>
                            </div>
                          </div>
                        </a>
                      );
                    })}
                  </div>
                )}
              </Card>
            </div>
            );
          })()}

          {currentProvider === 'linkedin' && !analyticsLoading && !linkedinAnalytics && !analyticsError && (
            <Card className="p-8 text-center">
              <p className="text-sm text-[#6B7280]">Loading LinkedIn analytics…</p>
            </Card>
          )}

          {currentProvider &&
            !['youtube', 'instagram', 'facebook', 'linkedin'].includes(currentProvider) &&
            !analyticsLoading && (
              <Card className="p-8 text-center">
                <h3 className="text-lg font-semibold text-[#111827] mb-2">
                  Analytics not available
                </h3>
                <p className="text-sm text-[#6B7280]">
                  Detailed analytics for {currentProvider} are not supported yet.
                </p>
              </Card>
            )}
        </>
      )}
    </div>
  );
}
