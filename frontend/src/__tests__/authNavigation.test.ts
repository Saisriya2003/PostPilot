import { describe, it, expect } from "vitest";
import { resolveHomeRoute } from "../features/auth/utils/authNavigation";

describe("Centralized Auth Navigation Resolver (authNavigation)", () => {
  it("navigates unauthenticated users to login", () => {
    expect(resolveHomeRoute(null)).toBe("login");
    expect(resolveHomeRoute(undefined)).toBe("login");
  });

  it("navigates users needing password reset to reset-password regardless of role", () => {
    expect(resolveHomeRoute({ must_change_password: true, role: "super_admin" })).toBe("reset-password");
    expect(resolveHomeRoute({ must_change_password: true, role: "admin" })).toBe("reset-password");
  });

  it("navigates super_admin users to platform-dashboard when password is valid", () => {
    expect(resolveHomeRoute({ must_change_password: false, role: "super_admin" })).toBe("platform-dashboard");
    expect(resolveHomeRoute({ must_change_password: false, is_superuser: true })).toBe("platform-dashboard");
  });

  it("navigates workspace admin, editor, publisher, analyst to dashboard when password is valid", () => {
    expect(resolveHomeRoute({ must_change_password: false, role: "admin" })).toBe("dashboard");
    expect(resolveHomeRoute({ must_change_password: false, role: "editor" })).toBe("dashboard");
    expect(resolveHomeRoute({ must_change_password: false, role: "publisher" })).toBe("dashboard");
    expect(resolveHomeRoute({ must_change_password: false, role: "analyst" })).toBe("dashboard");
  });
});
