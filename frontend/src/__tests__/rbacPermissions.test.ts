import { describe, it, expect } from "vitest";

// Phase 7A.1 Role Capability & Permission Matrix Invariant Suite
const ROLE_PERMISSIONS: Record<string, string[]> = {
  super_admin: [
    "dashboard.view", "calendar.view", "posts.view", "posts.create", "posts.edit",
    "posts.delete", "posts.publish", "posts.schedule", "posts.approve",
    "publishing_queue.view", "publishing_queue.manage", "analytics.view",
    "analytics.export", "social_accounts.view", "social_accounts.manage",
    "social_accounts.connect", "social_accounts.disconnect", "social_accounts.remove",
    "team.view", "team.invite_operational", "team.manage_operational",
    "team.invite_admin", "team.manage_admin", "workspace.view", "workspace.manage",
    "settings.view", "settings.manage", "security.view", "security.manage", "audit.view"
  ],
  admin: [
    "dashboard.view", "calendar.view", "posts.view", "posts.create", "posts.edit",
    "posts.delete", "posts.publish", "posts.schedule", "posts.approve",
    "publishing_queue.view", "publishing_queue.manage", "analytics.view",
    "analytics.export", "social_accounts.view", "social_accounts.manage",
    "social_accounts.connect", "social_accounts.disconnect", "social_accounts.remove",
    "team.view", "team.invite_operational", "team.manage_operational",
    "workspace.view", "settings.view"
  ],
  editor: [
    "dashboard.view", "calendar.view", "posts.view", "posts.create", "posts.edit",
    "publishing_queue.view", "analytics.view", "social_accounts.view"
  ],
  publisher: [
    "dashboard.view", "calendar.view", "posts.view", "posts.create", "posts.edit",
    "posts.publish", "posts.schedule", "posts.approve", "publishing_queue.view",
    "publishing_queue.manage", "analytics.view", "social_accounts.view"
  ],
  analyst: [
    "dashboard.view", "calendar.view", "posts.view", "analytics.view",
    "analytics.export", "social_accounts.view"
  ]
};

function hasPermission(role: string, permission: string): boolean {
  const perms = ROLE_PERMISSIONS[role] || [];
  return perms.includes(permission);
}

function canInviteRole(actorRole: string, targetRole: string): boolean {
  if (actorRole === "super_admin") {
    return ["admin", "editor", "publisher", "analyst"].includes(targetRole);
  }
  if (actorRole === "admin") {
    return ["editor", "publisher", "analyst"].includes(targetRole);
  }
  return false;
}

describe("Phase 7A.1 Frontend RBAC Behavioral Invariants", () => {
  it("SUPER_ADMIN possesses root authority across all capabilities", () => {
    expect(canInviteRole("super_admin", "admin")).toBe(true);
    expect(canInviteRole("super_admin", "editor")).toBe(true);
    expect(hasPermission("super_admin", "team.invite_admin")).toBe(true);
    expect(hasPermission("super_admin", "security.manage")).toBe(true);
  });

  it("ADMIN can manage operational roles but CANNOT invite Admin or Super Admin", () => {
    expect(canInviteRole("admin", "editor")).toBe(true);
    expect(canInviteRole("admin", "publisher")).toBe(true);
    expect(canInviteRole("admin", "analyst")).toBe(true);

    expect(canInviteRole("admin", "admin")).toBe(false);
    expect(canInviteRole("admin", "super_admin")).toBe(false);
    expect(hasPermission("admin", "team.invite_admin")).toBe(false);
  });

  it("EDITOR cannot publish, schedule, or manage team", () => {
    expect(hasPermission("editor", "posts.create")).toBe(true);
    expect(hasPermission("editor", "posts.edit")).toBe(true);

    expect(hasPermission("editor", "posts.publish")).toBe(false);
    expect(hasPermission("editor", "posts.schedule")).toBe(false);
    expect(hasPermission("editor", "team.invite_operational")).toBe(false);
  });

  it("PUBLISHER can publish and schedule but CANNOT manage team", () => {
    expect(hasPermission("publisher", "posts.publish")).toBe(true);
    expect(hasPermission("publisher", "posts.schedule")).toBe(true);

    expect(hasPermission("publisher", "team.invite_operational")).toBe(false);
  });

  it("ANALYST can view and export analytics but CANNOT create posts or publish", () => {
    expect(hasPermission("analyst", "analytics.view")).toBe(true);
    expect(hasPermission("analyst", "analytics.export")).toBe(true);

    expect(hasPermission("analyst", "posts.create")).toBe(false);
    expect(hasPermission("analyst", "posts.publish")).toBe(false);
  });
});
