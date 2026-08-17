import { useState } from "react";
import { Page } from "@/shared/types";
import { Btn, Badge, Card, StatCard, PlatformBadge, SectionHeader, TabNav } from "@/shared/components/primitives";
import { Bot, Download, Sparkles, TrendingUp, Eye, Activity, Users2 } from "lucide-react";
import { POSTS, monthlyData, platformDist, weeklyEng } from "@/shared/constants/mockData";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export function AnalyticsPage({ navigate }: { navigate: (p: Page) => void }) {
  const [tab, setTab] = useState("Overview");

  return (
    <div>
      <SectionHeader
        title="Analytics"
        description="Performance insights across all connected platforms"
        action={
          <div className="flex gap-2">
            <Btn variant="secondary" size="sm"><Download className="w-4 h-4" /> Export</Btn>
            <select className="text-sm border border-[#E7E5E4] rounded-lg px-3 py-1.5 text-[#6B7280] bg-white focus:outline-none">
              <option>Last 30 days</option>
              <option>Last 90 days</option>
              <option>Last 12 months</option>
            </select>
          </div>
        }
      />
      <TabNav tabs={["Overview", "Reach", "Engagement", "Top Posts", "AI Insights"]} active={tab} onChange={setTab} />

      {tab === "Overview" && (
        <div className="flex flex-col gap-6">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard label="Total Reach" value="134K" change="+18.3% vs last period" icon={TrendingUp} />
            <StatCard label="Total Impressions" value="259K" change="+22.1% vs last period" icon={Eye} />
            <StatCard label="Avg. Engagement" value="6.4%" change="+1.2pp vs last period" icon={Activity} />
            <StatCard label="Followers Gained" value="+2,847" change="+12.8% vs last period" icon={Users2} />
          </div>

          <div className="grid grid-cols-3 gap-6">
            <Card className="col-span-2 p-6">
              <h3 className="font-semibold text-[#111827] mb-1">Reach & Impressions</h3>
              <p className="text-sm text-[#6B7280] mb-4">Monthly performance over the last 12 months</p>
              <ResponsiveContainer width="100%" height={220}>
                <AreaChart data={monthlyData}>
                  <defs>
                    <linearGradient id="gradReach" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#0F766E" stopOpacity={0.15} />
                      <stop offset="95%" stopColor="#0F766E" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="gradImp" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#B45309" stopOpacity={0.1} />
                      <stop offset="95%" stopColor="#B45309" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#F3F4F6" />
                  <XAxis dataKey="month" tick={{ fontSize: 11, fill: "#9CA3AF" }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 11, fill: "#9CA3AF" }} axisLine={false} tickLine={false} tickFormatter={v => `${v / 1000}K`} />
                  <Tooltip contentStyle={{ borderRadius: "8px", border: "1px solid #E7E5E4", fontSize: "12px" }} formatter={(v: number) => [`${(v / 1000).toFixed(1)}K`]} />
                  <Area type="monotone" dataKey="reach" stroke="#0F766E" strokeWidth={2} fill="url(#gradReach)" name="Reach" />
                  <Area type="monotone" dataKey="impressions" stroke="#B45309" strokeWidth={2} fill="url(#gradImp)" name="Impressions" />
                </AreaChart>
              </ResponsiveContainer>
            </Card>

            <Card className="p-6">
              <h3 className="font-semibold text-[#111827] mb-1">Platform Share</h3>
              <p className="text-sm text-[#6B7280] mb-4">Reach distribution</p>
              <ResponsiveContainer width="100%" height={150}>
                <PieChart>
                  <Pie data={platformDist} cx="50%" cy="50%" innerRadius={44} outerRadius={64} dataKey="value" strokeWidth={0}>
                    {platformDist.map((entry, i) => <Cell key={i} fill={entry.color} />)}
                  </Pie>
                </PieChart>
              </ResponsiveContainer>
              <div className="flex flex-col gap-2 mt-3">
                {platformDist.map(p => (
                  <div key={p.name} className="flex items-center justify-between text-sm">
                    <div className="flex items-center gap-2">
                      <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: p.color }} />
                      <span className="text-[#6B7280] text-xs">{p.name}</span>
                    </div>
                    <span className="font-medium text-[#111827] text-xs">{p.value}%</span>
                  </div>
                ))}
              </div>
            </Card>
          </div>

          <Card className="p-6">
            <h3 className="font-semibold text-[#111827] mb-1">Engagement by Day of Week</h3>
            <p className="text-sm text-[#6B7280] mb-4">Average engagement rate by day</p>
            <ResponsiveContainer width="100%" height={180}>
              <BarChart data={weeklyEng}>
                <CartesianGrid strokeDasharray="3 3" stroke="#F3F4F6" vertical={false} />
                <XAxis dataKey="day" tick={{ fontSize: 11, fill: "#9CA3AF" }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 11, fill: "#9CA3AF" }} axisLine={false} tickLine={false} unit="%" />
                <Tooltip contentStyle={{ borderRadius: "8px", border: "1px solid #E7E5E4", fontSize: "12px" }} />
                <Bar dataKey="rate" fill="#0F766E" radius={[4, 4, 0, 0]} name="Engagement %" />
              </BarChart>
            </ResponsiveContainer>
          </Card>
        </div>
      )}

      {tab === "Top Posts" && (
        <Card className="overflow-hidden">
          <div className="p-5 border-b border-[#E7E5E4]">
            <h3 className="font-semibold text-[#111827]">Top Performing Posts</h3>
            <p className="text-sm text-[#6B7280]">Ranked by engagement rate</p>
          </div>
          <table className="w-full">
            <thead>
              <tr className="border-b border-[#E7E5E4] bg-[#FAFAFA]">
                <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Post</th>
                <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Platform</th>
                <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Reach</th>
                <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Engagement</th>
                <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Published</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F3F4F6]">
              {POSTS.filter(p => p.status === "published").map(post => (
                <tr key={post.id} className="hover:bg-[#FAFAFA] transition-colors cursor-pointer">
                  <td className="px-5 py-4 text-sm font-medium text-[#111827]">{post.title}</td>
                  <td className="px-5 py-4"><div className="flex gap-1">{post.platforms.map(p => <PlatformBadge key={p} platform={p} />)}</div></td>
                  <td className="px-5 py-4 text-sm text-[#6B7280]">{post.reach}</td>
                  <td className="px-5 py-4">
                    <span className="text-sm font-semibold text-[#0F766E]">{post.engagement}</span>
                  </td>
                  <td className="px-5 py-4 text-sm text-[#6B7280]">{post.date}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      {tab === "AI Insights" && (
        <div className="flex flex-col gap-4">
          <div className="p-5 bg-[#ECFDF5] border border-emerald-100 rounded-xl flex gap-4 items-start">
            <Sparkles className="w-5 h-5 text-[#0F766E] mt-0.5 flex-shrink-0" />
            <div>
              <p className="font-semibold text-[#111827] mb-1">Your engagement peaks on Thursdays and Fridays</p>
              <p className="text-sm text-[#6B7280]">Posts published between 1–4 PM PT on these days receive 34% higher engagement. Consider scheduling your highest-priority content during these windows.</p>
            </div>
          </div>
          <div className="p-5 bg-white border border-[#E7E5E4] rounded-xl flex gap-4 items-start">
            <TrendingUp className="w-5 h-5 text-[#B45309] mt-0.5 flex-shrink-0" />
            <div>
              <p className="font-semibold text-[#111827] mb-1">LinkedIn drives the highest conversion rate</p>
              <p className="text-sm text-[#6B7280]">Despite lower raw reach (28% of total), LinkedIn generates 3.2× more click-throughs per impression compared to Instagram. Consider increasing LinkedIn post frequency.</p>
            </div>
          </div>
          <div className="p-5 bg-white border border-[#E7E5E4] rounded-xl flex gap-4 items-start">
            <Bot className="w-5 h-5 text-[#7C3AED] mt-0.5 flex-shrink-0" />
            <div>
              <p className="font-semibold text-[#111827] mb-1">Video content outperforms images by 2.8×</p>
              <p className="text-sm text-[#6B7280]">Posts with video content average 8.9% engagement vs. 3.2% for static images across all platforms. Your current video ratio is 21% — increasing to 40% could significantly boost overall performance.</p>
            </div>
          </div>
        </div>
      )}

      {(tab === "Reach" || tab === "Engagement") && (
        <Card className="p-6">
          <h3 className="font-semibold text-[#111827] mb-1">{tab} Over Time</h3>
          <p className="text-sm text-[#6B7280] mb-4">Monthly {tab.toLowerCase()} across all platforms</p>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={monthlyData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#F3F4F6" />
              <XAxis dataKey="month" tick={{ fontSize: 11, fill: "#9CA3AF" }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 11, fill: "#9CA3AF" }} axisLine={false} tickLine={false} tickFormatter={v => tab === "Reach" ? `${v / 1000}K` : v.toString()} />
              <Tooltip contentStyle={{ borderRadius: "8px", border: "1px solid #E7E5E4", fontSize: "12px" }} />
              <Line type="monotone" dataKey={tab === "Reach" ? "reach" : "engagement"} stroke="#0F766E" strokeWidth={2.5} dot={{ fill: "#0F766E", r: 4 }} activeDot={{ r: 6 }} />
            </LineChart>
          </ResponsiveContainer>
        </Card>
      )}
    </div>
  );
}

// ─── Connected Accounts ────────────────────────────────────────────────────────
