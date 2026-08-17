import React from "react";
import { PlatformLogo } from "./PlatformLogo";
import { SocialDestinationCard } from "./SocialDestinationCard";
import { SocialAccount } from "../types/socialAccount";

interface PlatformDestinationGroupProps {
  platformId: string;
  platformLabel: string;
  accounts: SocialAccount[];
  selectedAccountIds: number[];
  onToggleAccount: (account: SocialAccount) => void;
  onToggleGroup: (platformId: string, accounts: SocialAccount[], shouldSelectAll: boolean) => void;
}

export const PlatformDestinationGroup: React.FC<PlatformDestinationGroupProps> = ({
  platformId,
  platformLabel,
  accounts,
  selectedAccountIds,
  onToggleAccount,
  onToggleGroup,
}) => {
  const activeAccounts = accounts.filter(
    (acc) => acc.is_connected !== false && acc.is_active !== false
  );
  
  const selectedActiveCount = activeAccounts.filter((acc) =>
    selectedAccountIds.includes(acc.id)
  ).length;

  const allActiveSelected =
    activeAccounts.length > 0 && selectedActiveCount === activeAccounts.length;

  const isSomeActiveSelected =
    selectedActiveCount > 0 && selectedActiveCount < activeAccounts.length;

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between pb-2 border-b border-[#E7E5E4]">
        <div className="flex items-center gap-2">
          <PlatformLogo platform={platformId} size={24} rounded="md" />
          <h3 className="font-semibold text-sm text-[#111827]">{platformLabel}</h3>
          <span className="text-xs text-[#9CA3AF]">({accounts.length} connected)</span>
        </div>

        {activeAccounts.length > 0 && (
          <button
            type="button"
            onClick={() => onToggleGroup(platformId, activeAccounts, !allActiveSelected)}
            className="flex items-center gap-1.5 text-xs text-[#0F766E] hover:text-[#0D655D] font-medium transition-colors cursor-pointer"
          >
            <input
              type="checkbox"
              checked={allActiveSelected}
              ref={(el) => {
                if (el) el.indeterminate = isSomeActiveSelected;
              }}
              onChange={() => onToggleGroup(platformId, activeAccounts, !allActiveSelected)}
              className="rounded border-[#E7E5E4] text-[#0F766E] focus:ring-[#0F766E]"
            />
            <span>
              {allActiveSelected ? "Deselect Group" : "Select Group"}
            </span>
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {accounts.map((account) => (
          <SocialDestinationCard
            key={account.id}
            account={account}
            isSelected={selectedAccountIds.includes(account.id)}
            onToggle={onToggleAccount}
          />
        ))}
      </div>
    </div>
  );
};
