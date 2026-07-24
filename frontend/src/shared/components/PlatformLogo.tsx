import youtubeLogo from "@/assets/platforms/youtube.png";
import instagramLogo from "@/assets/platforms/instagram.png";
import facebookLogo from "@/assets/platforms/facebook.png";

const LOGO_SRC: Record<string, string> = {
  youtube: youtubeLogo,
  yt: youtubeLogo,
  instagram: instagramLogo,
  ig: instagramLogo,
  facebook: facebookLogo,
  fb: facebookLogo,
};

const FALLBACK_COLORS: Record<string, string> = {
  youtube: "#FF0000",
  instagram: "#E1306C",
  facebook: "#1877F2",
  linkedin: "#0A66C2",
  twitter: "#111827",
  tiktok: "#010101",
};

const FALLBACK_LABEL: Record<string, string> = {
  youtube: "YT",
  instagram: "IG",
  facebook: "FB",
  linkedin: "in",
  twitter: "X",
  tiktok: "TK",
};

function normalizePlatform(platform: string): string {
  const raw = (platform || "").trim().toLowerCase();
  if (raw === "yt" || raw.includes("youtube")) return "youtube";
  if (raw === "ig" || raw.includes("instagram")) return "instagram";
  if (raw === "fb" || raw.includes("facebook")) return "facebook";
  if (raw === "li" || raw.includes("linkedin")) return "linkedin";
  if (raw === "x" || raw.includes("twitter")) return "twitter";
  if (raw.includes("tiktok")) return "tiktok";
  return raw;
}

type PlatformLogoProps = {
  platform: string;
  size?: number;
  className?: string;
  rounded?: "full" | "lg" | "md" | "none";
  title?: string;
};

export function PlatformLogo({
  platform,
  size = 28,
  className = "",
  rounded = "lg",
  title,
}: PlatformLogoProps) {
  const key = normalizePlatform(platform);
  const src = LOGO_SRC[key];
  const radius =
    rounded === "full"
      ? "9999px"
      : rounded === "lg"
        ? "10px"
        : rounded === "md"
          ? "8px"
          : "0";

  if (src) {
    return (
      <img
        src={src}
        alt={title || key}
        width={size}
        height={size}
        className={`object-cover shrink-0 ${className}`}
        style={{ width: size, height: size, borderRadius: radius }}
        draggable={false}
      />
    );
  }

  return (
    <span
      className={`inline-flex items-center justify-center text-white font-bold shrink-0 ${className}`}
      style={{
        width: size,
        height: size,
        borderRadius: radius,
        backgroundColor: FALLBACK_COLORS[key] || "#6B7280",
        fontSize: Math.max(10, Math.floor(size * 0.35)),
      }}
      title={title || key}
    >
      {FALLBACK_LABEL[key] || key.slice(0, 2).toUpperCase()}
    </span>
  );
}

export function platformDisplayName(platform: string): string {
  const key = normalizePlatform(platform);
  const names: Record<string, string> = {
    youtube: "YouTube",
    instagram: "Instagram",
    facebook: "Facebook",
    linkedin: "LinkedIn",
    twitter: "Twitter",
    tiktok: "TikTok",
  };
  return names[key] || platform;
}
