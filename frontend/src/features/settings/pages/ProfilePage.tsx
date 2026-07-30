import { useEffect, useRef, useState } from "react";
import { Page } from "@/shared/types";
import { Btn, Avatar, Card, Input, SectionHeader } from "@/shared/components/primitives";
import { Upload } from "lucide-react";
import { getAuthUserId, saveSession, getStoredToken } from "@/features/auth/api";
import { useAuth } from "@/features/auth/AuthContext";

const API = "http://127.0.0.1:8000";

type Profile = {
  firstName: string;
  lastName: string;
  email: string;
  jobTitle: string;
  phone: string;
  language: string;
  avatarUrl: string | null;
};

const EMPTY: Profile = {
  firstName: "",
  lastName: "",
  email: "",
  jobTitle: "",
  phone: "",
  language: "English (US)",
  avatarUrl: null,
};

function initialsFrom(first: string, last: string) {
  const a = (first || "").trim().charAt(0);
  const b = (last || "").trim().charAt(0);
  return `${a}${b}`.toUpperCase() || "U";
}

function broadcastProfile(profile: Profile) {
  const payload = {
    name: `${profile.firstName} ${profile.lastName}`.trim(),
    firstName: profile.firstName,
    lastName: profile.lastName,
    email: profile.email,
    jobTitle: profile.jobTitle,
    avatarUrl: profile.avatarUrl,
    initials: initialsFrom(profile.firstName, profile.lastName),
  };
  localStorage.setItem("postpilot_profile", JSON.stringify(payload));
  window.dispatchEvent(new CustomEvent("profile:updated", { detail: payload }));
}

export function ProfilePage({
  navigate: _navigate,
  onLogout,
}: {
  navigate: (p: Page) => void;
  onLogout?: () => void;
}) {
  const { user, setUser } = useAuth();
  const userId = user?.id ?? getAuthUserId();
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [profile, setProfile] = useState<Profile>(EMPTY);
  const fileRef = useRef<HTMLInputElement>(null);

  const showFeedback = (message: string) => {
    setFeedback(message);
    setError(null);
    window.setTimeout(() => setFeedback(null), 2500);
  };

  const syncAuthUser = (next: Profile, id: number) => {
    const token = getStoredToken();
    if (!token) return;
    const authUser = {
      id,
      email: next.email,
      name: `${next.firstName} ${next.lastName}`.trim(),
      first_name: next.firstName,
      last_name: next.lastName,
      avatar_url: next.avatarUrl,
      job_title: next.jobTitle,
      phone: next.phone,
      language: next.language,
    };
    saveSession(token, authUser);
    setUser(authUser);
  };

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const res = await fetch(`${API}/api/v1/users/${userId}/profile`);
        if (!res.ok) throw new Error("Failed to load profile");
        const data = await res.json();
        if (cancelled) return;
        const next: Profile = {
          firstName: data.first_name || "",
          lastName: data.last_name || "",
          email: data.email || "",
          jobTitle: data.job_title || "",
          phone: data.phone || "",
          language: data.language || "English (US)",
          avatarUrl: data.avatar_url || null,
        };
        setProfile(next);
        broadcastProfile(next);
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : "Failed to load profile");
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    load();
    return () => {
      cancelled = true;
    };
  }, [userId]);

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    try {
      const res = await fetch(`${API}/api/v1/users/${userId}/profile`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          first_name: profile.firstName,
          last_name: profile.lastName,
          email: profile.email,
          job_title: profile.jobTitle,
          phone: profile.phone,
          language: profile.language,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        const detail = data.detail;
        const msg =
          typeof detail === "string"
            ? detail
            : Array.isArray(detail)
              ? detail.map((d: { msg?: string }) => d.msg).filter(Boolean).join(", ")
              : "Failed to save profile";
        throw new Error(msg);
      }
      const next: Profile = {
        firstName: data.first_name || profile.firstName,
        lastName: data.last_name || profile.lastName,
        email: data.email || profile.email,
        jobTitle: data.job_title || "",
        phone: data.phone || "",
        language: data.language || "English (US)",
        avatarUrl: data.avatar_url || profile.avatarUrl,
      };
      setProfile(next);
      broadcastProfile(next);
      syncAuthUser(next, data.id || userId);
      showFeedback("Profile saved successfully.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to save profile");
    } finally {
      setSaving(false);
    }
  };

  const handlePhoto = async (file: File) => {
    if (!file.type.startsWith("image/")) {
      setError("Please choose a JPG or PNG image.");
      return;
    }
    if (file.size > 2 * 1024 * 1024) {
      setError("Image must be 2 MB or smaller.");
      return;
    }
    setUploading(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API}/api/v1/users/${userId}/avatar`, {
        method: "POST",
        body: form,
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        const detail = data.detail;
        const msg =
          typeof detail === "string"
            ? detail
            : Array.isArray(detail)
              ? detail.map((d: { msg?: string }) => d.msg).filter(Boolean).join(", ")
              : "Failed to upload photo";
        throw new Error(msg);
      }
      const next = {
        ...profile,
        avatarUrl: data.avatar_url || null,
        firstName: data.first_name || profile.firstName,
        lastName: data.last_name || profile.lastName,
      };
      setProfile(next);
      broadcastProfile(next);
      syncAuthUser(next, data.id || userId);
      showFeedback("Profile photo updated.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to upload photo");
    } finally {
      setUploading(false);
    }
  };

  if (loading) {
    return (
      <div className="max-w-2xl">
        <SectionHeader title="Profile" description="Manage your personal account details" />
        <Card className="p-6 text-sm text-[#6B7280]">Loading profile…</Card>
      </div>
    );
  }

  return (
    <div className="max-w-2xl">
      <SectionHeader title="Profile" description="Manage your personal account details" />
      {feedback && (
        <div className="mb-4 rounded-lg border border-[#0F766E]/20 bg-[#ECFDF5] px-4 py-3 text-sm text-[#0F766E]">
          {feedback}
        </div>
      )}
      {error && (
        <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}
      <Card className="p-6">
        <div className="flex items-center gap-4 pb-5 border-b border-[#F3F4F6] mb-5">
          <Avatar
            initials={initialsFrom(profile.firstName, profile.lastName)}
            color="#0F766E"
            size="lg"
            src={profile.avatarUrl}
          />
          <div>
            <input
              ref={fileRef}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) handlePhoto(file);
                e.target.value = "";
              }}
            />
            <Btn
              variant="secondary"
              size="sm"
              disabled={uploading}
              onClick={() => fileRef.current?.click()}
            >
              <Upload className="w-3.5 h-3.5" />
              {uploading ? "Uploading…" : "Change photo"}
            </Btn>
            <p className="text-xs text-[#9CA3AF] mt-1.5">JPG, PNG, or WebP. Max 2 MB.</p>
          </div>
        </div>
        <div className="flex flex-col gap-4">
          <div className="grid grid-cols-2 gap-3">
            <Input
              label="First name"
              value={profile.firstName}
              onChange={(value) => setProfile((prev) => ({ ...prev, firstName: value }))}
            />
            <Input
              label="Last name"
              value={profile.lastName}
              onChange={(value) => setProfile((prev) => ({ ...prev, lastName: value }))}
            />
          </div>
          <Input
            label="Email address"
            type="email"
            value={profile.email}
            onChange={(value) => setProfile((prev) => ({ ...prev, email: value }))}
          />
          <Input
            label="Job title"
            value={profile.jobTitle}
            onChange={(value) => setProfile((prev) => ({ ...prev, jobTitle: value }))}
          />
          <Input
            label="Phone"
            type="tel"
            value={profile.phone}
            onChange={(value) => setProfile((prev) => ({ ...prev, phone: value }))}
          />
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-[#111827]">Language</label>
            <select
              className="bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm focus:outline-none"
              value={profile.language}
              onChange={(e) => setProfile((prev) => ({ ...prev, language: e.target.value }))}
            >
              <option>English (US)</option>
              <option>English (UK)</option>
            </select>
          </div>
          <div className="flex items-center gap-3">
            <Btn variant="primary" className="w-fit" disabled={saving} onClick={handleSave}>
              {saving ? "Saving…" : "Save profile"}
            </Btn>
            {onLogout && (
              <Btn variant="ghost" className="w-fit text-red-600 hover:bg-red-50" onClick={onLogout}>
                Sign out
              </Btn>
            )}
          </div>
        </div>
      </Card>
    </div>
  );
}
