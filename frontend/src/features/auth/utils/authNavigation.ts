/**
 * Centralized Single-Authority Auth Navigation Resolver for PostPilot.
 * Determines the target entrypoint route based on user profile, role, and password state.
 */
import { Page } from "@/shared/types";

export interface UserProfile {
  id?: number;
  email?: string;
  name?: string;
  role?: string;
  is_superuser?: boolean;
  must_change_password?: boolean;
  organization_id?: number | null;
}

export function resolveHomeRoute(user: UserProfile | null | undefined): Page {
  if (!user) {
    return "login" as Page;
  }

  if (user.must_change_password) {
    return "reset-password" as Page;
  }

  if (user.role === "super_admin" || user.is_superuser) {
    return "platform-dashboard" as Page;
  }

  return "dashboard" as Page;
}
