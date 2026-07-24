export const monthlyData = [
  { month: "Jan", reach: 45200, engagement: 3800, impressions: 89000 },
  { month: "Feb", reach: 52100, engagement: 4200, impressions: 98000 },
  { month: "Mar", reach: 48900, engagement: 3600, impressions: 92000 },
  { month: "Apr", reach: 61200, engagement: 5100, impressions: 118000 },
  { month: "May", reach: 73400, engagement: 6200, impressions: 142000 },
  { month: "Jun", reach: 68900, engagement: 5800, impressions: 134000 },
  { month: "Jul", reach: 82100, engagement: 7100, impressions: 159000 },
  { month: "Aug", reach: 91500, engagement: 8300, impressions: 178000 },
  { month: "Sep", reach: 87200, engagement: 7600, impressions: 168000 },
  { month: "Oct", reach: 103000, engagement: 9200, impressions: 199000 },
  { month: "Nov", reach: 118000, engagement: 10800, impressions: 228000 },
  { month: "Dec", reach: 134000, engagement: 12400, impressions: 259000 },
];

export const platformDist = [
  { name: "Instagram", value: 42, color: "#E1306C" },
  { name: "LinkedIn", value: 28, color: "#0077B5" },
  { name: "Facebook", value: 18, color: "#1877F2" },
  { name: "YouTube", value: 12, color: "#FF0000" },
];

export const weeklyEng = [
  { day: "Mon", posts: 3, rate: 4.2 },
  { day: "Tue", posts: 5, rate: 5.8 },
  { day: "Wed", posts: 4, rate: 4.9 },
  { day: "Thu", posts: 6, rate: 7.1 },
  { day: "Fri", posts: 8, rate: 8.9 },
  { day: "Sat", posts: 3, rate: 3.4 },
  { day: "Sun", posts: 2, rate: 2.8 },
];

export const TEAM = [
  { id: 1, name: "Sarah Chen", email: "sarah.chen@acme.com", role: "Admin", status: "active", lastActive: "2 min ago", initials: "SC", color: "#0F766E" },
  { id: 2, name: "Marcus Rodriguez", email: "marcus@acme.com", role: "Editor", status: "active", lastActive: "1 hour ago", initials: "MR", color: "#7C3AED" },
  { id: 3, name: "Priya Patel", email: "priya@acme.com", role: "Viewer", status: "active", lastActive: "3 hours ago", initials: "PP", color: "#B45309" },
  { id: 4, name: "James Wilson", email: "james@acme.com", role: "Editor", status: "inactive", lastActive: "2 days ago", initials: "JW", color: "#1D4ED8" },
  { id: 5, name: "Aisha Okonkwo", email: "aisha@acme.com", role: "Viewer", status: "pending", lastActive: "Invited", initials: "AO", color: "#BE185D" },
];

export const POSTS = [
  { id: 1, title: "Q4 Product Launch Campaign", platforms: ["IG", "LI"], status: "published", date: "2 hours ago", engagement: "4.2%", reach: "18.4K" },
  { id: 2, title: "Holiday Season Announcement", platforms: ["FB", "IG"], status: "scheduled", date: "Today, 6:00 PM", engagement: "—", reach: "—" },
  { id: 3, title: "Behind the Scenes — Team Day", platforms: ["IG", "YT"], status: "draft", date: "1 day ago", engagement: "—", reach: "—" },
  { id: 4, title: "Customer Success Story: TechCorp", platforms: ["LI"], status: "published", date: "Yesterday", engagement: "6.8%", reach: "24.1K" },
  { id: 5, title: "Weekly Industry Insights #47", platforms: ["LI", "FB"], status: "failed", date: "3 days ago", engagement: "—", reach: "—" },
];

export const QUEUE = [
  { id: 1, title: "New Year Campaign — Part 1", platform: "IG", status: "queued", scheduledAt: "Today, 2:00 PM", worker: "Worker #3" },
  { id: 2, title: "Industry Report 2024", platform: "LI", status: "publishing", scheduledAt: "Now", worker: "Worker #1" },
  { id: 3, title: "Flash Sale Announcement", platform: "FB", status: "processing", scheduledAt: "Today, 3:30 PM", worker: "Worker #2" },
  { id: 4, title: "Year in Review Video", platform: "YT", status: "uploading", scheduledAt: "Today, 5:00 PM", worker: "Worker #4" },
  { id: 5, title: "Customer Appreciation Post", platform: "IG", status: "published", scheduledAt: "11:00 AM", worker: "Worker #3" },
  { id: 6, title: "Q3 Earnings Highlights", platform: "LI", status: "failed", scheduledAt: "9:00 AM", worker: "Worker #1" },
  { id: 7, title: "Product Tutorial Series #8", platform: "YT", status: "cancelled", scheduledAt: "Yesterday", worker: "—" },
];

export const MEDIA = [
  { id: 1, name: "product-hero-2024.jpg", type: "image", size: "2.4 MB", dims: "1920×1080", tags: ["product", "hero"], date: "2 days ago", bg: "#E0F2FE" },
  { id: 2, name: "team-photo-office.jpg", type: "image", size: "3.1 MB", dims: "2400×1600", tags: ["team", "culture"], date: "1 week ago", bg: "#FCE7F3" },
  { id: 3, name: "brand-video-q4.mp4", type: "video", size: "48.2 MB", dims: "1920×1080", tags: ["brand", "campaign"], date: "1 week ago", bg: "#F3E8FF" },
  { id: 4, name: "logo-white.png", type: "image", size: "0.8 MB", dims: "1200×400", tags: ["brand", "logo"], date: "2 weeks ago", bg: "#ECFDF5" },
  { id: 5, name: "event-recap.mp4", type: "video", size: "124.6 MB", dims: "3840×2160", tags: ["event"], date: "3 weeks ago", bg: "#FEF3C7" },
  { id: 6, name: "infographic-stats.png", type: "image", size: "1.9 MB", dims: "1080×1920", tags: ["data", "infographic"], date: "1 month ago", bg: "#FEE2E2" },
  { id: 7, name: "product-close-up.jpg", type: "image", size: "4.2 MB", dims: "3000×2000", tags: ["product"], date: "1 month ago", bg: "#E0E7FF" },
  { id: 8, name: "tutorial-overview.mp4", type: "video", size: "89.4 MB", dims: "1920×1080", tags: ["tutorial"], date: "2 months ago", bg: "#D1FAE5" },
];

export const INVOICES = [
  { id: "INV-2024-012", date: "Dec 1, 2024", amount: "$299.00", status: "paid", plan: "Business Plan" },
  { id: "INV-2024-011", date: "Nov 1, 2024", amount: "$299.00", status: "paid", plan: "Business Plan" },
  { id: "INV-2024-010", date: "Oct 1, 2024", amount: "$299.00", status: "paid", plan: "Business Plan" },
  { id: "INV-2024-009", date: "Sep 1, 2024", amount: "$149.00", status: "paid", plan: "Starter Plan" },
  { id: "INV-2024-008", date: "Aug 1, 2024", amount: "$149.00", status: "paid", plan: "Starter Plan" },
];

export const AUDIT = [
  { id: 1, action: "Post Published", user: "sarah.chen@acme.com", resource: "Post #2847", ip: "192.168.1.42", time: "2024-12-15 14:32:01" },
  { id: 2, action: "Member Invited", user: "sarah.chen@acme.com", resource: "aisha@acme.com", ip: "192.168.1.42", time: "2024-12-15 12:18:44" },
  { id: 3, action: "Account Reconnected", user: "marcus@acme.com", resource: "LinkedIn @AcmeCorp", ip: "10.0.0.15", time: "2024-12-15 11:05:22" },
  { id: 4, action: "Settings Updated", user: "sarah.chen@acme.com", resource: "Workspace Settings", ip: "192.168.1.42", time: "2024-12-14 16:44:09" },
  { id: 5, action: "API Key Created", user: "marcus@acme.com", resource: "Key #ak_7f9c3...", ip: "10.0.0.15", time: "2024-12-14 09:12:33" },
  { id: 6, action: "Post Deleted", user: "priya@acme.com", resource: "Post #2841", ip: "172.16.0.8", time: "2024-12-13 15:29:17" },
];

export const CAL_POSTS: Record<number, { title: string; platform: string; color: string }[]> = {
  3: [{ title: "Industry Insights", platform: "LI", color: "#0077B5" }],
  7: [{ title: "Product Launch", platform: "IG", color: "#E1306C" }, { title: "Promo", platform: "FB", color: "#1877F2" }],
  10: [{ title: "Behind the Scenes", platform: "IG", color: "#E1306C" }],
  14: [{ title: "Weekly Digest", platform: "LI", color: "#0077B5" }, { title: "Tutorial", platform: "YT", color: "#FF0000" }],
  17: [{ title: "Customer Story", platform: "LI", color: "#0077B5" }],
  21: [{ title: "Brand Video", platform: "IG", color: "#E1306C" }],
  24: [{ title: "Holiday Special", platform: "FB", color: "#1877F2" }, { title: "Recap", platform: "IG", color: "#E1306C" }],
  28: [{ title: "Year in Review", platform: "YT", color: "#FF0000" }],
};
