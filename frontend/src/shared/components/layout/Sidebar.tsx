import { useState } from "react";
import { Zap, HelpCircle, ChevronRight, ChevronLeft } from "lucide-react";
import { Page } from "@/shared/types";
import { Avatar } from "../primitives";
import { NAV_ITEMS } from "@/shared/constants/navigation";
import { useProfileDisplay } from "@/shared/hooks/useProfileDisplay";

interface SidebarProps {
  current: Page;
  navigate: (p: Page) => void;
}

export function Sidebar({ current, navigate }: SidebarProps) {
  const [collapsed, setCollapsed] = useState(false);
  const profile = useProfileDisplay();

  return (
    <aside
      className={`flex flex-col flex-shrink-0 bg-[#171717] h-screen transition-all duration-200 ${collapsed ? "w-[60px]" : "w-[220px]"}`}
    >
      <div className="flex items-center gap-3 px-4 py-5 border-b border-[#2A2A2A]">
        <div className="w-8 h-8 rounded-lg bg-[#0F766E] flex items-center justify-center flex-shrink-0">
          <Zap className="w-4 h-4 text-white" />
        </div>
        {!collapsed && <span className="text-white font-semibold text-base tracking-tight">PostPilot</span>}
      </div>

      <nav className="flex-1 overflow-y-auto py-3 px-2 flex flex-col gap-0.5">
        {NAV_ITEMS.map((item) => {
          const active = current === item.id;
          return (
            <button
              key={item.id}
              onClick={() => navigate(item.id as Page)}
              title={collapsed ? item.label : undefined}
              className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-all group relative ${
                active ? "bg-[#0F766E] text-white" : "text-[#9CA3AF] hover:text-white hover:bg-[#262626]"
              }`}
            >
              <item.icon className="w-4 h-4 flex-shrink-0" />
              {!collapsed && <span className="flex-1 text-left leading-none">{item.label}</span>}
            </button>
          );
        })}
      </nav>

      <div className="border-t border-[#2A2A2A] p-3 flex flex-col gap-1">
        <button
          className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-[#9CA3AF] hover:text-white hover:bg-[#262626] transition-all"
        >
          <HelpCircle className="w-4 h-4 flex-shrink-0" />
          {!collapsed && <span>Help Center</span>}
        </button>
        <button
          onClick={() => setCollapsed((c) => !c)}
          className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-[#9CA3AF] hover:text-white hover:bg-[#262626] transition-all"
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          {!collapsed && <span>Collapse</span>}
        </button>
        <button
          onClick={() => navigate("profile")}
          title="Profile"
          className="flex items-center gap-2.5 px-3 py-2 mt-1 rounded-lg hover:bg-[#262626] transition-all w-full text-left"
        >
          <Avatar initials={profile.initials} color="#0F766E" size="sm" src={profile.avatarUrl} />
          {!collapsed && (
            <div className="flex-1 min-w-0">
              <p className="text-xs font-medium text-white truncate">{profile.name}</p>
              <p className="text-[10px] text-[#6B7280] truncate">{profile.jobTitle || "—"}</p>
            </div>
          )}
        </button>
      </div>
    </aside>
  );
}
