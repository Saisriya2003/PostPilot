import { useRef, useState, useEffect, type ReactNode } from "react";
import { Page } from "@/shared/types";
import { Btn, Card, PlatformLogo } from "@/shared/components/primitives";
import { ArrowRight, Check, ChevronLeft, ChevronRight, Heart, MessageCircle, MoreHorizontal, Play, RefreshCw, Send, Share2, Sparkles, ThumbsUp, Upload, Bookmark } from "lucide-react";

type PlatformCustomization = {
  postType: string;
  cta: string;
  visibility: string;
  mention: string;
  altText: string;
  link: string;
  madeForKids: boolean;
  commentsEnabled: boolean;
};

/** Wall-clock parts for Asia/Kolkata (IST = UTC+5:30). */
function getIstParts(date = new Date()) {
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(date);
  const get = (type: string) => parts.find((p) => p.type === type)?.value || "00";
  return {
    date: `${get("year")}-${get("month")}-${get("day")}`,
    hour: parseInt(get("hour"), 10),
    minute: parseInt(get("minute"), 10),
  };
}

/** Default schedule slot: ~1 hour from now in IST (rounded up to next 5 minutes). */
function getDefaultScheduleSlot(minutesAhead = 60) {
  const ist = getIstParts(new Date(Date.now() + minutesAhead * 60 * 1000));
  const rounded = Math.ceil(ist.minute / 5) * 5;
  let hour = ist.hour;
  let minute = rounded;
  if (minute >= 60) {
    hour = (hour + 1) % 24;
    minute = 0;
  }
  return {
    date: ist.date,
    time: `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`,
  };
}

function istWallTimeToUtcIso(dateStr: string, timeStr: string): string {
  const [y, m, d] = dateStr.split("-").map((v) => parseInt(v, 10));
  const [hh, mm] = timeStr.split(":").map((v) => parseInt(v, 10));
  const offsetMinutes = 5 * 60 + 30;
  const totalMinutes = hh * 60 + mm - offsetMinutes;
  const dayAdjust = Math.floor(totalMinutes / (24 * 60));
  const minsInDay = ((totalMinutes % (24 * 60)) + 24 * 60) % (24 * 60);
  const utcHour = Math.floor(minsInDay / 60);
  const utcMinute = minsInDay % 60;
  return new Date(Date.UTC(y, m - 1, d + dayAdjust, utcHour, utcMinute, 0)).toISOString();
}

async function requestVideoAnalysis(file: File, tone: string, platform?: string) {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("tone", tone);
  formData.append("mode", "generate");
  formData.append("enable_diarization", "false");
  formData.append("use_llm_caption", "false");
  formData.append("fast_mode", "true");
  if (platform) {
    formData.append("platform", platform);
  }

  console.log("Sending video analysis request", { fileName: file.name, platform });
  const response = await fetch("http://127.0.0.1:8000/api/v1/media/analyze-video", {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const errorText = await response.text();
    console.error("Video analysis API error:", response.status, errorText);
    throw new Error(errorText || "Unable to analyze the uploaded video.");
  }

  return response.json() as Promise<{
    caption: string;
    platform_caption?: string;
    hashtags: string[];
    trending_hashtags?: string[];
    title: string;
    cta: string;
    emojiSuggestions: string[];
    analysis: Record<string, unknown>;
    transcription?: { full_text?: string };
  }>;
}

async function requestPlatformCaptions(
  insights: Record<string, unknown>,
  platforms: string[],
  tone: string,
  hashtagCount?: number
) {
  const response = await fetch("http://127.0.0.1:8000/api/v1/media/generate-platform-captions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      insights,
      platforms,
      tone,
      ...(hashtagCount ? { hashtag_count: hashtagCount } : {}),
    }),
  });

  if (!response.ok) {
    const errorText = await response.text();
    console.error("Platform caption API error:", response.status, errorText);
    throw new Error(errorText || "Unable to generate platform captions.");
  }

  return response.json() as Promise<{
    success: boolean;
    platforms: Record<
      string,
      {
        caption: string;
        hashtags: string[];
        trending_hashtags?: string[];
        platform_caption?: string;
        title?: string;
      }
    >;
  }>;
}

function buildCaptionInsights(videoAnalysis: any): Record<string, unknown> {
  const analysis = (videoAnalysis?.analysis || {}) as Record<string, unknown>;
  return {
    transcript:
      analysis.transcript ||
      videoAnalysis?.transcription?.full_text ||
      analysis.audio_summary ||
      "",
    audio_summary:
      analysis.audio_summary ||
      analysis.transcript ||
      videoAnalysis?.transcription?.full_text ||
      "",
    descriptions: analysis.descriptions || [],
    on_screen_text: analysis.on_screen_text || [],
    tagged_objects: analysis.tagged_objects || [],
  };
}

export function CreatePostPage({ navigate }: { navigate: (p: Page) => void }) {
  const [step, setStep] = useState(0);
  const [selectedPlatforms, setSelectedPlatforms] = useState<string[]>([]);
  const [selectedAccounts, setSelectedAccounts] = useState<any[]>([]); // Store full account objects
  const [platformCaptions, setPlatformCaptions] = useState<Record<string, string>>({});
  const [platformHashtags, setPlatformHashtags] = useState<Record<string, string[]>>({});
  const [platformTagInput, setPlatformTagInput] = useState<Record<string, string>>({});
  const [extraHashtagCount, setExtraHashtagCount] = useState(5);
  const [platformCustomizations, setPlatformCustomizations] = useState<Record<string, PlatformCustomization>>({});
  const [previewLayout, setPreviewLayout] = useState<"mobile" | "desktop">("mobile");
  const [platformTab, setPlatformTab] = useState("");
  const tone = "Professional";
  const [feedback, setFeedback] = useState<string | null>(null);
  const [uploadedFiles, setUploadedFiles] = useState<
    Array<{ id: string; name: string; type: string; size: string; previewUrl?: string; file: File }>
  >([]);
  const [videoAnalysis, setVideoAnalysis] = useState<any>(null);
  const [isGeneratingCaptions, setIsGeneratingCaptions] = useState(false);
  const [regeneratingKey, setRegeneratingKey] = useState<string | null>(null);
  const [isAnalyzingVideo, setIsAnalyzingVideo] = useState(false);
  const [connectedAccounts, setConnectedAccounts] = useState<any[]>([]);
  
  // ⭐ NEW: Scheduling state
  const [scheduleNow, setScheduleNow] = useState(true);
  const [publishResults, setPublishResults] = useState<
    Array<{ platform: string; status: string; external_url?: string; error_message?: string }>
  >([]);
  const [isPublishing, setIsPublishing] = useState(false);
  const [completionMode, setCompletionMode] = useState<"publish" | "schedule" | null>(null);
  const [scheduleDate, setScheduleDate] = useState<string>(() => getDefaultScheduleSlot().date);
  const [scheduleTime, setScheduleTime] = useState<string>(() => getDefaultScheduleSlot().time);
  const [timezone, setTimezone] = useState<string>("Asia/Kolkata");

  const ensureFutureScheduleDefaults = () => {
    const slot = getDefaultScheduleSlot();
    if (!scheduleDate || !scheduleTime) {
      setScheduleDate(slot.date);
      setScheduleTime(slot.time);
      return;
    }
    const ms = Date.parse(istWallTimeToUtcIso(scheduleDate, scheduleTime));
    if (!Number.isFinite(ms) || ms <= Date.now() + 60_000) {
      setScheduleDate(slot.date);
      setScheduleTime(slot.time);
    }
  };
  
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const STEPS = ["Upload Media", "Platforms", "Caption", "Customize", "Preview", "Validate", "Schedule", "Publishing", "Success"];
  const PLATFORMS = [
    { id: "youtube", label: "YouTube", color: "#FF0000", desc: "Videos, Shorts" },
    { id: "instagram", label: "Instagram", color: "#E1306C", desc: "Photos, Reels, Stories" },
    { id: "linkedin", label: "LinkedIn", color: "#0077B5", desc: "Posts, Articles" },
    { id: "twitter", label: "Twitter", color: "#1DA1F2", desc: "Tweets, Media" },
    { id: "facebook", label: "Facebook", color: "#1877F2", desc: "Posts, Videos" },
    { id: "tiktok", label: "TikTok", color: "#010101", desc: "Short Videos" },
  ];

  const CTA_OPTIONS = ["Watch Now", "Learn More", "Shop Now", "Sign Up", "Book Now", "Play Video"];
  const VISIBILITY_OPTIONS = ["Public", "Private"];
  const POST_TYPE_OPTIONS: Record<string, string[]> = {
    youtube: ["Post", "Short"],
    instagram: ["Post", "Reel"],
    linkedin: ["Post"],
    twitter: ["Post"],
    facebook: ["Post", "Reel"],
    tiktok: ["Post", "Short"],
  };

  const defaultCustomization = (platformId: string): PlatformCustomization => ({
    postType: POST_TYPE_OPTIONS[platformId]?.[0] || "Post",
    cta: "",
    visibility: "Public",
    mention: "",
    altText: "",
    link: "",
    madeForKids: false,
    commentsEnabled: true,
  });

  const normalizePostTypeOption = (platformId: string, postType?: string) => {
    const options = POST_TYPE_OPTIONS[platformId] || ["Post"];
    if (postType && options.includes(postType)) return postType;
    const lower = (postType || "").toLowerCase();
    if (lower.includes("short")) {
      return options.find((o) => o.toLowerCase().includes("short")) || options[0];
    }
    if (lower.includes("reel")) {
      return options.find((o) => o.toLowerCase().includes("reel")) || options[0];
    }
    if (lower.includes("story")) {
      return options.find((o) => o.toLowerCase().includes("story")) || options[0];
    }
    return options[0];
  };

  const getPlatformCustomizations = (platformId: string): PlatformCustomization => {
    const defaults = defaultCustomization(platformId);
    const existing = platformCustomizations[platformId];
    if (!existing) return defaults;
    return {
      ...defaults,
      ...existing,
      postType: normalizePostTypeOption(platformId, existing.postType),
      madeForKids: Boolean(existing.madeForKids),
      commentsEnabled: existing.commentsEnabled !== false,
      visibility: existing.visibility === "Private" ? "Private" : "Public",
    };
  };

  const showFeedback = (message: string) => {
    setFeedback(message);
    window.setTimeout(() => setFeedback(null), 2200);
  };

  useEffect(() => {
    setPlatformCustomizations((prev) => {
      const next: Record<string, PlatformCustomization> = {};
      selectedPlatforms.forEach((platformId) => {
        const defaults = defaultCustomization(platformId);
        const existing = prev[platformId];
        next[platformId] = existing
          ? {
              ...defaults,
              ...existing,
              postType: normalizePostTypeOption(platformId, existing.postType),
              madeForKids: Boolean(existing.madeForKids),
              commentsEnabled: existing.commentsEnabled !== false,
              visibility: existing.visibility === "Private" ? "Private" : "Public",
            }
          : defaults;
      });
      return next;
    });
  }, [selectedPlatforms]);

  const updatePlatformCustomization = (platformId: string, patch: Partial<PlatformCustomization>) => {
    setPlatformCustomizations((prev) => ({
      ...prev,
      [platformId]: {
        ...getPlatformCustomizations(platformId),
        ...patch,
      },
    }));
  };

  const accountMatchesPlatform = (acc: any, platformId: string) => {
    const provider = String(acc?.provider || "").toLowerCase();
    return provider === String(platformId).toLowerCase();
  };

  const normalizeHashtag = (value: string) => {
    const text = value.trim();
    if (!text) return "";
    const cleaned = text.startsWith("#") ? text.slice(1) : text;
    return `#${cleaned.replace(/[^A-Za-z0-9]/g, "")}`;
  };

  const handleAddHashtag = (platformId: string) => {
    const value = normalizeHashtag(platformTagInput[platformId] || "");
    if (!value) return;

    setPlatformHashtags((prev) => {
      const existing = prev[platformId] || [];
      if (existing.includes(value)) return prev;
      return {
        ...prev,
        [platformId]: [...existing, value],
      };
    });
    setPlatformTagInput((prev) => ({ ...prev, [platformId]: "" }));
  };

  const handleRemoveHashtag = (platformId: string, tag: string) => {
    setPlatformHashtags((prev) => ({
      ...prev,
      [platformId]: (prev[platformId] || []).filter((item) => item !== tag),
    }));
  };

  // Fetch connected accounts on mount
  useEffect(() => {
    fetchConnectedAccounts();
  }, []);

  const fetchConnectedAccounts = async () => {
    try {
      // TODO: Get actual user_id from auth context/session
      const userId = 1; // Changed from 2 to 1 - YouTube account is connected to user 1
      const response = await fetch(`http://127.0.0.1:8000/api/v1/social-accounts/?user_id=${userId}`);
      if (response.ok) {
        const accounts = await response.json();
        setConnectedAccounts(accounts);
      }
    } catch (error) {
      console.error("Failed to fetch connected accounts:", error);
    }
  };

  // Generate platform-specific captions from cached insights (one fast API call)
  const generatePlatformCaptions = async () => {
    if (!videoAnalysis || selectedPlatforms.length === 0) {
      showFeedback("Please select a video and at least one platform first.");
      return;
    }

    setIsGeneratingCaptions(true);
    try {
      const insights = buildCaptionInsights(videoAnalysis);
      const response = await requestPlatformCaptions(insights, selectedPlatforms, tone);
      const captions: Record<string, string> = {};
      const hashtagsByPlatform: Record<string, string[]> = {};

      for (const platformId of selectedPlatforms) {
        const item = response.platforms?.[platformId];
        captions[platformId] = stripHashtagsFromCaption(
          item?.caption || videoAnalysis.caption || ""
        );
        hashtagsByPlatform[platformId] = item?.hashtags || videoAnalysis.hashtags || [];
      }

      setPlatformCaptions(captions);
      setPlatformHashtags(hashtagsByPlatform);
      showFeedback("Platform-specific captions generated!");
    } catch (error: any) {
      console.error("Platform caption generation failed", error);
      showFeedback(error?.message || "Failed to generate captions. Please try again.");
    } finally {
      setIsGeneratingCaptions(false);
    }
  };

  const stripHashtagsFromCaption = (caption: string) => {
    return (caption || "")
      .replace(/(?:\n\n)?(?:#[A-Za-z0-9_]+(?:\s+#[A-Za-z0-9_]+)*)\s*$/g, "")
      .replace(/#[A-Za-z0-9_]+/g, "")
      .replace(/\n{3,}/g, "\n\n")
      .replace(/[ \t]{2,}/g, " ")
      .trim();
  };

  const regeneratePlatformContent = async (
    platformId: string,
    mode: "caption" | "hashtags" | "both" = "both"
  ) => {
    if (!videoAnalysis) {
      showFeedback("Analyze a video first, then regenerate.");
      return;
    }

    const key = `${platformId}:${mode}`;
    setRegeneratingKey(key);
    try {
      const insights = buildCaptionInsights(videoAnalysis);
      const existingHashtags = platformHashtags[platformId] || [];
      const extraCount = Math.max(1, Math.min(20, Number(extraHashtagCount) || 5));
      const requestedCount =
        mode === "hashtags"
          ? Math.min(30, existingHashtags.length + extraCount)
          : undefined;

      const response = await requestPlatformCaptions(
        insights,
        [platformId],
        tone,
        requestedCount
      );
      const item = response.platforms?.[platformId];
      if (!item) {
        throw new Error("No content returned for this platform.");
      }

      if (mode === "caption" || mode === "both") {
        const nextCaption = stripHashtagsFromCaption(item.caption || "");
        setPlatformCaptions((prev) => ({
          ...prev,
          [platformId]: nextCaption,
        }));
        if (mode === "both") {
          setPlatformHashtags((prev) => ({
            ...prev,
            [platformId]: item.hashtags || [],
          }));
        }
      }

      if (mode === "hashtags") {
        const existing = existingHashtags;
        const existingSet = new Set(existing.map((t) => t.toLowerCase()));
        const candidates = [
          ...(item.hashtags || []),
          ...(item.trending_hashtags || []),
          ...(videoAnalysis?.trending_hashtags || []),
          ...(videoAnalysis?.hashtags || []),
        ]
          .map((tag: string) => (tag.startsWith("#") ? tag : `#${tag}`))
          .filter((tag: string) => tag.length > 2 && !existingSet.has(tag.toLowerCase()));

        const uniqueExtras: string[] = [];
        for (const tag of candidates) {
          const lower = tag.toLowerCase();
          if (existingSet.has(lower)) continue;
          existingSet.add(lower);
          uniqueExtras.push(tag);
          if (uniqueExtras.length >= extraCount) break;
        }

        const nextHashtags = [...existing, ...uniqueExtras].slice(0, 30);
        setPlatformHashtags((prev) => ({ ...prev, [platformId]: nextHashtags }));
        // Keep caption text-only (do not append hashtags)
        setPlatformCaptions((prev) => ({
          ...prev,
          [platformId]: stripHashtagsFromCaption(prev[platformId] || item.caption || ""),
        }));
        showFeedback(
          uniqueExtras.length > 0
            ? `Kept defaults and added ${uniqueExtras.length} more hashtag(s).`
            : "No new hashtags found — try a different count or tone."
        );
        return;
      }

      showFeedback(
        mode === "caption"
          ? "Caption regenerated!"
          : "Caption and hashtags regenerated!"
      );
    } catch (error: any) {
      console.error("Regenerate failed", error);
      showFeedback(error?.message || "Failed to regenerate. Please try again.");
    } finally {
      setRegeneratingKey(null);
    }
  };

  const handleFileSelection = (event: React.ChangeEvent<HTMLInputElement>) => {
    const selected = Array.from(event.target.files ?? []);
    if (!selected.length) return;

    setUploadedFiles((prev) => {
      prev.forEach((f) => {
        if (f.previewUrl) URL.revokeObjectURL(f.previewUrl);
      });
      return selected.map((file) => ({
        id: `${file.name}-${file.size}-${file.lastModified}`,
        name: file.name,
        type: file.type.startsWith("video") ? "video" : "image",
        size: `${(file.size / (1024 * 1024)).toFixed(1)} MB`,
        previewUrl:
          file.type.startsWith("image") || file.type.startsWith("video")
            ? URL.createObjectURL(file)
            : undefined,
        file,
      }));
    });
    showFeedback("Video selected!");
    event.target.value = "";
  };

  const handleContinueFromUpload = async () => {
    if (!uploadedFiles.length) {
      showFeedback("Please select a video file to continue.");
      return;
    }

    setIsAnalyzingVideo(true);
    // Analyze video
    try {
      const videoFile = uploadedFiles[0].file;
      const analysis = await requestVideoAnalysis(videoFile, tone);
      console.log("Video analysis response", analysis);
      setVideoAnalysis(analysis);
      showFeedback("Video analyzed successfully!");
      setStep(1); // Go to platform selection
    } catch (error: any) {
      console.error("Video analysis failed", error);
      showFeedback(error?.message || "Failed to analyze video. Please try again.");
    } finally {
      setIsAnalyzingVideo(false);
    }
  };

  const handlePlatformSelection = () => {
    if (selectedPlatforms.length === 0) {
      showFeedback("Please select at least one platform.");
      return;
    }
    setStep(2); // Go to caption generation
    setPlatformTab(selectedPlatforms[0]);
    generatePlatformCaptions();
  };

  const handlePublish = async () => {
    if (isPublishing) return;

    try {
      setIsPublishing(true);
      setPublishResults([]);
      setCompletionMode(null);
      console.log("=== PUBLISH FLOW START ===");

      if (!scheduleNow) {
        if (!scheduleDate || !scheduleTime) {
          showFeedback("Please select a date and time for scheduling");
          return;
        }
        const scheduledUtcMs = Date.parse(istWallTimeToUtcIso(scheduleDate, scheduleTime));
        if (!Number.isFinite(scheduledUtcMs) || scheduledUtcMs <= Date.now() + 60_000) {
          showFeedback("Scheduled time must be at least 1 minute in the future (IST).");
          return;
        }
      }

      const videoFile = uploadedFiles[0];
      if (!videoFile?.file) {
        showFeedback("No video file selected");
        return;
      }

      // Rebuild accounts from selection if needed
      let accountsToUse = selectedAccounts.filter(
        (acc: any) =>
          selectedPlatforms.some((p) => accountMatchesPlatform(acc, p)) &&
          (acc.is_connected !== false) &&
          acc.platform_id != null
      );
      if (!accountsToUse.length) {
        accountsToUse = connectedAccounts.filter(
          (acc: any) =>
            selectedPlatforms.some((p) => accountMatchesPlatform(acc, p)) &&
            acc.is_connected !== false &&
            acc.platform_id != null
        );
        setSelectedAccounts(accountsToUse);
      }

      const platformIds = Array.from(
        new Set(accountsToUse.map((acc: any) => acc.platform_id).filter((id: any) => id != null))
      );

      if (!selectedPlatforms.length) {
        throw new Error("Please select at least one platform.");
      }
      if (platformIds.length === 0) {
        throw new Error(
          "No connected accounts found for the selected platforms. Connect accounts first."
        );
      }

      const missingPlatforms = selectedPlatforms.filter(
        (p) => !accountsToUse.some((acc: any) => accountMatchesPlatform(acc, p))
      );
      if (missingPlatforms.length) {
        throw new Error(
          `Missing connected accounts for: ${missingPlatforms.join(", ")}. Reconnect and try again.`
        );
      }

      showFeedback("Uploading video file...");
      const formData = new FormData();
      formData.append("file", videoFile.file);

      const uploadResponse = await fetch("http://127.0.0.1:8000/api/v1/media/upload", {
        method: "POST",
        body: formData,
      });

      if (!uploadResponse.ok) {
        const errorData = await uploadResponse.text();
        console.error("Upload failed:", errorData);
        throw new Error("Failed to upload video file");
      }

      const uploadResult = await uploadResponse.json();

      showFeedback("Creating post...");
      const userId = accountsToUse[0]?.user_id || 1;
      const firstPlatform = selectedPlatforms[0];
      const caption = stripHashtagsFromCaption(
        platformCaptions[firstPlatform] || videoAnalysis?.caption || ""
      );
      const cleanedCaptions = Object.fromEntries(
        selectedPlatforms.map((id) => [
          id,
          stripHashtagsFromCaption(platformCaptions[id] || videoAnalysis?.caption || ""),
        ])
      );
      const cleanedHashtags = Object.fromEntries(
        selectedPlatforms.map((id) => [
          id,
          platformHashtags[id] || videoAnalysis?.hashtags || [],
        ])
      );
      const cleanedCustomizations = Object.fromEntries(
        selectedPlatforms.map((id) => [id, getPlatformCustomizations(id)])
      );

      const postData = {
        title: videoAnalysis?.title || "Video Upload",
        caption,
        user_id: userId,
        video_file_path: uploadResult.file_path,
        video_file_url: uploadResult.file_url,
        hashtags: cleanedHashtags[firstPlatform] || videoAnalysis?.hashtags || [],
        post_metadata: {
          platform_captions: cleanedCaptions,
          platform_hashtags: cleanedHashtags,
          platform_customizations: cleanedCustomizations,
          analysis: videoAnalysis?.analysis || {},
        },
      };

      const createResponse = await fetch("http://127.0.0.1:8000/api/v1/posts/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(postData),
      });

      if (!createResponse.ok) {
        const errorData = await createResponse.text();
        console.error("Create post failed:", errorData);
        throw new Error("Failed to create post");
      }

      const post = await createResponse.json();

      if (scheduleNow) {
        showFeedback("Publishing to platforms...");
        const publishUrl = `http://127.0.0.1:8000/api/v1/posts/${post.id}/publish?${platformIds
          .map((id: number) => `platform_ids=${id}`)
          .join("&")}`;

        const publishResponse = await fetch(publishUrl, { method: "POST" });
        if (!publishResponse.ok) {
          let detail = "Failed to publish";
          try {
            const errorData = await publishResponse.json();
            detail = errorData.detail || detail;
          } catch {
            /* ignore */
          }
          throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
        }

        const result = await publishResponse.json();
        const platforms = result.platforms || [];
        setPublishResults(platforms);

        const failedPlatforms = platforms.filter((p: any) => p.status === "failed");
        const successfulPlatforms = platforms.filter((p: any) => p.status === "published");

        if (failedPlatforms.length > 0 && successfulPlatforms.length === 0) {
          const errorMessages = failedPlatforms
            .map((p: any) => `${p.platform}: ${p.error_message}`)
            .join("\n");
          throw new Error(`Publishing failed:\n${errorMessages}`);
        }

        if (successfulPlatforms.length === 0 && !platforms.length) {
          showFeedback("Published successfully!");
        } else if (successfulPlatforms.length > 0) {
          showFeedback(
            failedPlatforms.length
              ? `Published to ${successfulPlatforms.length} platform(s); ${failedPlatforms.length} failed.`
              : "Published successfully to all platforms!"
          );
        } else {
          throw new Error("No platforms were successfully published to");
        }
        setCompletionMode("publish");
      } else {
        showFeedback("Scheduling post...");
        const scheduledDateTime = istWallTimeToUtcIso(scheduleDate, scheduleTime);

        const scheduleResponse = await fetch(
          `http://127.0.0.1:8000/api/v1/posts/${post.id}/schedule`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              scheduled_for: scheduledDateTime,
              timezone: timezone || "Asia/Kolkata",
              platform_ids: platformIds,
            }),
          }
        );

        if (!scheduleResponse.ok) {
          let detail = "Failed to schedule post";
          try {
            const errorData = await scheduleResponse.json();
            detail =
              typeof errorData.detail === "string"
                ? errorData.detail
                : JSON.stringify(errorData.detail || detail);
          } catch {
            /* ignore */
          }
          throw new Error(detail);
        }

        const displayStr = new Date(scheduledDateTime).toLocaleString("en-IN", {
          timeZone: timezone || "Asia/Kolkata",
        });
        setPublishResults(
          selectedPlatforms.map((id) => ({
            platform: id,
            status: "scheduled",
          }))
        );
        setCompletionMode("schedule");
        showFeedback(`Post scheduled for ${displayStr}!`);
      }

      setStep(8);
    } catch (error: any) {
      console.error("Publish error:", error);
      showFeedback(error.message || "Failed to publish. Please try again.");
    } finally {
      setIsPublishing(false);
    }
  };

  return (
    <div className="flex flex-col gap-4 w-full">
      {/* Progress Steps */}
      <Card className="p-4 w-full">
        <div className="flex items-center gap-1 overflow-x-auto">
          {STEPS.map((s, i) => (
            <div key={s} className="flex items-center gap-1 flex-shrink-0">
              <button
                onClick={() => i < step && setStep(i)}
                className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                  i === step
                    ? "bg-[#0F766E] text-white"
                    : i < step
                    ? "text-[#0F766E] hover:bg-[#ECFDF5]"
                    : "text-[#9CA3AF]"
                }`}
              >
                <span
                  className={`w-5 h-5 rounded-full flex items-center justify-center text-[10px] font-bold ${
                    i < step
                      ? "bg-[#0F766E] text-white"
                      : i === step
                      ? "bg-white text-[#0F766E]"
                      : "bg-[#F1F0EE] text-[#9CA3AF]"
                  }`}
                >
                  {i < step ? <Check className="w-3 h-3" /> : i + 1}
                </span>
                {s}
              </button>
              {i < STEPS.length - 1 && <ChevronRight className="w-3 h-3 text-[#E7E5E4]" />}
            </div>
          ))}
        </div>
      </Card>

      {/* Step 0: Upload Video */}
      {step === 0 && (
        <Card className="p-6 md:p-8 w-full overflow-hidden">
          <div className="mb-5">
            <h2 className="text-lg font-semibold text-[#111827] mb-1">Upload Video</h2>
            <p className="text-sm text-[#6B7280]">Upload a video to post on your social media accounts.</p>
          </div>

          {uploadedFiles.length > 0 ? (
            <div className="flex flex-col gap-4 w-full">
              <p className="text-sm font-medium text-[#111827]">Selected Video</p>

              {uploadedFiles.map((file) => (
                <div
                  key={file.id}
                  className="mx-auto rounded-xl border border-[#E7E5E4] overflow-hidden bg-white"
                  style={{ width: "min(520px, 100%)" }}
                >
                  <div className="relative bg-[#111111] w-full" style={{ height: 280 }}>
                    {file.previewUrl && file.type === "video" ? (
                      <video
                        src={file.previewUrl}
                        controls
                        playsInline
                        className="absolute inset-0 w-full h-full object-contain object-center"
                      />
                    ) : (
                      <div className="absolute inset-0 grid place-items-center text-2xl text-white">🎥</div>
                    )}
                  </div>
                  <div className="px-4 py-2.5 border-t border-[#E7E5E4] text-left">
                    <p className="text-sm font-medium text-[#111827] truncate">{file.name}</p>
                    <p className="text-xs text-[#6B7280]">{file.size}</p>
                  </div>
                </div>
              ))}

              <div
                className="border border-dashed border-[#E7E5E4] rounded-xl px-4 py-3 flex items-center justify-between gap-3 hover:border-[#0F766E]/40 hover:bg-[#ECFDF5]/20 transition-all cursor-pointer group w-full"
                onClick={() => fileInputRef.current?.click()}
              >
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-9 h-9 rounded-lg bg-[#F1F0EE] group-hover:bg-[#ECFDF5] flex items-center justify-center shrink-0 transition-all">
                    <Upload className="w-4 h-4 text-[#9CA3AF] group-hover:text-[#0F766E] transition-colors" />
                  </div>
                  <div className="min-w-0 text-left">
                    <p className="text-sm font-medium text-[#111827]">Replace media</p>
                    <p className="text-xs text-[#9CA3AF]">MP4, MOV, AVI, WebM</p>
                  </div>
                </div>
                <Btn
                  variant="secondary"
                  size="sm"
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    fileInputRef.current?.click();
                  }}
                >
                  Browse
                </Btn>
                <input ref={fileInputRef} type="file" accept="video/*" className="hidden" onChange={handleFileSelection} />
              </div>
            </div>
          ) : (
            <div
              className="border-2 border-dashed border-[#E7E5E4] rounded-2xl py-16 text-center hover:border-[#0F766E]/40 hover:bg-[#ECFDF5]/20 transition-all cursor-pointer group flex flex-col items-center justify-center px-6"
              onClick={() => fileInputRef.current?.click()}
            >
              <div className="w-14 h-14 rounded-2xl bg-[#F1F0EE] group-hover:bg-[#ECFDF5] flex items-center justify-center mb-4 transition-all">
                <Upload className="w-7 h-7 text-[#9CA3AF] group-hover:text-[#0F766E] transition-colors" />
              </div>
              <p className="font-medium text-[#111827] mb-1">Drop video here or click to browse</p>
              <p className="text-sm text-[#9CA3AF]">MP4, MOV, AVI, WebM (Max 500MB)</p>
              <Btn
                variant="secondary"
                size="sm"
                className="mt-4"
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  fileInputRef.current?.click();
                }}
              >
                Browse files
              </Btn>
              <input ref={fileInputRef} type="file" accept="video/*" className="hidden" onChange={handleFileSelection} />
            </div>
          )}

          {feedback && (
            <div className="mt-4 rounded-lg border border-[#0F766E]/20 bg-[#ECFDF5] px-3 py-2 text-sm text-[#0F766E]">
              {feedback}
            </div>
          )}
        </Card>
      )}

      {/* Step 1: Select Platforms */}
      {step === 1 && (
        <Card className="p-8 w-full">
          <h2 className="text-lg font-semibold text-[#111827] mb-1">Select Platforms</h2>
          <p className="text-sm text-[#6B7280] mb-6">Choose which social media platforms to post your video to.</p>

          <div className="grid grid-cols-2 gap-4">
            {PLATFORMS.map((platform) => {
              const isSelected = selectedPlatforms.includes(platform.id);
              // Check if user has connected account for this platform
              const hasAccount = connectedAccounts.some(
                (acc: any) => accountMatchesPlatform(acc, platform.id) && acc.is_connected !== false
              );

              return (
                <button
                  key={platform.id}
                  type="button"
                  onClick={() => {
                    if (!hasAccount) {
                      showFeedback(`Please connect your ${platform.label} account first.`);
                      return;
                    }
                    const isSelected = selectedPlatforms.includes(platform.id);
                    if (isSelected) {
                      setSelectedPlatforms((prev) => prev.filter((p) => p !== platform.id));
                      setSelectedAccounts((prev) =>
                        prev.filter((acc) => !accountMatchesPlatform(acc, platform.id))
                      );
                    } else {
                      setSelectedPlatforms((prev) => [...prev, platform.id]);
                      // Find and add the account
                      const account = connectedAccounts.find(
                        (acc: any) =>
                          accountMatchesPlatform(acc, platform.id) && acc.is_connected !== false
                      );
                      if (account) {
                        setSelectedAccounts((prev) => [...prev, account]);
                      }
                    }
                  }}
                  disabled={!hasAccount}
                  className={`rounded-xl border-2 transition-all p-5 text-left ${
                    !hasAccount
                      ? "opacity-50 border-[#F3F4F6] bg-[#FAFAFA] cursor-not-allowed"
                      : isSelected
                      ? "border-[#0F766E] bg-[#ECFDF5]"
                      : "border-[#E7E5E4] hover:border-[#0F766E]/30 bg-white"
                  }`}
                >
                  <div className="flex items-center gap-4">
                    <PlatformLogo platform={platform.id} size={48} rounded="lg" />
                    <div className="flex-1">
                      <p className="font-medium text-[#111827]">{platform.label}</p>
                      <p className="text-xs text-[#9CA3AF]">{platform.desc}</p>
                      {!hasAccount && <p className="text-xs text-red-500 mt-1">Not connected</p>}
                    </div>
                    <div
                      className={`w-5 h-5 rounded-full border-2 flex items-center justify-center transition-all flex-shrink-0 ${
                        isSelected ? "bg-[#0F766E] border-[#0F766E]" : "border-[#E7E5E4]"
                      }`}
                    >
                      {isSelected && <Check className="w-3 h-3 text-white" />}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>

          {selectedPlatforms.length > 0 && (
            <div className="mt-6 p-4 bg-[#ECFDF5] rounded-lg border border-[#0F766E]/20">
              <p className="text-sm font-medium text-[#0F766E]">
                ✓ {selectedPlatforms.length} platform{selectedPlatforms.length > 1 ? "s" : ""} selected
              </p>
            </div>
          )}

          {feedback && (
            <div className="mt-4 rounded-lg border border-[#0F766E]/20 bg-[#ECFDF5] px-3 py-2 text-sm text-[#0F766E]">
              {feedback}
            </div>
          )}
        </Card>
      )}

      {/* Step 2: Generate & Review Captions */}
      {step === 2 && (
        <Card className="p-8">
          <div className="flex items-start justify-between gap-3 mb-6">
            <div>
              <h2 className="text-lg font-semibold text-[#111827] mb-1">Platform-Specific Captions</h2>
              <p className="text-sm text-[#6B7280]">
                AI-generated captions optimized for each platform. Edit as needed.
              </p>
            </div>
            <Btn
              variant="secondary"
              size="sm"
              type="button"
              disabled={isGeneratingCaptions || !!regeneratingKey || !videoAnalysis}
              onClick={() => generatePlatformCaptions()}
            >
              <RefreshCw className={`w-4 h-4 ${isGeneratingCaptions ? "animate-spin" : ""}`} />
              Regenerate all
            </Btn>
          </div>

          {isGeneratingCaptions && (
            <div className="flex items-center justify-center p-8">
              <div className="flex flex-col items-center gap-3">
                <div className="w-10 h-10 border-4 border-[#0F766E] border-t-transparent rounded-full animate-spin" />
                <p className="text-sm text-[#6B7280]">Generating platform-specific captions...</p>
              </div>
            </div>
          )}

          {!isGeneratingCaptions && (
            <>
              <div className="flex gap-2 mb-6 overflow-x-auto">
                {selectedPlatforms.map((platformId) => {
                  const platform = PLATFORMS.find((p) => p.id === platformId);
                  return (
                    <button
                      key={platformId}
                      onClick={() => setPlatformTab(platformId)}
                      className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium border transition-all whitespace-nowrap ${
                        platformTab === platformId
                          ? "border-[#0F766E] bg-[#ECFDF5] text-[#0F766E]"
                          : "border-[#E7E5E4] text-[#6B7280] hover:bg-[#F8F8F6]"
                      }`}
                    >
                      <PlatformLogo platform={platformId} size={24} rounded="md" />
                      {platform?.label}
                    </button>
                  );
                })}
              </div>

              {selectedPlatforms.map((platformId) => {
                if (platformTab !== platformId) return null;
                const platform = PLATFORMS.find((p) => p.id === platformId);
                const regeneratingCaption = regeneratingKey === `${platformId}:caption`;
                const regeneratingHashtags = regeneratingKey === `${platformId}:hashtags`;

                return (
                  <div key={platformId} className="flex flex-col gap-4">
                    <div className="flex flex-col gap-2">
                      <div className="flex items-center justify-between gap-3">
                        <label className="text-sm font-medium text-[#111827]">{platform?.label} Caption</label>
                        <button
                          type="button"
                          disabled={!!regeneratingKey || !videoAnalysis}
                          onClick={() => regeneratePlatformContent(platformId, "caption")}
                          className="inline-flex items-center gap-1.5 text-xs font-medium text-[#0F766E] hover:text-[#115E59] disabled:opacity-50"
                        >
                          <RefreshCw className={`w-3.5 h-3.5 ${regeneratingCaption ? "animate-spin" : ""}`} />
                          {regeneratingCaption ? "Regenerating..." : "Regenerate caption"}
                        </button>
                      </div>
                      <textarea
                        value={stripHashtagsFromCaption(platformCaptions[platformId] || "")}
                        onChange={(e) =>
                          setPlatformCaptions((prev) => ({
                            ...prev,
                            [platformId]: stripHashtagsFromCaption(e.target.value),
                          }))
                        }
                        rows={8}
                        className="w-full bg-white border border-[#E7E5E4] rounded-xl px-4 py-3 text-sm text-[#111827] placeholder:text-[#9CA3AF] focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all resize-none"
                        placeholder={`Enter caption for ${platform?.label}...`}
                      />
                      <div className="flex items-center justify-between text-xs text-[#9CA3AF]">
                        <span />
                        <span>
                          {stripHashtagsFromCaption(platformCaptions[platformId] || "").length} characters
                        </span>
                      </div>

                      <div className="mt-3 rounded-xl border border-[#E7E5E4] bg-white p-3 text-sm text-[#374151]">
                        <div className="flex flex-wrap items-center justify-between gap-3 mb-2">
                          <p className="font-medium text-[#111827]">Suggested hashtags</p>
                          <div className="flex items-center gap-2">
                            <label className="flex items-center gap-1.5 text-xs text-[#6B7280]">
                              Extra
                              <input
                                type="number"
                                min={1}
                                max={20}
                                value={extraHashtagCount}
                                onChange={(e) =>
                                  setExtraHashtagCount(
                                    Math.max(1, Math.min(20, Number(e.target.value) || 1))
                                  )
                                }
                                className="w-14 rounded-lg border border-[#E7E5E4] px-2 py-1 text-xs text-[#111827] focus:border-[#0F766E] focus:outline-none"
                              />
                            </label>
                            <button
                              type="button"
                              disabled={!!regeneratingKey || !videoAnalysis}
                              onClick={() => regeneratePlatformContent(platformId, "hashtags")}
                              className="inline-flex items-center gap-1.5 text-xs font-medium text-[#0F766E] hover:text-[#115E59] disabled:opacity-50"
                            >
                              <RefreshCw className={`w-3.5 h-3.5 ${regeneratingHashtags ? "animate-spin" : ""}`} />
                              {regeneratingHashtags ? "Generating..." : "Generate more"}
                            </button>
                          </div>
                        </div>
                        <p className="mb-2 text-[11px] text-[#9CA3AF]">
                          Keeps default hashtags and adds up to {extraHashtagCount} more.
                        </p>
                        <div className="flex flex-wrap gap-2">
                          {(platformHashtags[platformId] || []).length > 0 ? (
                            platformHashtags[platformId].map((tag) => (
                              <button
                                key={tag}
                                type="button"
                                onClick={() => handleRemoveHashtag(platformId, tag)}
                                className="rounded-full border border-[#D1D5DB] bg-[#F9FAFB] px-3 py-1 text-xs text-[#4B5563] hover:bg-[#EFF6FF]"
                              >
                                {tag} ✕
                              </button>
                            ))
                          ) : (
                            <p className="text-xs text-[#9CA3AF]">No hashtags yet — generate or add one.</p>
                          )}
                        </div>
                      </div>

                      <div className="mt-3 flex gap-2">
                        <input
                          value={platformTagInput[platformId] || ""}
                          onChange={(e) =>
                            setPlatformTagInput((prev) => ({ ...prev, [platformId]: e.target.value }))
                          }
                          className="flex-1 rounded-xl border border-[#E7E5E4] px-3 py-2 text-sm text-[#111827] focus:border-[#0F766E] focus:outline-none"
                          placeholder="Add hashtag"
                        />
                        <button
                          type="button"
                          onClick={() => handleAddHashtag(platformId)}
                          className="rounded-xl bg-[#0F766E] px-4 py-2 text-sm font-medium text-white hover:bg-[#115E59]"
                        >
                          Add
                        </button>
                      </div>
                    </div>

                    <div className="p-4 bg-[#F8F8F6] rounded-lg border border-[#E7E5E4]">
                      <p className="text-xs font-semibold uppercase tracking-wide text-[#6B7280] mb-2">
                        Platform Guidelines:
                      </p>
                      {platformId === "youtube" && (
                        <p className="text-xs text-[#111827]">
                          ✓ Title + description format • Max 5000 chars • Include hashtags
                        </p>
                      )}
                      {platformId === "instagram" && (
                        <p className="text-xs text-[#111827]">
                          ✓ Max 2,200 chars • Up to 30 hashtags • Engaging caption
                        </p>
                      )}
                      {platformId === "twitter" && (
                        <p className="text-xs text-[#111827]">
                          ✓ Max 280 chars • 2-3 hashtags • Concise and catchy
                        </p>
                      )}
                      {platformId === "linkedin" && (
                        <p className="text-xs text-[#111827]">
                          ✓ Professional tone • 5-10 hashtags • Max 3000 chars
                        </p>
                      )}
                      {platformId === "tiktok" && (
                        <p className="text-xs text-[#111827]">✓ Max 150 chars • 3-5 hashtags • Fun and engaging</p>
                      )}
                      {platformId === "facebook" && (
                        <p className="text-xs text-[#111827]">
                          ✓ Conversational • Hashtags optional • No strict limit
                        </p>
                      )}
                    </div>
                  </div>
                );
              })}
            </>
          )}

          {feedback && (
            <div className="mt-4 rounded-lg border border-[#0F766E]/20 bg-[#ECFDF5] px-3 py-2 text-sm text-[#0F766E]">
              {feedback}
            </div>
          )}
        </Card>
      )}

      {/* Step 3: Customize */}
      {step === 3 && (
        <Card className="p-8">
          <div className="space-y-6">
            {/* Header */}
            <div className="flex flex-col gap-3 xl:flex-row xl:items-start xl:justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-2xl font-semibold text-[#1F2937]">Customize your posts</h2>
                  <button className="text-[#0F766E] hover:text-[#115E59]">
                    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg">
                      <path d="M10 4V16M4 10H16" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
                    </svg>
                  </button>
                </div>
                <p className="mt-2 max-w-2xl text-sm leading-6 text-[#6B7280]">
                  Tailor your content, hashtags, and settings for each platform to maximize engagement.
                </p>
              </div>
              <div className="flex items-center gap-3 rounded-xl border border-[#E5E7EB] bg-white px-4 py-2">
                <div className="flex -space-x-2">
                  {selectedPlatforms.slice(0, 3).map((platformId) => {
                    const platform = PLATFORMS.find((p) => p.id === platformId);
                    return (
                      <PlatformLogo
                        key={platformId}
                        platform={platformId}
                        size={32}
                        rounded="full"
                        className="border-2 border-white shadow-sm"
                        title={platform?.label}
                      />
                    );
                  })}
                </div>
                <div className="text-sm">
                  <p className="font-medium text-[#1F2937]">
                    {selectedPlatforms.length} Platform{selectedPlatforms.length !== 1 ? 's' : ''} Selected
                  </p>
                  <p className="text-[#6B7280] text-xs">
                    {selectedPlatforms.map(id => PLATFORMS.find(p => p.id === id)?.label).join(', ')}
                  </p>
                </div>
              </div>
            </div>

            {/* Full-width Platform Editor */}
            <div className="w-full max-w-none">
              <div className="space-y-5 w-full">
                {/* Platform Tabs */}
                <div className="rounded-xl border border-[#E5E7EB] bg-white p-5">
                  <div className="mb-4">
                    <p className="text-sm font-semibold text-[#1F2937]">Platform Editor</p>
                    <p className="text-xs text-[#6B7280] mt-1">Select a platform to customize your post</p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {selectedPlatforms.map((platformId) => {
                      const platform = PLATFORMS.find((p) => p.id === platformId);
                      const isActive = platformTab === platformId;
                      return (
                        <button
                          key={platformId}
                          type="button"
                          onClick={() => setPlatformTab(platformId)}
                          className={`flex items-center gap-2 rounded-lg px-4 py-2.5 text-sm font-medium transition-all ${
                            isActive
                              ? "bg-[#0F766E] text-white shadow-sm"
                              : "bg-[#F9FAFB] text-[#6B7280] hover:bg-[#F3F4F6] border border-[#E5E7EB]"
                          }`}
                        >
                          <div
                            className="w-5 h-5 rounded flex items-center justify-center text-[10px] font-bold text-white"
                            style={{ backgroundColor: isActive ? 'white' : platform?.color }}
                          >
                            <span style={{ color: isActive ? platform?.color : 'white' }}>
                              {platform?.label.substring(0, 1).toUpperCase()}
                            </span>
                          </div>
                          {platform?.label}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Platform Content Editor */}
                {selectedPlatforms.map((platformId) => {
                  if (platformTab !== platformId) return null;
                  const platform = PLATFORMS.find((p) => p.id === platformId);
                  const customization = getPlatformCustomizations(platformId);
                  const caption = stripHashtagsFromCaption(platformCaptions[platformId] || "");
                  const maxChars = platformId === "twitter" ? 280 : platformId === "instagram" ? 2200 : 5000;

                  return (
                    <div key={platformId} className="rounded-xl border border-[#E5E7EB] bg-white p-6">
                      {/* Platform Header */}
                      <div className="flex items-center justify-between mb-6 pb-4 border-b border-[#E5E7EB]">
                        <div className="flex items-center gap-3">
                          <PlatformLogo platform={platformId} size={40} rounded="lg" />
                          <div>
                            <p className="text-base font-semibold text-[#1F2937]">{platform?.label}</p>
                            <div className="flex items-center gap-2 mt-1">
                              <span className="px-2 py-0.5 rounded-md bg-[#F3F4F6] text-xs font-medium text-[#6B7280]">
                                {customization.postType}
                              </span>
                              <span
                                className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                                  customization.visibility === "Private"
                                    ? "bg-[#111827] text-white"
                                    : "bg-[#ECFDF5] text-[#0F766E]"
                                }`}
                              >
                                Saved as {customization.visibility === "Private" ? "private" : "public"}
                              </span>
                            </div>
                          </div>
                        </div>
                      </div>

                      {/* Caption Editor */}
                      <div className="space-y-4">
                        {/* Post type + visibility */}
                        <div className="grid gap-4 sm:grid-cols-2">
                          <div>
                            <label className="text-sm font-medium text-[#1F2937] mb-2 block">Post as</label>
                            <div className="flex flex-wrap gap-2">
                              {(POST_TYPE_OPTIONS[platformId] || ["Post"]).map((type) => (
                                <button
                                  key={type}
                                  type="button"
                                  onClick={() => updatePlatformCustomization(platformId, { postType: type })}
                                  className={`rounded-lg px-3 py-2 text-xs font-medium border transition ${
                                    customization.postType === type
                                      ? "bg-[#0F766E] text-white border-[#0F766E]"
                                      : "bg-white text-[#6B7280] border-[#E5E7EB] hover:border-[#0F766E]/40"
                                  }`}
                                >
                                  {type}
                                </button>
                              ))}
                            </div>
                            <p className="mt-1.5 text-[11px] text-[#9CA3AF]">
                              {platformId === "youtube"
                                ? "Short publishes as a YouTube Short; Post as a standard video."
                                : platformId === "instagram" || platformId === "facebook"
                                  ? "Reel publishes to Reels; Post publishes to the feed."
                                  : "Choose how this content should be published."}
                            </p>
                          </div>
                          <div>
                            <label className="text-sm font-medium text-[#1F2937] mb-2 block">Visibility</label>
                            <div className="flex flex-wrap gap-2">
                              {VISIBILITY_OPTIONS.map((option) => (
                                <button
                                  key={option}
                                  type="button"
                                  onClick={() => updatePlatformCustomization(platformId, { visibility: option })}
                                  className={`rounded-lg px-3 py-2 text-xs font-medium border transition ${
                                    customization.visibility === option
                                      ? "bg-[#0F766E] text-white border-[#0F766E]"
                                      : "bg-white text-[#6B7280] border-[#E5E7EB] hover:border-[#0F766E]/40"
                                  }`}
                                >
                                  {option === "Private" ? "Private (followers only)" : option}
                                </button>
                              ))}
                            </div>
                          </div>
                        </div>

                        {/* YouTube-style audience + comments */}
                        {(platformId === "youtube" || platformId === "facebook" || platformId === "instagram") && (
                          <div className="rounded-xl border border-[#E5E7EB] bg-white p-4 space-y-4">
                            {platformId === "youtube" && (
                              <div>
                                <p className="text-sm font-medium text-[#1F2937] mb-2">
                                  Is this video made for kids? (required)
                                </p>
                                <p className="text-xs text-[#6B7280] mb-3">
                                  Regardless of your location, you&apos;re required to comply with the Children&apos;s Online Privacy Protection Act (COPPA) and/or other laws.
                                </p>
                                <div className="space-y-2">
                                  <label className="flex items-center gap-2 text-sm text-[#1F2937] cursor-pointer">
                                    <input
                                      type="radio"
                                      name={`kids-${platformId}`}
                                      checked={customization.madeForKids === true}
                                      onChange={() => updatePlatformCustomization(platformId, { madeForKids: true })}
                                    />
                                    Yes, it&apos;s made for kids
                                  </label>
                                  <label className="flex items-center gap-2 text-sm text-[#1F2937] cursor-pointer">
                                    <input
                                      type="radio"
                                      name={`kids-${platformId}`}
                                      checked={customization.madeForKids === false}
                                      onChange={() => updatePlatformCustomization(platformId, { madeForKids: false })}
                                    />
                                    No, it&apos;s not made for kids
                                  </label>
                                </div>
                              </div>
                            )}
                            <div>
                              <p className="text-sm font-medium text-[#1F2937] mb-2">Comments and ratings</p>
                              <div className="grid gap-3 sm:grid-cols-2">
                                <label className="text-xs text-[#6B7280]">
                                  Comments
                                  <select
                                    value={customization.commentsEnabled ? "On" : "Off"}
                                    onChange={(e) =>
                                      updatePlatformCustomization(platformId, {
                                        commentsEnabled: e.target.value === "On",
                                      })
                                    }
                                    className="mt-1 w-full rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm text-[#1F2937]"
                                  >
                                    <option>On</option>
                                    <option>Off</option>
                                  </select>
                                </label>
                              </div>
                            </div>
                          </div>
                        )}

                        <div>
                          <div className="flex items-center justify-between mb-2">
                            <label className="text-sm font-medium text-[#1F2937]">Caption</label>
                          </div>
                          <div className="relative rounded-xl border border-[#E5E7EB] bg-[#F9FAFB] overflow-hidden">
                            <textarea
                              value={stripHashtagsFromCaption(caption)}
                              onChange={(e) =>
                                setPlatformCaptions((prev) => ({
                                  ...prev,
                                  [platformId]: stripHashtagsFromCaption(e.target.value),
                                }))
                              }
                              rows={10}
                              className="w-full min-h-[220px] bg-transparent px-4 py-3 text-sm text-[#1F2937] placeholder:text-[#9CA3AF] focus:outline-none resize-y"
                              placeholder={`Write the caption for ${platform?.label} (hashtags are managed below)...`}
                            />
                            <div className="flex items-center justify-end px-4 py-2 border-t border-[#E5E7EB] bg-white">
                              <span className="text-xs text-[#6B7280]">
                                {stripHashtagsFromCaption(caption).length}/{maxChars}
                              </span>
                            </div>
                          </div>
                        </div>

                        {/* Hashtags Section */}
                        <div>
                          <div className="flex items-center justify-between mb-2">
                            <label className="text-sm font-medium text-[#1F2937]">
                              {platformId === "youtube" ? "Tags" : "Hashtags"}
                            </label>
                            <span className="text-xs text-[#6B7280]">
                              {platformHashtags[platformId]?.length || 0}/30
                            </span>
                          </div>
                          <div className="rounded-xl border border-[#E5E7EB] bg-white p-4">
                            {/* Added Hashtags */}
                            {platformHashtags[platformId]?.length > 0 && (
                              <div className="flex flex-wrap gap-2 mb-3">
                                {platformHashtags[platformId].map((tag) => (
                                  <button
                                    key={tag}
                                    type="button"
                                    onClick={() => handleRemoveHashtag(platformId, tag)}
                                    className="inline-flex items-center gap-1 px-3 py-1 rounded-lg bg-[#F3F4F6] border border-[#E5E7EB] text-xs font-medium text-[#1F2937] hover:bg-[#E5E7EB] transition"
                                  >
                                    {tag}
                                    <span className="text-[#6B7280]">✕</span>
                                  </button>
                                ))}
                              </div>
                            )}
                            
                            {/* Add Hashtag Input */}
                            <div className="flex gap-2">
                              <input
                                value={platformTagInput[platformId] || ""}
                                onChange={(e) =>
                                  setPlatformTagInput((prev) => ({ ...prev, [platformId]: e.target.value }))
                                }
                                placeholder="#hashtag"
                                className="flex-1 px-3 py-2 rounded-lg border border-[#E5E7EB] text-sm text-[#1F2937] placeholder:text-[#9CA3AF] focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E]"
                              />
                              <button
                                type="button"
                                onClick={() => handleAddHashtag(platformId)}
                                className="px-4 py-2 rounded-lg bg-[#F3F4F6] border border-[#E5E7EB] text-sm font-medium text-[#1F2937] hover:bg-[#E5E7EB] transition"
                              >
                                + Add All
                              </button>
                            </div>

                            {/* Suggested Hashtags */}
                            <div className="mt-4 pt-4 border-t border-[#E5E7EB]">
                              <div className="flex items-center justify-between mb-2">
                                <p className="text-xs font-medium text-[#6B7280]">Suggested Hashtags</p>
                                <button 
                                  className="text-xs text-[#0F766E] hover:text-[#115E59]"
                                  onClick={async () => {
                                    // Regenerate hashtags from cached insights (fast)
                                    if (!videoAnalysis) return;
                                    try {
                                      const insights = buildCaptionInsights(videoAnalysis);
                                      const response = await requestPlatformCaptions(insights, [platformId], tone);
                                      const newHashtags =
                                        response.platforms?.[platformId]?.hashtags ||
                                        response.platforms?.[platformId]?.trending_hashtags ||
                                        [];
                                      setPlatformHashtags((prev) => ({
                                        ...prev,
                                        [platformId]: [...new Set([...(prev[platformId] || []), ...newHashtags.slice(0, 6)])],
                                      }));
                                      // Do not overwrite caption with hashtag-appended text
                                      const nextCaption = stripHashtagsFromCaption(
                                        response.platforms?.[platformId]?.caption ||
                                          platformCaptions[platformId] ||
                                          ""
                                      );
                                      if (nextCaption) {
                                        setPlatformCaptions((prev) => ({ ...prev, [platformId]: nextCaption }));
                                      }
                                    } catch (error) {
                                      console.error("Failed to regenerate hashtags", error);
                                      showFeedback("Failed to regenerate hashtags");
                                    }
                                  }}
                                >
                                  🔄
                                </button>
                              </div>
                              <div className="flex flex-wrap gap-2">
                                {/* Show trending hashtags from video analysis */}
                                {(videoAnalysis?.trending_hashtags || videoAnalysis?.hashtags || [])
                                  .filter((tag: string) => !(platformHashtags[platformId] || []).includes(tag))
                                  .slice(0, 6)
                                  .map((tag: string) => (
                                    <button
                                      key={tag}
                                      type="button"
                                      onClick={() => {
                                        const existingTags = platformHashtags[platformId] || [];
                                        if (!existingTags.includes(tag)) {
                                          setPlatformHashtags((prev) => ({
                                            ...prev,
                                            [platformId]: [...existingTags, tag]
                                          }));
                                        }
                                      }}
                                      className="px-3 py-1 rounded-lg bg-white border border-[#E5E7EB] text-xs font-medium text-[#6B7280] hover:border-[#0F766E] hover:text-[#0F766E] transition"
                                    >
                                      {tag}
                                    </button>
                                  ))}
                                {/* Fallback message if no suggestions */}
                                {(!videoAnalysis?.trending_hashtags && !videoAnalysis?.hashtags) && (
                                  <p className="text-xs text-[#9CA3AF]">Generate captions first to see suggestions</p>
                                )}
                              </div>
                            </div>
                          </div>
                        </div>

                        {/* Call to Action */}
                        <div>
                          <label className="text-sm font-medium text-[#1F2937] mb-2 block">Call to Action (Optional)</label>
                          <div className="flex items-center gap-2">
                            <select
                              value={customization.cta}
                              onChange={(e) => updatePlatformCustomization(platformId, { cta: e.target.value })}
                              className="flex-1 px-3 py-2 rounded-lg border border-[#E5E7EB] text-sm text-[#1F2937] focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E]"
                            >
                              <option value="">None</option>
                              {CTA_OPTIONS.map((cta) => (
                                <option key={cta} value={cta}>{cta}</option>
                              ))}
                            </select>
                            <input
                              value={customization.link}
                              onChange={(e) => updatePlatformCustomization(platformId, { link: e.target.value })}
                              placeholder="Optional link"
                              className="flex-1 px-3 py-2 rounded-lg border border-[#E5E7EB] text-sm text-[#1F2937] placeholder:text-[#9CA3AF] focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E]"
                            />
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </Card>
      )}

      {/* Step 4: Preview */}
      {step === 4 && (
        <Card className="p-8">
          <div className="flex flex-col gap-6">
            <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
              <div>
                <h2 className="text-lg font-semibold text-[#111827] mb-1">Preview</h2>
                <p className="text-sm text-[#6B7280]">
                  Review how each post will look on its platform.
                </p>
              </div>
              <div className="flex items-center gap-2 rounded-full border border-[#E7E5E4] bg-white px-4 py-2 text-sm text-[#475569]">
                <button
                  type="button"
                  onClick={() => setPreviewLayout("mobile")}
                  className={`rounded-full px-3 py-1 transition ${
                    previewLayout === "mobile" ? "bg-[#0F766E] text-white" : "text-[#475569] hover:bg-[#ECFDF5]"
                  }`}
                >
                  Mobile
                </button>
                <button
                  type="button"
                  onClick={() => setPreviewLayout("desktop")}
                  className={`rounded-full px-3 py-1 transition ${
                    previewLayout === "desktop" ? "bg-[#0F766E] text-white" : "text-[#475569] hover:bg-[#ECFDF5]"
                  }`}
                >
                  Desktop
                </button>
              </div>
            </div>

            <div className="flex flex-wrap justify-center gap-8">
              {selectedPlatforms.map((platformId) => {
                const platform = PLATFORMS.find((p) => p.id === platformId);
                const customization = getPlatformCustomizations(platformId);
                const caption = stripHashtagsFromCaption(platformCaptions[platformId] || "");
                const hashtags = platformHashtags[platformId] || [];
                const isMobile = previewLayout === "mobile";
                const previewUrl = uploadedFiles[0]?.previewUrl;
                const isVideo = uploadedFiles[0]?.type === "video";
                const accountName =
                  selectedAccounts.find((a: any) => accountMatchesPlatform(a, platformId))?.username ||
                  connectedAccounts.find((a: any) => accountMatchesPlatform(a, platformId))?.username ||
                  "Your Channel";
                const shortCaption = caption.length > 120 ? `${caption.slice(0, 120)}…` : caption;
                const tagLine = hashtags.slice(0, 6).join(" ");

                const media = previewUrl ? (
                  isVideo ? (
                    <video src={previewUrl} controls playsInline className="h-full w-full object-cover bg-black" />
                  ) : (
                    <img src={previewUrl} alt="preview" className="h-full w-full object-cover" />
                  )
                ) : (
                  <div className="flex h-full w-full items-center justify-center bg-[#111827] text-xs text-white">
                    No media
                  </div>
                );

                let screen: ReactNode = null;

                if (platformId === "youtube") {
                  screen = (
                    <div className="flex h-full flex-col bg-white text-[#0f0f0f]">
                      <div className="flex items-center justify-between px-3 py-2 border-b border-[#f1f1f1]">
                        <div className="flex items-center gap-1.5">
                          <div className="flex h-5 w-5 items-center justify-center rounded-sm bg-[#FF0000] text-[10px] font-bold text-white">
                            ▶
                          </div>
                          <span className="text-[13px] font-semibold tracking-tight">YouTube</span>
                        </div>
                        <MoreHorizontal className="h-4 w-4 text-[#606060]" />
                      </div>
                      <div className="aspect-video w-full bg-black">{media}</div>
                      <div className="space-y-2.5 p-3">
                        <p className="text-[13px] font-semibold leading-snug line-clamp-2">
                          {videoAnalysis?.title || shortCaption || "Untitled video"}
                        </p>
                        <p className="text-[11px] text-[#606060]">124 views · Just now · {customization.visibility}</p>
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-2 min-w-0">
                            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#FF0000] text-[10px] font-bold text-white">
                              {(accountName || "Y")[0].toUpperCase()}
                            </div>
                            <div className="min-w-0">
                              <p className="truncate text-[12px] font-medium">{accountName}</p>
                              <p className="text-[10px] text-[#606060]">{customization.postType}</p>
                            </div>
                          </div>
                          <button type="button" className="rounded-full bg-[#0f0f0f] px-3 py-1.5 text-[11px] font-semibold text-white">
                            Subscribe
                          </button>
                        </div>
                        <div className="flex gap-2 overflow-x-auto pb-1">
                          {["Like", "Share", "Save"].map((action) => (
                            <span
                              key={action}
                              className="rounded-full bg-[#f2f2f2] px-3 py-1.5 text-[11px] font-medium text-[#0f0f0f] whitespace-nowrap"
                            >
                              {action}
                            </span>
                          ))}
                        </div>
                        <div className="rounded-xl bg-[#f2f2f2] p-2.5">
                          <p className="text-[11px] leading-relaxed text-[#0f0f0f] whitespace-pre-line line-clamp-4">
                            {caption || "No description yet."}
                          </p>
                          {tagLine ? <p className="mt-1 text-[11px] text-[#065fd4]">{tagLine}</p> : null}
                          {customization.cta ? (
                            <p className="mt-1 text-[11px] font-semibold text-[#0f0f0f]">{customization.cta}</p>
                          ) : null}
                        </div>
                      </div>
                    </div>
                  );
                } else if (platformId === "instagram") {
                  const isReel = customization.postType.toLowerCase().includes("reel");
                  screen = (
                    <div className="flex h-full flex-col bg-white">
                      <div className="flex items-center justify-between px-3 py-2.5 border-b border-[#efefef]">
                        <div className="flex items-center gap-2 min-w-0">
                          <div
                            className="h-8 w-8 shrink-0 rounded-full p-[2px]"
                            style={{ background: "linear-gradient(45deg,#f09433,#e6683c,#dc2743,#cc2366,#bc1888)" }}
                          >
                            <div className="flex h-full w-full items-center justify-center rounded-full bg-white">
                              <div className="flex h-full w-full items-center justify-center rounded-full bg-[#E1306C] text-[10px] font-bold text-white">
                                {(accountName || "I")[0].toUpperCase()}
                              </div>
                            </div>
                          </div>
                          <div className="min-w-0">
                            <p className="truncate text-[12px] font-semibold text-[#262626]">{accountName}</p>
                            <p className="text-[10px] text-[#8e8e8e]">
                              {isReel ? "Reel" : customization.postType} · {customization.visibility === "Private" ? "Followers" : "Public"}
                            </p>
                          </div>
                        </div>
                        <MoreHorizontal className="h-4 w-4 text-[#262626]" />
                      </div>
                      <div className={`relative w-full bg-black ${isReel ? "flex-1 min-h-[280px]" : "aspect-square"}`}>
                        {media}
                        {isReel ? (
                          <div className="pointer-events-none absolute bottom-3 left-3 right-14 space-y-1 text-white drop-shadow">
                            <p className="text-[12px] font-semibold">@{accountName.replace(/\s+/g, "").toLowerCase()}</p>
                            <p className="text-[11px] line-clamp-2">{shortCaption}</p>
                          </div>
                        ) : null}
                      </div>
                      <div className="space-y-2 px-3 py-2.5">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-3">
                            <Heart className="h-5 w-5 text-[#262626]" />
                            <MessageCircle className="h-5 w-5 text-[#262626]" />
                            <Send className="h-5 w-5 text-[#262626]" />
                          </div>
                          <Bookmark className="h-5 w-5 text-[#262626]" />
                        </div>
                        <p className="text-[12px] font-semibold text-[#262626]">1,284 likes</p>
                        <p className="text-[12px] text-[#262626] leading-snug">
                          <span className="font-semibold mr-1">{accountName.replace(/\s+/g, "").toLowerCase()}</span>
                          {shortCaption || "No caption yet."}
                        </p>
                        {tagLine ? <p className="text-[12px] text-[#00376b]">{tagLine}</p> : null}
                        {customization.cta ? (
                          <p className="text-[12px] font-semibold text-[#0095f6]">{customization.cta}</p>
                        ) : null}
                        <p className="text-[10px] uppercase tracking-wide text-[#8e8e8e]">Just now</p>
                      </div>
                    </div>
                  );
                } else if (platformId === "facebook") {
                  const isReel = customization.postType.toLowerCase().includes("reel");
                  screen = (
                    <div className="flex h-full flex-col bg-[#f0f2f5]">
                      <div className="bg-white px-3 py-2.5 border-b border-[#e4e6eb]">
                        <div className="flex items-start gap-2">
                          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#1877F2] text-[11px] font-bold text-white">
                            {(accountName || "F")[0].toUpperCase()}
                          </div>
                          <div className="min-w-0 flex-1">
                            <p className="truncate text-[13px] font-semibold text-[#050505]">{accountName}</p>
                            <p className="text-[11px] text-[#65676b]">
                              Just now · {customization.visibility === "Private" ? "Followers" : "Public"} · {customization.postType}
                            </p>
                          </div>
                          <MoreHorizontal className="h-4 w-4 text-[#65676b]" />
                        </div>
                        {!isReel && (
                          <p className="mt-2 text-[13px] leading-snug text-[#050505] whitespace-pre-line line-clamp-3">
                            {caption || "No caption yet."}
                            {tagLine ? ` ${tagLine}` : ""}
                          </p>
                        )}
                      </div>
                      <div className={`w-full bg-black ${isReel ? "flex-1 min-h-[300px]" : "aspect-video"}`}>{media}</div>
                      {isReel ? (
                        <div className="bg-white px-3 py-2">
                          <p className="text-[12px] text-[#050505] line-clamp-2">{shortCaption}</p>
                          {tagLine ? <p className="text-[12px] text-[#216fdb]">{tagLine}</p> : null}
                        </div>
                      ) : null}
                      <div className="bg-white px-3 py-2 border-t border-[#e4e6eb]">
                        <div className="mb-2 flex items-center justify-between text-[11px] text-[#65676b]">
                          <span className="flex items-center gap-1">
                            <span className="flex h-4 w-4 items-center justify-center rounded-full bg-[#1877F2] text-[8px] text-white">👍</span>
                            86
                          </span>
                          <span>12 comments · 4 shares</span>
                        </div>
                        <div className="grid grid-cols-3 border-t border-[#e4e6eb] pt-1.5 text-[12px] font-semibold text-[#65676b]">
                          <span className="flex items-center justify-center gap-1 py-1.5">
                            <ThumbsUp className="h-3.5 w-3.5" /> Like
                          </span>
                          <span className="flex items-center justify-center gap-1 py-1.5">
                            <MessageCircle className="h-3.5 w-3.5" /> Comment
                          </span>
                          <span className="flex items-center justify-center gap-1 py-1.5">
                            <Share2 className="h-3.5 w-3.5" /> Share
                          </span>
                        </div>
                        {customization.cta ? (
                          <p className="mt-1 text-center text-[12px] font-semibold text-[#1877F2]">{customization.cta}</p>
                        ) : null}
                      </div>
                    </div>
                  );
                } else {
                  // Generic / LinkedIn / Twitter / TikTok fallback with platform color chrome
                  screen = (
                    <div className="flex h-full flex-col bg-white">
                      <div className="flex items-center gap-2 border-b border-[#eee] px-3 py-2.5">
                        <PlatformLogo platform={platformId} size={32} rounded="full" />
                        <div className="min-w-0 flex-1">
                          <p className="truncate text-[12px] font-semibold">{accountName}</p>
                          <p className="text-[10px] text-[#6B7280]">
                            {platform?.label} · {customization.postType} · {customization.visibility}
                          </p>
                        </div>
                      </div>
                      <div className="aspect-[4/5] w-full bg-black">{media}</div>
                      <div className="space-y-2 p-3">
                        <div className="flex items-center gap-3 text-[#111827]">
                          <Heart className="h-4 w-4" />
                          <MessageCircle className="h-4 w-4" />
                          <Share2 className="h-4 w-4" />
                        </div>
                        <p className="text-[12px] leading-relaxed text-[#374151] whitespace-pre-line line-clamp-5">
                          {caption || "No caption yet."}
                        </p>
                        {tagLine ? <p className="text-[11px] text-[#1D4ED8]">{tagLine}</p> : null}
                        {customization.cta ? (
                          <p className="text-[12px] font-semibold text-[#0F766E]">{customization.cta}</p>
                        ) : null}
                      </div>
                    </div>
                  );
                }

                return (
                  <div key={platformId} className="flex flex-col items-center gap-2">
                    <p className="text-xs font-medium text-[#6B7280]">{platform?.label} preview</p>
                    {isMobile ? (
                      <div className="relative w-[300px] rounded-[2.4rem] border-[11px] border-[#1c1c1e] bg-[#1c1c1e] shadow-[0_25px_50px_-12px_rgba(0,0,0,0.45)]">
                        {/* Status bar */}
                        <div className="absolute left-0 right-0 top-0 z-20 flex h-7 items-end justify-between px-5 pb-1 text-[10px] font-semibold text-white">
                          <span>9:41</span>
                          <div className="absolute left-1/2 top-1.5 h-[22px] w-[90px] -translate-x-1/2 rounded-full bg-black" />
                          <span className="tracking-tight">●●● 5G</span>
                        </div>
                        <div className="h-[580px] overflow-hidden rounded-[1.7rem] bg-white pt-7">
                          <div className="h-full overflow-y-auto">{screen}</div>
                        </div>
                        <div className="pointer-events-none absolute bottom-2 left-1/2 h-1 w-28 -translate-x-1/2 rounded-full bg-white/40" />
                      </div>
                    ) : (
                      <div className="w-full max-w-[420px] overflow-hidden rounded-2xl border border-[#E7E5E4] bg-white shadow-sm">
                        <div className="max-h-[640px] overflow-y-auto">{screen}</div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </Card>
      )}

      {/* Step 5: Validate */}
      {step === 5 && (
        <Card className="p-8">
          <h2 className="text-lg font-semibold text-[#111827] mb-1">Validate</h2>
          <p className="text-sm text-[#6B7280] mb-6">Check if your posts meet platform requirements.</p>
          <div className="space-y-4">
            {selectedPlatforms.map((platformId) => {
              const platform = PLATFORMS.find((p) => p.id === platformId);
              const caption = platformCaptions[platformId] || "";
              let isValid = true;
              let validationMsg = "✓ All requirements met";

              // Simple validation rules
              if (platformId === "twitter" && caption.length > 280) {
                isValid = false;
                validationMsg = "✗ Caption exceeds 280 characters";
              }
              if (platformId === "instagram" && caption.length > 2200) {
                isValid = false;
                validationMsg = "✗ Caption exceeds 2,200 characters";
              }
              if (platformId === "tiktok" && caption.length > 150) {
                isValid = false;
                validationMsg = "✗ Caption exceeds 150 characters";
              }

              return (
                <div
                  key={platformId}
                  className={`p-4 rounded-lg border ${
                    isValid ? "border-[#0F766E] bg-[#ECFDF5]" : "border-red-500 bg-red-50"
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <PlatformLogo platform={platformId} size={40} rounded="md" />
                    <div className="flex-1">
                      <p className="font-medium text-[#111827]">{platform?.label}</p>
                      <p className={`text-sm ${isValid ? "text-[#0F766E]" : "text-red-600"}`}>{validationMsg}</p>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </Card>
      )}

      {/* Step 6: Schedule */}
      {step === 6 && (
        <Card className="p-8">
          <h2 className="text-lg font-semibold text-[#111827] mb-1">Schedule</h2>
          <p className="text-sm text-[#6B7280] mb-6">Choose when to publish your posts.</p>
          
          <div className="space-y-4">
            {/* Publish Now or Schedule Radio */}
            <div className="flex gap-4">
              <button
                type="button"
                onClick={() => setScheduleNow(true)}
                className={`flex-1 p-4 border-2 rounded-xl text-left transition-all ${
                  scheduleNow
                    ? "border-[#0F766E] bg-[#ECFDF5]"
                    : "border-[#E7E5E4] hover:border-[#0F766E]/30"
                }`}
              >
                <p className="font-medium text-[#111827]">Publish Now</p>
                <p className="text-sm text-[#6B7280]">Post immediately to all platforms</p>
              </button>
              <button
                type="button"
                onClick={() => {
                  setScheduleNow(false);
                  ensureFutureScheduleDefaults();
                }}
                className={`flex-1 p-4 border-2 rounded-xl text-left transition-all ${
                  !scheduleNow
                    ? "border-[#0F766E] bg-[#ECFDF5]"
                    : "border-[#E7E5E4] hover:border-[#0F766E]/30"
                }`}
              >
                <p className="font-medium text-[#111827]">Schedule for Later</p>
                <p className="text-sm text-[#6B7280]">Choose a specific date and time</p>
              </button>
            </div>

            {/* Date/Time Picker (show when Schedule for Later selected) */}
            {!scheduleNow && (
              <div className="grid grid-cols-2 gap-4 mt-6 p-6 bg-[#F8F8F6] rounded-xl border border-[#E7E5E4]">
                <div className="col-span-2">
                  <label className="block text-sm font-medium text-[#111827] mb-2">
                    📅 Select Date
                  </label>
                  <input
                    type="date"
                    value={scheduleDate}
                    onChange={(e) => setScheduleDate(e.target.value)}
                    min={new Date().toISOString().split('T')[0]}
                    className="w-full border border-[#E7E5E4] rounded-lg px-4 py-2.5 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-[#111827] mb-2">
                    🕐 Select Time
                  </label>
                  <input
                    type="time"
                    value={scheduleTime}
                    onChange={(e) => setScheduleTime(e.target.value)}
                    className="w-full border border-[#E7E5E4] rounded-lg px-4 py-2.5 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-[#111827] mb-2">
                    🌍 Timezone
                  </label>
                  <select
                    value={timezone}
                    onChange={(e) => setTimezone(e.target.value)}
                    className="w-full border border-[#E7E5E4] rounded-lg px-4 py-2.5 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all"
                  >
                    <option value="Asia/Kolkata">India Standard Time (IST)</option>
                  </select>
                </div>
              </div>
            )}

            {/* Preview scheduled time */}
            {!scheduleNow && scheduleDate && (
              <div className="p-4 bg-[#ECFDF5] rounded-lg border border-[#0F766E]/20 mt-4">
                <p className="text-sm font-medium text-[#0F766E] mb-1">
                  ✅ Scheduled Publication
                </p>
                <p className="text-sm text-[#0F766E]">
                  Your post will be published on <strong>{new Date(scheduleDate).toLocaleDateString('en-IN', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric', timeZone: 'Asia/Kolkata' })}</strong> at <strong>{scheduleTime}</strong> (India Standard Time)
                </p>
              </div>
            )}

            {/* Validation warning */}
            {!scheduleNow && !scheduleDate && (
              <div className="p-4 bg-[#FFF7ED] rounded-lg border border-[#FED7AA]">
                <p className="text-sm text-[#9A3412]">
                  ⚠️ Please select a date and time to schedule your post.
                </p>
              </div>
            )}
            {!scheduleNow &&
              scheduleDate &&
              scheduleTime &&
              Date.parse(istWallTimeToUtcIso(scheduleDate, scheduleTime)) <= Date.now() + 60_000 && (
              <div className="p-4 bg-[#FFF7ED] rounded-lg border border-[#FED7AA]">
                <p className="text-sm text-[#9A3412]">
                  ⚠️ That time is in the past. Choose a future time in IST.
                </p>
              </div>
            )}
          </div>
        </Card>
      )}

      {/* Step 7: Publishing */}
      {step === 7 && (
        <Card className="p-8">
          <h2 className="text-lg font-semibold text-[#111827] mb-1">
            {scheduleNow ? "Ready to Publish" : "Ready to Schedule"}
          </h2>
          <p className="text-sm text-[#6B7280] mb-6">
            {scheduleNow
              ? "Review your selections and publish to all platforms."
              : "Review your selections and schedule for the chosen date and time."}
          </p>
          <div className="space-y-3 mb-6">
            {selectedPlatforms.map((platformId) => {
              const platform = PLATFORMS.find((p) => p.id === platformId);
              return (
                <div key={platformId} className="flex items-center gap-3 p-3 bg-[#F8F8F6] rounded-lg">
                  <PlatformLogo platform={platformId} size={32} rounded="md" />
                  <span className="font-medium text-[#111827]">{platform?.label}</span>
                </div>
              );
            })}
          </div>
          <div className="p-4 bg-[#FFF7ED] border border-[#FED7AA] rounded-lg">
            <p className="text-sm text-[#9A3412]">
              {scheduleNow
                ? "Once published, your content will be live on all selected platforms."
                : "Your content will go live automatically at the scheduled time."}
            </p>
          </div>
        </Card>
      )}

      {/* Step 8: Success */}
      {step === 8 && (
        <Card className="p-8">
          <div className="text-center">
            <div className="w-16 h-16 rounded-full bg-[#ECFDF5] flex items-center justify-center mx-auto mb-4">
              <Check className="w-8 h-8 text-[#0F766E]" />
            </div>
            <h2 className="text-lg font-semibold text-[#111827] mb-2">
              {completionMode === "schedule"
                ? "Successfully Scheduled!"
                : publishResults.some((r) => r.status === "failed")
                  ? "Published with some issues"
                  : "Successfully Published!"}
            </h2>
            <p className="text-sm text-[#6B7280] mb-6">
              {completionMode === "schedule"
                ? "Your post is queued for the selected platforms."
                : "Review the status for each selected platform below."}
            </p>
            <div className="mx-auto mb-6 max-w-md space-y-2 text-left">
              {(publishResults.length
                ? publishResults
                : selectedPlatforms.map((id) => ({
                    platform: id,
                    status: completionMode === "schedule" ? "scheduled" : "published",
                    external_url: undefined,
                    error_message: undefined,
                  }))
              ).map((result) => {
                const platform = PLATFORMS.find(
                  (p) => p.id === result.platform || p.id === (result as any).platform
                );
                const ok = result.status === "published" || result.status === "scheduled";
                return (
                  <div
                    key={`${result.platform}-${result.status}`}
                    className={`rounded-lg border px-3 py-2 text-sm ${
                      ok ? "border-[#0F766E]/30 bg-[#ECFDF5]" : "border-red-200 bg-red-50"
                    }`}
                  >
                    <div className="flex items-center gap-2 font-medium text-[#111827]">
                      {ok ? (
                        <Check className="w-4 h-4 text-[#0F766E]" />
                      ) : (
                        <span className="text-red-500">✕</span>
                      )}
                      {platform?.label || result.platform}
                      <span className="ml-auto text-xs capitalize text-[#6B7280]">{result.status}</span>
                    </div>
                    {result.external_url ? (
                      <a
                        href={result.external_url}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-1 block truncate text-xs text-[#0F766E] hover:underline"
                      >
                        {result.external_url}
                      </a>
                    ) : null}
                    {result.error_message ? (
                      <p className="mt-1 text-xs text-red-600">{result.error_message}</p>
                    ) : null}
                  </div>
                );
              })}
            </div>
            <div className="flex flex-wrap items-center justify-center gap-3">
              <Btn
                variant="primary"
                onClick={() => navigate("publishing-queue")}
              >
                {completionMode === "schedule" ? "View Publishing Queue" : "View Published Posts"}
              </Btn>
              <Btn variant="secondary" onClick={() => navigate("dashboard")}>
                Go to Dashboard
              </Btn>
            </div>
          </div>
        </Card>
      )}

      {/* Nav buttons */}
      <div className="flex items-center justify-between pt-1 shrink-0 w-full">
        <Btn variant="ghost" onClick={() => (step === 0 ? navigate("dashboard") : step === 8 ? navigate("dashboard") : setStep((s) => s - 1))}>
          <ChevronLeft className="w-4 h-4" /> {step === 0 ? "Cancel" : step === 8 ? "Dashboard" : "Back"}
        </Btn>
        <div className="flex gap-3">
          {step === 0 && uploadedFiles.length > 0 && (
            <Btn variant="primary" onClick={handleContinueFromUpload} disabled={isAnalyzingVideo}>
              {isAnalyzingVideo ? "Analyzing..." : "Continue"} <ArrowRight className="w-4 h-4" />
            </Btn>
          )}
          {step === 1 && selectedPlatforms.length > 0 && (
            <Btn variant="primary" onClick={handlePlatformSelection}>
              Generate Captions <Sparkles className="w-4 h-4" />
            </Btn>
          )}
          {step === 2 && (
            <Btn
              variant="primary"
              disabled={isGeneratingCaptions}
              onClick={() => {
                if (isGeneratingCaptions) return;
                const missing = selectedPlatforms.filter(
                  (id) => !stripHashtagsFromCaption(platformCaptions[id] || "").trim()
                );
                if (missing.length === selectedPlatforms.length) {
                  showFeedback("Wait for captions to finish generating, or write them manually.");
                  return;
                }
                setStep(3);
              }}
            >
              {isGeneratingCaptions ? "Generating..." : "Continue"} <ArrowRight className="w-4 h-4" />
            </Btn>
          )}
          {step === 3 && (
            <Btn variant="primary" onClick={() => setStep(4)}>
              Continue <ArrowRight className="w-4 h-4" />
            </Btn>
          )}
          {step === 4 && (
            <Btn variant="primary" onClick={() => setStep(5)}>
              Continue <ArrowRight className="w-4 h-4" />
            </Btn>
          )}
          {step === 5 && (
            <Btn variant="primary" onClick={() => setStep(6)}>
              Continue <ArrowRight className="w-4 h-4" />
            </Btn>
          )}
          {step === 6 && (
            <Btn 
              variant="primary" 
              onClick={() => {
                if (!scheduleNow) {
                  if (!scheduleDate || !scheduleTime) {
                    showFeedback("Please select a date and time for scheduling");
                    return;
                  }
                  const scheduledUtcMs = Date.parse(istWallTimeToUtcIso(scheduleDate, scheduleTime));
                  if (!Number.isFinite(scheduledUtcMs) || scheduledUtcMs <= Date.now() + 60_000) {
                    showFeedback("Pick a time at least 1 minute in the future (IST).");
                    return;
                  }
                }
                setStep(7);
              }}
            >
              Continue <ArrowRight className="w-4 h-4" />
            </Btn>
          )}
          {step === 7 && (
            <Btn variant="primary" onClick={handlePublish} disabled={isPublishing}>
              <Play className="w-4 h-4" />{" "}
              {isPublishing
                ? scheduleNow
                  ? "Publishing..."
                  : "Scheduling..."
                : scheduleNow
                  ? "Publish Now"
                  : "Schedule Post"}
            </Btn>
          )}
        </div>
      </div>
    </div>
  );
}
