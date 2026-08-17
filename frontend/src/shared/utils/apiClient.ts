/**
 * Unified Single HTTP Layer for PostPilot Frontend.
 * Automatically injects Bearer authorization headers, handles single-flight 401 token refresh,
 * and ensures safe JSON response parsing across all application features.
 */

const API_BASE = "http://127.0.0.1:8000";

let isRefreshing = false;
let refreshSubscribers: ((token: string) => void)[] = [];

function onRefreshed(token: string) {
  refreshSubscribers.forEach((cb) => cb(token));
  refreshSubscribers = [];
}

export function getAccessToken(): string | null {
  return localStorage.getItem("access_token");
}

export function getRefreshToken(): string | null {
  return localStorage.getItem("refresh_token");
}

export function setTokens(access: string, refresh: string) {
  localStorage.setItem("access_token", access);
  localStorage.setItem("refresh_token", refresh);
}

export function clearTokens() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
  localStorage.removeItem("user_profile");
}

export async function performLogout(allDevices: boolean = false): Promise<void> {
  const refreshToken = getRefreshToken();
  try {
    if (refreshToken) {
      await apiClient("/api/v1/auth/logout", {
        method: "POST",
        body: JSON.stringify({ refresh_token: refreshToken, all_devices: allDevices })
      });
    }
  } catch {
    /* Ignore network errors during logout */
  } finally {
    clearTokens();
    window.dispatchEvent(new Event("auth:logout"));
  }
}

export async function apiClient<T = any>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = endpoint.startsWith("http") ? endpoint : `${API_BASE}${endpoint.startsWith("/") ? "" : "/"}${endpoint}`;
  
  const headers = new Headers(options.headers || {});
  
  const token = getAccessToken();
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let res = await fetch(url, { ...options, headers });

  // Single-flight 401 token refresh handling
  if (res.status === 401 && !endpoint.includes("/auth/login") && !endpoint.includes("/auth/refresh") && !endpoint.includes("/auth/logout")) {
    const refreshToken = getRefreshToken();
    if (refreshToken) {
      if (!isRefreshing) {
        isRefreshing = true;
        try {
          const refreshRes = await fetch(`${API_BASE}/api/v1/auth/refresh`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ refresh_token: refreshToken })
          });

          if (refreshRes.ok) {
            const refreshData = await refreshRes.json();
            setTokens(refreshData.access_token, refreshData.refresh_token);
            isRefreshing = false;
            onRefreshed(refreshData.access_token);
          } else {
            isRefreshing = false;
            // Only clear tokens if refresh token is genuinely invalid
            if (refreshRes.status === 401) {
              clearTokens();
            }
          }
        } catch (err) {
          isRefreshing = false;
        }
      }

      // Wait for in-flight refresh to complete and retry original request
      const newToken = await new Promise<string | null>((resolve) => {
        const currentToken = getAccessToken();
        if (currentToken && !isRefreshing) {
          resolve(currentToken);
        } else {
          refreshSubscribers.push((t: string) => resolve(t));
        }
      });

      if (newToken) {
        headers.set("Authorization", `Bearer ${newToken}`);
        res = await fetch(url, { ...options, headers });
      }
    }
  }

  if (res.status === 204) {
    return {} as T;
  }

  let data: any;
  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      data = await res.json();
    } catch (e) {
      data = { message: "Invalid JSON response from server" };
    }
  } else {
    const text = await res.text();
    data = { message: text || res.statusText };
  }

  if (!res.ok) {
    const errorMessage = data?.detail || data?.message || `HTTP ${res.status}: ${res.statusText}`;
    throw new Error(errorMessage);
  }

  return data as T;
}
