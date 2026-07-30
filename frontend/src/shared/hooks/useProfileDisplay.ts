import { useEffect, useState } from "react";

export type ProfileDisplay = {
  name: string;
  initials: string;
  avatarUrl: string | null;
  jobTitle?: string;
};

const DEFAULT: ProfileDisplay = {
  name: "Sarah Chen",
  initials: "SC",
  avatarUrl: null,
  jobTitle: "Acme Corp",
};

function fromStorage(): ProfileDisplay {
  try {
    const raw = localStorage.getItem("postpilot_profile");
    if (!raw) return DEFAULT;
    const data = JSON.parse(raw);
    return {
      name: data.name || DEFAULT.name,
      initials: data.initials || DEFAULT.initials,
      avatarUrl: data.avatarUrl || null,
      jobTitle: data.jobTitle || DEFAULT.jobTitle,
    };
  } catch {
    return DEFAULT;
  }
}

export function useProfileDisplay(): ProfileDisplay {
  const [profile, setProfile] = useState<ProfileDisplay>(fromStorage);

  useEffect(() => {
    let cancelled = false;

    const apply = (detail: Partial<ProfileDisplay> & { name?: string; initials?: string; avatarUrl?: string | null; jobTitle?: string }) => {
      setProfile({
        name: detail.name || DEFAULT.name,
        initials: detail.initials || DEFAULT.initials,
        avatarUrl: detail.avatarUrl ?? null,
        jobTitle: detail.jobTitle || DEFAULT.jobTitle,
      });
    };

    const onUpdated = (e: Event) => {
      apply((e as CustomEvent).detail || {});
    };
    window.addEventListener("profile:updated", onUpdated);

    (async () => {
      try {
        const { getAuthUserId } = await import("@/features/auth/api");
        const userId = getAuthUserId();
        const res = await fetch(`http://127.0.0.1:8000/api/v1/users/${userId}/profile`);
        if (!res.ok || cancelled) return;
        const data = await res.json();
        const first = data.first_name || "";
        const last = data.last_name || "";
        const next: ProfileDisplay = {
          name: data.name || `${first} ${last}`.trim() || DEFAULT.name,
          initials: `${(first || "U").charAt(0)}${(last || "").charAt(0)}`.toUpperCase(),
          avatarUrl: data.avatar_url || null,
          jobTitle: data.job_title || DEFAULT.jobTitle,
        };
        if (!cancelled) {
          setProfile(next);
          localStorage.setItem(
            "postpilot_profile",
            JSON.stringify({
              ...next,
              firstName: first,
              lastName: last,
              email: data.email,
            })
          );
        }
      } catch {
        /* keep cached/default */
      }
    })();

    return () => {
      cancelled = true;
      window.removeEventListener("profile:updated", onUpdated);
    };
  }, []);

  return profile;
}
