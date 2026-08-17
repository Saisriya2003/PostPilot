import React from "react";
import { TrendingUp, TrendingDown } from "lucide-react";
import { PlatformLogo, platformDisplayName } from "@/shared/components/PlatformLogo";

// Re-export Button component
export { Btn } from "./Button";
export { PlatformLogo } from "@/shared/components/PlatformLogo";
export { SocialDestinationCard } from "../SocialDestinationCard";
export { PlatformDestinationGroup } from "../PlatformDestinationGroup";
export { SocialDestinationSelector, accountMatchesPlatform } from "../SocialDestinationSelector";
export { PublishDestinationSummary } from "../PublishDestinationSummary";

// Badge
interface BadgeProps {
  children: React.ReactNode;
  color?: string;
}

export function Badge({ children, color = "gray" }: BadgeProps) {
  const colors: Record<string, string> = {
    gray: "bg-gray-100 text-gray-600",
    green: "bg-emerald-50 text-emerald-700",
    red: "bg-red-50 text-red-700",
    yellow: "bg-amber-50 text-amber-700",
    blue: "bg-blue-50 text-blue-700",
    purple: "bg-purple-50 text-purple-700",
    orange: "bg-orange-50 text-orange-700",
  };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium ${colors[color] || colors.gray}`}>
      {children}
    </span>
  );
}

// StatusBadge
export function StatusBadge({ status }: { status: string }) {
  const map: Record<string, { label: string; color: string }> = {
    published: { label: "Published", color: "green" },
    scheduled: { label: "Scheduled", color: "blue" },
    draft: { label: "Draft", color: "gray" },
    failed: { label: "Failed", color: "red" },
    queued: { label: "Queued", color: "gray" },
    publishing: { label: "Publishing", color: "blue" },
    processing: { label: "Processing", color: "purple" },
    uploading: { label: "Uploading", color: "orange" },
    cancelled: { label: "Cancelled", color: "gray" },
    active: { label: "Active", color: "green" },
    inactive: { label: "Inactive", color: "gray" },
    pending: { label: "Pending", color: "yellow" },
    paid: { label: "Paid", color: "green" },
    retrying: { label: "Retrying", color: "yellow" },
  };
  const m = map[status] || { label: status, color: "gray" };
  return <Badge color={m.color}>{m.label}</Badge>;
}

// Avatar
interface AvatarProps {
  initials: string;
  color: string;
  size?: "sm" | "md" | "lg";
}

export function Avatar({ initials, color, size = "md" }: AvatarProps) {
  const s = { sm: "w-7 h-7 text-xs", md: "w-9 h-9 text-sm", lg: "w-11 h-11 text-base" };
  return (
    <div
      className={`${s[size]} rounded-full flex items-center justify-center font-semibold text-white flex-shrink-0`}
      style={{ backgroundColor: color }}
    >
      {initials}
    </div>
  );
}

// Card
export function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <div className={`bg-white border border-[#E7E5E4] rounded-xl ${className}`}>{children}</div>;
}

// Input
interface InputProps {
  label?: string;
  type?: string;
  placeholder?: string;
  value?: string;
  onChange?: (v: string) => void;
  icon?: React.ComponentType<{ className?: string }>;
  hint?: string;
  className?: string;
}

export function Input({
  label,
  type = "text",
  placeholder,
  value,
  onChange,
  icon: Icon,
  hint,
  className = "",
}: InputProps) {
  return (
    <div className={`flex flex-col gap-1.5 ${className}`}>
      {label && <label className="text-sm font-medium text-[#111827]">{label}</label>}
      <div className="relative">
        {Icon && <Icon className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#9CA3AF]" />}
        <input
          type={type}
          placeholder={placeholder}
          value={value}
          onChange={(e) => onChange?.(e.target.value)}
          className={`w-full bg-white border border-[#E7E5E4] rounded-lg px-3 py-2.5 text-sm text-[#111827] placeholder:text-[#9CA3AF] focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E] transition-all ${Icon ? "pl-9" : ""}`}
        />
      </div>
      {hint && <p className="text-xs text-[#6B7280]">{hint}</p>}
    </div>
  );
}

// StatCard
interface StatCardProps {
  label: string;
  value: string;
  change?: string;
  icon: React.ComponentType<{ className?: string }>;
  trend?: "up" | "down";
}

export function StatCard({ label, value, change, icon: Icon, trend = "up" }: StatCardProps) {
  return (
    <Card className="p-6">
      <div className="flex items-start justify-between">
        <div className="flex flex-col gap-1">
          <span className="text-sm text-[#6B7280] font-medium">{label}</span>
          <span className="text-2xl font-semibold text-[#111827] tracking-tight">{value}</span>
          {change && (
            <div
              className={`flex items-center gap-1 text-xs font-medium ${trend === "up" ? "text-[#15803D]" : "text-[#B91C1C]"}`}
            >
              {trend === "up" ? <TrendingUp className="w-3.5 h-3.5" /> : <TrendingDown className="w-3.5 h-3.5" />}
              {change}
            </div>
          )}
        </div>
        <div className="w-10 h-10 rounded-xl bg-[#ECFDF5] flex items-center justify-center">
          <Icon className="w-5 h-5 text-[#0F766E]" />
        </div>
      </div>
    </Card>
  );
}

// PlatformBadge
export function PlatformBadge({ platform }: { platform: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 px-1.5 py-0.5 rounded text-[10px] font-bold bg-[#F3F4F6] text-[#374151]">
      <PlatformLogo platform={platform} size={14} rounded="md" />
      <span>{platformDisplayName(platform)}</span>
    </span>
  );
}

// SectionHeader
interface SectionHeaderProps {
  title: string;
  description?: string;
  action?: React.ReactNode;
}

export function SectionHeader({ title, description, action }: SectionHeaderProps) {
  return (
    <div className="flex items-start justify-between mb-6">
      <div>
        <h1 className="text-xl font-semibold text-[#111827]">{title}</h1>
        {description && <p className="text-sm text-[#6B7280] mt-1">{description}</p>}
      </div>
      {action && <div>{action}</div>}
    </div>
  );
}

// TabNav
interface TabNavProps {
  tabs: string[];
  active: string;
  onChange: (t: string) => void;
}

export function TabNav({ tabs, active, onChange }: TabNavProps) {
  return (
    <div className="flex gap-0.5 bg-[#F1F0EE] p-1 rounded-lg w-fit mb-6">
      {tabs.map((t) => (
        <button
          key={t}
          onClick={() => onChange(t)}
          className={`px-4 py-1.5 rounded-md text-sm font-medium transition-all ${active === t ? "bg-white text-[#111827] shadow-sm" : "text-[#6B7280] hover:text-[#111827]"}`}
        >
          {t}
        </button>
      ))}
    </div>
  );
}
