import { useState, useEffect } from "react";
import { Page } from "@/shared/types";
import { Btn, Card, SectionHeader, TabNav } from "@/shared/components/primitives";
import { ChevronLeft, ChevronRight, Plus } from "lucide-react";

export function ContentCalendarPage({ navigate }: { navigate: (p: Page) => void }) {
  const [calView, setCalView] = useState("Monthly");
  const [currentDate, setCurrentDate] = useState(new Date());
  const [scheduledPosts, setScheduledPosts] = useState<Record<number, any[]>>({});
  const [loading, setLoading] = useState(true);

  const year = currentDate.getFullYear();
  const month = currentDate.getMonth();
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const firstDay = new Date(year, month, 1).getDay();

  const monthNames = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
  ];

  // Fetch scheduled posts when month changes
  useEffect(() => {
    fetchScheduledPosts();
  }, [currentDate]);

  const fetchScheduledPosts = async () => {
    setLoading(true);
    try {
      const startDate = new Date(year, month, 1);
      const endDate = new Date(year, month + 1, 0);
      
      const response = await fetch(
        `http://127.0.0.1:8000/api/v1/posts/?` +
        `status=scheduled&` +
        `start_date=${startDate.toISOString()}&` +
        `end_date=${endDate.toISOString()}&` +
        `user_id=1`
      );
      
      if (!response.ok) {
        console.error("Failed to fetch scheduled posts");
        return;
      }
      
      const posts = await response.json();
      console.log("Fetched scheduled posts:", posts);
      
      // Group posts by day
      const grouped: Record<number, any[]> = {};
      posts.forEach((post: any) => {
        if (post.scheduled_for) {
          const postDate = new Date(post.scheduled_for);
          const day = postDate.getDate();
          if (!grouped[day]) grouped[day] = [];
          
            grouped[day].push({
            id: post.id,
            title: post.title || "Untitled Post",
            color: getPlatformColor(post.post_metadata?.platform_captions),
              time: postDate.toLocaleTimeString('en-IN', {
              hour: 'numeric',
              minute: '2-digit',
              hour12: true,
              timeZone: 'Asia/Kolkata'
            }),
            caption: post.caption
          });
        }
      });
      
      setScheduledPosts(grouped);
    } catch (error) {
      console.error("Error fetching scheduled posts:", error);
    } finally {
      setLoading(false);
    }
  };

  const getPlatformColor = (platformCaptions: any) => {
    if (!platformCaptions) return "#6B7280";
    
    const platforms = Object.keys(platformCaptions);
    if (platforms.length === 0) return "#6B7280";
    
    const colorMap: Record<string, string> = {
      instagram: "#E1306C",
      youtube: "#FF0000",
      linkedin: "#0077B5",
      facebook: "#1877F2",
      twitter: "#1DA1F2",
      tiktok: "#010101",
    };
    
    return colorMap[platforms[0]] || "#6B7280";
  };

  const handlePreviousMonth = () => {
    setCurrentDate(new Date(year, month - 1, 1));
  };

  const handleNextMonth = () => {
    setCurrentDate(new Date(year, month + 1, 1));
  };

  const handlePostClick = (postId: number) => {
    console.log("Post clicked:", postId);
    // TODO: Open post details modal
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
        {/* Calendar header */}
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

        {/* Day labels */}
        <div className="grid grid-cols-7 border-b border-[#E7E5E4]">
          {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map(d => (
            <div key={d} className="py-2.5 text-center text-xs font-medium text-[#9CA3AF]">{d}</div>
          ))}
        </div>

        {/* Calendar grid */}
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <div className="w-8 h-8 border-4 border-[#0F766E] border-t-transparent rounded-full animate-spin" />
          </div>
        ) : (
          <div className="grid grid-cols-7">
            {/* Empty cells for days before month starts */}
            {Array.from({ length: firstDay }).map((_, i) => (
              <div key={`empty-${i}`} className="min-h-[110px] border-b border-r border-[#F3F4F6] bg-[#FAFAFA]" />
            ))}
            
            {/* Days of the month */}
            {Array.from({ length: daysInMonth }).map((_, i) => {
              const day = i + 1;
              const posts = scheduledPosts[day] || [];
              const today = new Date();
              const isToday = day === today.getDate() && month === today.getMonth() && year === today.getFullYear();
              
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
                        onClick={() => handlePostClick(post.id)}
                        title={`${post.time} - ${post.title}`}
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

      {/* Platform legend */}
      <div className="flex gap-4 mt-4 items-center">
        <span className="text-xs text-[#6B7280] font-medium">Platforms:</span>
        {[
          { label: "Instagram", color: "#E1306C" }, 
          { label: "LinkedIn", color: "#0077B5" }, 
          { label: "Facebook", color: "#1877F2" }, 
          { label: "YouTube", color: "#FF0000" }
        ].map(p => (
          <div key={p.label} className="flex items-center gap-1.5 text-xs text-[#6B7280]">
            <div className="w-3 h-3 rounded-sm" style={{ backgroundColor: p.color }} />
            {p.label}
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Publishing Queue ──────────────────────────────────────────────────────────
