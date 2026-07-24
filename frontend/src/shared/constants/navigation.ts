import {
  LayoutDashboard,
  Plus,
  Calendar,
  Zap,
  BarChart2,
  Link2,
  Bell,
  Users,
  Settings,
  Shield,
  Building2,
} from "lucide-react";

export const NAV_ITEMS = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "create-post", label: "Create Post", icon: Plus },
  { id: "content-calendar", label: "Content Calendar", icon: Calendar },
  { id: "publishing-queue", label: "Publishing Queue", icon: Zap },
  { id: "analytics", label: "Analytics", icon: BarChart2 },
  { id: "connected-accounts", label: "Connected Accounts", icon: Link2 },
  { id: "notifications", label: "Notifications", icon: Bell },
  { id: "team", label: "Team", icon: Users },
  { id: "workspace", label: "Workspace", icon: Building2 },
  { id: "settings", label: "Settings", icon: Settings },
  { id: "admin", label: "Admin", icon: Shield },
];
