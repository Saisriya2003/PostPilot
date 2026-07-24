export interface MediaFileLike {
  name: string;
  type: string;
  file?: File;
}

export interface CaptionDraft {
  caption: string;
  hashtags: string[];
  cta: string;
}

const captionTemplates: Record<string, string[]> = {
  Professional: [
    "A quick look at what’s been going on and why it matters.",
    "A simple update that feels worth sharing right now.",
    "A polished moment that feels honest, clear, and worth a second look.",
  ],
  Casual: [
    "Just a little moment I wanted to share.",
    "This felt too good not to post.",
    "A small moment, but one that felt worth sharing.",
  ],
  Excited: [
    "This one had to be shared.",
    "You had to see this one.",
    "This moment felt too good to keep to myself.",
  ],
  Informative: [
    "A quick update with the details that matter most.",
    "Here’s the part worth noticing.",
    "A simple take on something that felt worth highlighting.",
  ],
  Inspirational: [
    "Some moments deserve a little more attention.",
    "A reminder that the best stories are often the simplest.",
    "A small moment with a bigger feeling behind it.",
  ],
};

function getVideoStyleHints(file: MediaFileLike) {
  const isVideo = file.type.startsWith("video") || file.file?.type.startsWith("video");
  if (!isVideo) return { mood: "visual", pacing: "steady", hasMotion: false };

  const name = file.name.toLowerCase();
  const hasMusic = /music|audio|beat|song|sound/i.test(name);
  const hasSubtitle = /sub|caption|text|title/i.test(name);
  const hasTrend = /trend|reel|short|clip/i.test(name);

  return {
    mood: hasMusic ? "music-driven" : hasSubtitle ? "story-driven" : hasTrend ? "trend-led" : "motion-led",
    pacing: hasTrend ? "fast" : hasMusic ? "rhythmic" : "steady",
    hasMotion: true,
    hasMusic,
    hasSubtitle,
  };
}

function getNaturalCaption(tone: string, files: MediaFileLike[], mode: "generate" | "rewrite" = "generate", existingCaption?: string) {
  const templates = captionTemplates[tone] || captionTemplates.Professional;
  const base = templates[Math.floor(Math.random() * templates.length)];
  const videoFiles = files.filter((file) => file.type.startsWith("video") || file.file?.type.startsWith("video"));
  const styleHints = videoFiles.length ? getVideoStyleHints(videoFiles[0]) : null;

  const videoHint = styleHints
    ? `It plays well for ${styleHints.pacing} ${styleHints.mood} content, with the kind of motion that makes people stop and watch.`
    : "It feels simple, clean, and easy to connect with.";

  if (mode === "rewrite" && existingCaption) {
    return `A fresh take on the same moment: ${existingCaption.replace(/\s+/g, " ").trim()}`;
  }

  return `${base}\n\n${videoHint}`.trim();
}

function getNaturalHashtags(files: MediaFileLike[], tone: string) {
  const tags = new Set<string>(["#ContentCreation", "#SocialMedia", "#Storytelling"]);
  const isVideo = files.some((file) => file.type.startsWith("video") || file.file?.type.startsWith("video"));

  if (isVideo) {
    tags.add("#Reels");
    tags.add("#VideoContent");
    tags.add("#ShortFormVideo");

    const firstVideo = files.find((file) => file.type.startsWith("video") || file.file?.type.startsWith("video"));
    if (firstVideo) {
      const styleHints = getVideoStyleHints(firstVideo);
      if (styleHints.hasMusic) tags.add("#SoundOn");
      if (styleHints.hasSubtitle) tags.add("#CaptionedVideo");
      if (styleHints.pacing === "fast") tags.add("#FastPaced");
    }
  } else {
    tags.add("#VisualStory");
    tags.add("#CreativeContent");
  }

  if (tone === "Excited") {
    tags.add("#MustWatch");
  } else if (tone === "Inspirational") {
    tags.add("#Inspiration");
  } else if (tone === "Informative") {
    tags.add("#Insights");
  }

  return Array.from(tags).slice(0, 8);
}

function getNaturalCta(files: MediaFileLike[]) {
  const isVideo = files.some((file) => file.type.startsWith("video") || file.file?.type.startsWith("video"));
  if (isVideo) {
    return "Watch it till the end and see what stands out to you.";
  }

  return "Take a closer look and see the full story for yourself.";
}

export async function generateCaptionDraft(files: MediaFileLike[], tone = "Professional", mode: "generate" | "rewrite" = "generate", existingCaption?: string): Promise<CaptionDraft> {
  if (!files.length) {
    return {
      caption: "A simple moment worth sharing, written in a natural, human way.",
      hashtags: ["#ContentCreation", "#SocialMedia"],
      cta: "Take a closer look and see the full story for yourself.",
    };
  }

  const caption = getNaturalCaption(tone, files, mode, existingCaption);
  const hashtags = getNaturalHashtags(files, tone);
  const cta = getNaturalCta(files);

  return { caption, hashtags, cta };
}

export async function generateCaptionFromMedia(files: MediaFileLike[], tone = "Professional") {
  const draft = await generateCaptionDraft(files, tone, "generate");
  return `${draft.caption}\n\n${draft.hashtags.join(" ")}\n\n${draft.cta}`;
}

export async function getSuggestedHashtags(files: MediaFileLike[]) {
  const isVideo = files.some((file) => file.type.startsWith("video") || file.file?.type.startsWith("video"));
  return getNaturalHashtags(isVideo, "Professional");
}

export async function getSuggestedCta(files: MediaFileLike[]) {
  const isVideo = files.some((file) => file.type.startsWith("video") || file.file?.type.startsWith("video"));
  return getNaturalCta(isVideo);
}
