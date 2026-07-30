import {
  LayoutDashboard,
  Plus,
  Calendar,
  Zap,
  BarChart2,
  Link2,
} from "lucide-react";

export const NAV_ITEMS = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "create-post", label: "Create Post", icon: Plus },
  { id: "content-calendar", label: "Content Calendar", icon: Calendar },
  { id: "publishing-queue", label: "Publishing Queue", icon: Zap },
  { id: "analytics", label: "Analytics", icon: BarChart2 },
  { id: "connected-accounts", label: "Connected Accounts", icon: Link2 },
];
