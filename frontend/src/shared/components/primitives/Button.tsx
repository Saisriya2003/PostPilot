import React from "react";

interface BtnProps {
  children: React.ReactNode;
  variant?: "primary" | "secondary" | "ghost" | "danger" | "outline";
  size?: "sm" | "md" | "lg";
  onClick?: () => void;
  disabled?: boolean;
  className?: string;
  type?: "button" | "submit";
}

export function Btn({
  children,
  variant = "primary",
  size = "md",
  onClick,
  disabled,
  className = "",
  type = "button",
}: BtnProps) {
  const base = "inline-flex items-center gap-2 font-medium rounded-lg transition-all duration-150 select-none cursor-pointer";
  const sizes = { sm: "px-3 py-1.5 text-sm", md: "px-4 py-2 text-sm", lg: "px-5 py-2.5 text-base" };
  const variants = {
    primary: "bg-[#0F766E] text-white hover:bg-[#0D6960] active:bg-[#0B5F58]",
    secondary: "bg-white text-[#111827] border border-[#E7E5E4] hover:bg-[#F8F8F6] active:bg-[#F1F0EE]",
    ghost: "text-[#6B7280] hover:text-[#111827] hover:bg-[#F1F0EE]",
    danger: "bg-[#B91C1C] text-white hover:bg-[#991B1B]",
    outline: "border border-[#0F766E] text-[#0F766E] hover:bg-[#ECFDF5]",
  };
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`${base} ${sizes[size]} ${variants[variant]} ${disabled ? "opacity-40 cursor-not-allowed" : ""} ${className}`}
    >
      {children}
    </button>
  );
}
