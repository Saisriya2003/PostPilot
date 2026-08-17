import React from "react";
import { Check } from "lucide-react";
import { SocialAccount } from "../types/socialAccount";

interface SocialDestinationCardProps {
  account: SocialAccount;
  isSelected: boolean;
  onToggle: (account: SocialAccount) => void;
}

export const SocialDestinationCard: React.FC<SocialDestinationCardProps> = ({
  account,
  isSelected,
  onToggle,
}) => {
  const isConnected = account.is_connected !== false && account.is_active !== false;
  const avatarUrl = account.avatar_url || account.profile_image_url;
  const displayName = account.display_name || account.username || `Account #${account.id}`;

  return (
    <button
      type="button"
      disabled={!isConnected}
      onClick={() => isConnected && onToggle(account)}
      className={`flex items-center justify-between p-4 rounded-xl border transition-all text-left w-full ${
        !isConnected
          ? "opacity-50 border-[#F3F4F6] bg-[#FAFAFA] cursor-not-allowed"
          : isSelected
          ? "border-[#0F766E] bg-[#ECFDF5] shadow-sm"
          : "border-[#E7E5E4] hover:border-[#0F766E]/30 bg-white"
      }`}
    >
      <div className="flex items-center gap-3 min-w-0">
        {avatarUrl ? (
          <img
            src={avatarUrl}
            alt={displayName}
            className="w-10 h-10 rounded-full object-cover border border-[#E7E5E4] shrink-0"
          />
        ) : (
          <div className="w-10 h-10 rounded-full bg-[#0F766E] text-white flex items-center justify-center font-bold text-sm shrink-0">
            {displayName.charAt(0).toUpperCase()}
          </div>
        )}

        <div className="min-w-0">
          <p className="text-sm font-semibold text-[#111827] truncate">{displayName}</p>
          <div className="flex items-center gap-1.5 mt-0.5">
            <span
              className={`w-1.5 h-1.5 rounded-full ${
                isConnected ? "bg-green-500" : "bg-red-500"
              }`}
            />
            <span className="text-[10px] text-[#6B7280]">
              {isConnected ? "Connected" : "Disconnected"}
            </span>
            {account.username && account.username !== displayName && (
              <span className="text-[10px] text-[#9CA3AF] truncate">
                • @{account.username}
              </span>
            )}
          </div>
        </div>
      </div>

      <div
        className={`w-5 h-5 rounded-full border-2 flex items-center justify-center transition-all shrink-0 ml-2 ${
          isSelected ? "bg-[#0F766E] border-[#0F766E]" : "border-[#E7E5E4]"
        }`}
      >
        {isSelected && <Check className="w-3 h-3 text-white" />}
      </div>
    </button>
  );
};
