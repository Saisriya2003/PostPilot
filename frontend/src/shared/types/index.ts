export type Page =
  | "login" | "signup" | "forgot-password" | "verify-email"
  | "reset-password" | "2fa" | "session-expired"
  | "onboarding"
  | "dashboard" | "create-post" | "content-calendar"
  | "scheduled-posts" | "publishing-queue" | "analytics"
  | "connected-accounts" | "notifications" | "team" | "workspace"
  | "profile" | "settings" | "admin" | "oauth-success" | "oauth-error";

export interface TeamMember {
  id: number;
  name: string;
  email: string;
  role: string;
  status: string;
  lastActive: string;
  initials: string;
  color: string;
}

export interface Post {
  id: number;
  title: string;
  platforms: string[];
  status: string;
  date: string;
  engagement: string;
  reach: string;
}

export interface QueueItem {
  id: number;
  title: string;
  platform: string;
  status: string;
  scheduledAt: string;
  worker: string;
}

export interface Notification {
  id: number;
  type: string;
  title: string;
  message: string;
  time: string;
  read: boolean;
}

export interface MediaItem {
  id: number;
  name: string;
  type: string;
  size: string;
  dims: string;
  tags: string[];
  date: string;
  bg: string;
}
