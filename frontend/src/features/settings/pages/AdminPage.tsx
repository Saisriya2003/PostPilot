import { useState } from "react";
import { Page } from "@/shared/types";
import { Btn, Badge, Card, StatCard, SectionHeader, TabNav } from "@/shared/components/primitives";
import { Download, Search, Cpu, Layers, Activity, Gauge } from "lucide-react";
import { AUDIT, weeklyEng } from "@/shared/constants/mockData";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export function AdminPage({ navigate }: { navigate: (p: Page) => void }) {
  const [tab, setTab] = useState("Overview");

  return (
    <div>
      <SectionHeader
        title="Admin Panel"
        description="System health, logs, and operational oversight"
        action={<Badge color="green">All systems operational</Badge>}
      />
      <TabNav tabs={["Overview", "Audit Logs", "Worker Health", "API Logs", "System Metrics"]} active={tab} onChange={setTab} />

      {tab === "Overview" && (
        <div className="flex flex-col gap-6">
          <div className="grid grid-cols-4 gap-4">
            <StatCard label="Active Workers" value="4/4" icon={Cpu} />
            <StatCard label="Queue Depth" value="23" icon={Layers} />
            <StatCard label="API Success Rate" value="99.7%" change="+0.1% today" icon={Activity} />
            <StatCard label="Avg. Publish Time" value="3.2s" change="-0.4s vs yesterday" icon={Gauge} />
          </div>
          <div className="grid grid-cols-2 gap-5">
            <Card className="p-5">
              <h3 className="font-semibold text-[#111827] mb-3">Platform Health</h3>
              {[
                { platform: "Instagram API", status: "operational", latency: "142ms" },
                { platform: "LinkedIn API", status: "operational", latency: "218ms" },
                { platform: "Facebook API", status: "degraded", latency: "891ms" },
                { platform: "YouTube API", status: "operational", latency: "184ms" },
              ].map(p => (
                <div key={p.platform} className="flex items-center justify-between py-2.5 border-b border-[#F3F4F6] last:border-0">
                  <div className="flex items-center gap-2.5">
                    <div className={`w-2 h-2 rounded-full ${p.status === "operational" ? "bg-[#15803D]" : "bg-[#CA8A04] animate-pulse"}`} />
                    <span className="text-sm text-[#111827]">{p.platform}</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-xs text-[#9CA3AF]">{p.latency}</span>
                    <Badge color={p.status === "operational" ? "green" : "yellow"}>{p.status}</Badge>
                  </div>
                </div>
              ))}
            </Card>
            <Card className="p-5">
              <h3 className="font-semibold text-[#111827] mb-3">Publishing Stats (24h)</h3>
              <ResponsiveContainer width="100%" height={150}>
                <BarChart data={[
                  { hour: "6am", success: 8, failed: 0 },
                  { hour: "9am", success: 24, failed: 1 },
                  { hour: "12pm", success: 31, failed: 0 },
                  { hour: "3pm", success: 18, failed: 2 },
                  { hour: "6pm", success: 42, failed: 0 },
                  { hour: "9pm", success: 15, failed: 1 },
                ]}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#F3F4F6" vertical={false} />
                  <XAxis dataKey="hour" tick={{ fontSize: 10, fill: "#9CA3AF" }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 10, fill: "#9CA3AF" }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={{ borderRadius: "8px", border: "1px solid #E7E5E4", fontSize: "11px" }} />
                  <Bar dataKey="success" fill="#0F766E" radius={[3, 3, 0, 0]} name="Success" />
                  <Bar dataKey="failed" fill="#B91C1C" radius={[3, 3, 0, 0]} name="Failed" />
                </BarChart>
              </ResponsiveContainer>
            </Card>
          </div>
        </div>
      )}

      {tab === "Audit Logs" && (
        <Card className="overflow-hidden">
          <div className="flex items-center gap-3 p-5 border-b border-[#E7E5E4]">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#9CA3AF]" />
              <input placeholder="Search audit logs..." className="w-full bg-[#F8F8F6] border border-[#E7E5E4] rounded-lg pl-9 pr-4 py-2 text-sm focus:outline-none" />
            </div>
            <Btn variant="secondary" size="sm"><Download className="w-4 h-4" /> Export</Btn>
          </div>
          <table className="w-full">
            <thead>
              <tr className="border-b border-[#E7E5E4] bg-[#FAFAFA]">
                <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Action</th>
                <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">User</th>
                <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Resource</th>
                <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">IP Address</th>
                <th className="text-left px-5 py-3 text-xs font-medium text-[#6B7280]">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F3F4F6]">
              {AUDIT.map(log => (
                <tr key={log.id} className="hover:bg-[#FAFAFA] transition-colors">
                  <td className="px-5 py-3.5 text-sm font-medium text-[#111827]">{log.action}</td>
                  <td className="px-5 py-3.5 text-sm text-[#6B7280] font-mono text-xs">{log.user}</td>
                  <td className="px-5 py-3.5 text-sm text-[#6B7280]">{log.resource}</td>
                  <td className="px-5 py-3.5 text-sm font-mono text-xs text-[#9CA3AF]">{log.ip}</td>
                  <td className="px-5 py-3.5 text-xs font-mono text-[#9CA3AF]">{log.time}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      {tab === "Worker Health" && (
        <div className="grid grid-cols-2 gap-4">
          {[
            { id: 1, status: "busy", job: "Publishing 'Industry Report 2024' to LinkedIn", progress: 72, memory: "284MB", cpu: "42%" },
            { id: 2, status: "busy", job: "Processing media for 'Flash Sale Announcement'", progress: 38, memory: "196MB", cpu: "28%" },
            { id: 3, status: "idle", job: "Waiting for next job...", progress: 0, memory: "128MB", cpu: "2%" },
            { id: 4, status: "busy", job: "Uploading 'Year in Review Video' to YouTube", progress: 15, memory: "512MB", cpu: "68%" },
          ].map(w => (
            <Card key={w.id} className="p-5">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <div className={`w-2.5 h-2.5 rounded-full ${w.status === "busy" ? "bg-[#0F766E] animate-pulse" : "bg-[#E7E5E4]"}`} />
                  <span className="font-semibold text-[#111827]">Worker #{w.id}</span>
                </div>
                <Badge color={w.status === "busy" ? "green" : "gray"}>{w.status}</Badge>
              </div>
              <p className="text-sm text-[#6B7280] mb-3 truncate">{w.job}</p>
              {w.status === "busy" && (
                <div className="mb-3">
                  <div className="flex justify-between text-xs text-[#9CA3AF] mb-1"><span>Progress</span><span>{w.progress}%</span></div>
                  <div className="h-1.5 bg-[#F1F0EE] rounded-full overflow-hidden">
                    <div className="h-full bg-[#0F766E] rounded-full transition-all" style={{ width: `${w.progress}%` }} />
                  </div>
                </div>
              )}
              <div className="flex gap-4 text-xs text-[#9CA3AF]">
                <span>Memory: {w.memory}</span>
                <span>CPU: {w.cpu}</span>
              </div>
            </Card>
          ))}
        </div>
      )}

      {tab === "System Metrics" && (
        <div className="flex flex-col gap-6">
          <div className="grid grid-cols-2 gap-6">
            <Card className="p-6">
              <h3 className="font-semibold text-[#111827] mb-4">API Response Time (ms)</h3>
              <ResponsiveContainer width="100%" height={180}>
                <LineChart data={[
                  { t: "12am", ms: 142 }, { t: "3am", ms: 98 }, { t: "6am", ms: 134 },
                  { t: "9am", ms: 287 }, { t: "12pm", ms: 312 }, { t: "3pm", ms: 198 },
                  { t: "6pm", ms: 265 }, { t: "9pm", ms: 178 }, { t: "Now", ms: 184 },
                ]}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#F3F4F6" />
                  <XAxis dataKey="t" tick={{ fontSize: 10, fill: "#9CA3AF" }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 10, fill: "#9CA3AF" }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={{ borderRadius: "8px", border: "1px solid #E7E5E4", fontSize: "11px" }} />
                  <Line type="monotone" dataKey="ms" stroke="#0F766E" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </Card>
            <Card className="p-6">
              <h3 className="font-semibold text-[#111827] mb-4">Queue Throughput (posts/hour)</h3>
              <ResponsiveContainer width="100%" height={180}>
                <BarChart data={weeklyEng.map(d => ({ day: d.day, posts: d.posts * 4 }))}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#F3F4F6" vertical={false} />
                  <XAxis dataKey="day" tick={{ fontSize: 10, fill: "#9CA3AF" }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 10, fill: "#9CA3AF" }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={{ borderRadius: "8px", border: "1px solid #E7E5E4", fontSize: "11px" }} />
                  <Bar dataKey="posts" fill="#B45309" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </Card>
          </div>
        </div>
      )}

      {tab === "API Logs" && (
        <Card className="overflow-hidden">
          <div className="p-5 border-b border-[#E7E5E4]">
            <h3 className="font-semibold text-[#111827]">Recent API Requests</h3>
          </div>
          <div className="divide-y divide-[#F3F4F6]">
            {[
              { method: "POST", path: "/api/v1/posts/publish", status: 200, time: "142ms", ts: "14:32:01" },
              { method: "GET", path: "/api/v1/analytics/overview", status: 200, time: "89ms", ts: "14:31:44" },
              { method: "PUT", path: "/api/v1/posts/2847/schedule", status: 200, time: "67ms", ts: "14:30:22" },
              { method: "POST", path: "/api/v1/media/upload", status: 200, time: "1.2s", ts: "14:29:18" },
              { method: "GET", path: "/api/v1/accounts/instagram/token", status: 401, time: "31ms", ts: "14:28:05" },
              { method: "POST", path: "/api/v1/ai/caption/generate", status: 200, time: "2.4s", ts: "14:27:33" },
            ].map((log, i) => (
              <div key={i} className="flex items-center gap-4 px-5 py-3 font-mono text-xs hover:bg-[#FAFAFA] transition-colors">
                <span className={`font-bold w-12 ${log.method === "GET" ? "text-blue-600" : log.method === "POST" ? "text-[#0F766E]" : "text-[#B45309]"}`}>{log.method}</span>
                <span className="flex-1 text-[#374151]">{log.path}</span>
                <span className={`w-10 font-bold ${log.status === 200 ? "text-[#15803D]" : "text-[#B91C1C]"}`}>{log.status}</span>
                <span className="w-12 text-right text-[#9CA3AF]">{log.time}</span>
                <span className="text-[#9CA3AF] w-16">{log.ts}</span>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}

// ─── Scheduled Posts ──────────────────────────────────────────────────────────
