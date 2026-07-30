const API = "http://127.0.0.1:8000";

export type AuthUser = {
  id: number;
  email: string;
  name: string | null;
  first_name: string;
  last_name: string;
  avatar_url: string | null;
  job_title: string | null;
  phone: string | null;
  language: string | null;
};

export type AuthResponse = {
  access_token: string;
  token_type: string;
  user: AuthUser;
};

export const AUTH_TOKEN_KEY = "postpilot_token";
export const AUTH_USER_KEY = "postpilot_auth_user";

function detailMessage(detail: unknown, fallback: string) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((d: { msg?: string }) => d.msg)
      .filter(Boolean)
      .join(", ") || fallback;
  }
  return fallback;
}

export async function signupRequest(payload: {
  email: string;
  password: string;
  first_name?: string;
  last_name?: string;
  organization_name?: string;
}): Promise<AuthResponse> {
  const res = await fetch(`${API}/api/v1/auth/signup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(detailMessage(data.detail, "Signup failed"));
  return data as AuthResponse;
}

export async function loginRequest(payload: {
  email: string;
  password: string;
}): Promise<AuthResponse> {
  const res = await fetch(`${API}/api/v1/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(detailMessage(data.detail, "Login failed"));
  return data as AuthResponse;
}

export async function meRequest(token: string): Promise<AuthUser> {
  const res = await fetch(`${API}/api/v1/auth/me`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(detailMessage(data.detail, "Session expired"));
  return data as AuthUser;
}

export function saveSession(token: string, user: AuthUser) {
  localStorage.setItem(AUTH_TOKEN_KEY, token);
  localStorage.setItem(AUTH_USER_KEY, JSON.stringify(user));
  localStorage.setItem(
    "postpilot_profile",
    JSON.stringify({
      name: user.name || `${user.first_name} ${user.last_name}`.trim(),
      firstName: user.first_name,
      lastName: user.last_name,
      email: user.email,
      jobTitle: user.job_title || "",
      avatarUrl: user.avatar_url,
      initials: `${(user.first_name || user.email || "U").charAt(0)}${(user.last_name || "").charAt(0)}`.toUpperCase(),
    })
  );
  window.dispatchEvent(
    new CustomEvent("profile:updated", {
      detail: {
        name: user.name || `${user.first_name} ${user.last_name}`.trim(),
        firstName: user.first_name,
        lastName: user.last_name,
        email: user.email,
        jobTitle: user.job_title || "",
        avatarUrl: user.avatar_url,
        initials: `${(user.first_name || user.email || "U").charAt(0)}${(user.last_name || "").charAt(0)}`.toUpperCase(),
      },
    })
  );
}

export function clearSession() {
  localStorage.removeItem(AUTH_TOKEN_KEY);
  localStorage.removeItem(AUTH_USER_KEY);
}

export function getStoredToken(): string | null {
  return localStorage.getItem(AUTH_TOKEN_KEY);
}

export function getStoredUser(): AuthUser | null {
  try {
    const raw = localStorage.getItem(AUTH_USER_KEY);
    return raw ? (JSON.parse(raw) as AuthUser) : null;
  } catch {
    return null;
  }
}

export function getAuthUserId(): number {
  return getStoredUser()?.id ?? 1;
}
