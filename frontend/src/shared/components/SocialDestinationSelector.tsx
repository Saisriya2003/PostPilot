import React from "react";
import { Check, Plus } from "lucide-react";
import { PlatformLogo } from "./PlatformLogo";
import { PlatformDestinationGroup } from "./PlatformDestinationGroup";
import { SocialAccount } from "../types/socialAccount";

export const ALL_SUPPORTED_PLATFORMS = [
  { id: "facebook", label: "Facebook", color: "#1877F2", desc: "Pages & Groups" },
  { id: "instagram", label: "Instagram", color: "#E1306C", desc: "Business & Creator" },
  { id: "linkedin", label: "LinkedIn", color: "#0077B5", desc: "Personal & Pages" },
  { id: "youtube", label: "YouTube", color: "#FF0000", desc: "Channels & Brand Accounts" },
  { id: "twitter", label: "Twitter", color: "#1DA1F2", desc: "Profiles" },
  { id: "tiktok", label: "TikTok", color: "#010101", desc: "Personal & Business" },
];

export function accountMatchesPlatform(account: SocialAccount, platformId: string): boolean {
  if (!account) return false;
  const target = platformId.toLowerCase().trim();

  // 1. Direct provider field (returned by API: "facebook", "instagram", "linkedin", "youtube", "twitter", "tiktok")
  const provider = (account.provider || "").toLowerCase().trim();
  if (provider) {
    return provider === target;
  }

  // 2. Exact platform_type or platform.name match
  const platformType = (account.platform?.platform_type || "").toLowerCase().trim();
  if (platformType) {
    return platformType === target;
  }

  const platformName = (account.platform?.name || account.platform_name || "").toLowerCase().trim();
  if (platformName) {
    return platformName === target;
  }

  // 3. Database Platform ID numeric mapping fallback (used only when provider & platform_type are empty)
  // Real DB: ID 1 = Instagram, ID 2 = Facebook, ID 3 = Twitter, ID 4 = LinkedIn, ID 5 = YouTube, ID 6 = TikTok
  const dbPlatformIdMap: Record<string, number> = {
    instagram: 1,
    facebook: 2,
    twitter: 3,
    linkedin: 4,
    youtube: 5,
    tiktok: 6,
  };

  if (account.platform_id && dbPlatformIdMap[target] === account.platform_id) {
    return true;
  }

  return false;
}

interface SocialDestinationSelectorProps {
  connectedAccounts: SocialAccount[];
  selectedSocialAccountIds: number[];
  onSelectionChange: (
    selectedIds: number[],
    selectedAccounts: SocialAccount[],
    selectedPlatforms: string[]
  ) => void;
  onNavigateToConnect?: () => void;
}

export const SocialDestinationSelector: React.FC<SocialDestinationSelectorProps> = ({
  connectedAccounts,
  selectedSocialAccountIds,
  onSelectionChange,
  onNavigateToConnect,
}) => {
  const activeConnectedAccounts = connectedAccounts.filter(
    (acc) => acc.is_connected !== false && acc.is_active !== false && !acc.deleted_at
  );

  const selectedAccounts = connectedAccounts.filter((acc) =>
    selectedSocialAccountIds.includes(acc.id)
  );

  const derivedSelectedPlatforms = Array.from(
    new Set(
      ALL_SUPPORTED_PLATFORMS.filter((p) =>
        selectedAccounts.some((acc) => accountMatchesPlatform(acc, p.id))
      ).map((p) => p.id)
    )
  );

  const handleToggleAccount = (account: SocialAccount) => {
    let nextIds: number[];
    if (selectedSocialAccountIds.includes(account.id)) {
      nextIds = selectedSocialAccountIds.filter((id) => id !== account.id);
    } else {
      nextIds = [...selectedSocialAccountIds, account.id];
    }
    notifySelectionChange(nextIds);
  };

  const handleToggleGroup = (
    _platformId: string,
    platformAccounts: SocialAccount[],
    shouldSelectAll: boolean
  ) => {
    const groupActiveIds = platformAccounts
      .filter((acc) => acc.is_connected !== false && acc.is_active !== false && !acc.deleted_at)
      .map((acc) => acc.id);

    let nextIds: number[];
    if (shouldSelectAll) {
      nextIds = Array.from(new Set([...selectedSocialAccountIds, ...groupActiveIds]));
    } else {
      nextIds = selectedSocialAccountIds.filter((id) => !groupActiveIds.includes(id));
    }
    notifySelectionChange(nextIds);
  };

  const handleSelectAllActive = () => {
    const allActiveIds = activeConnectedAccounts.map((acc) => acc.id);
    notifySelectionChange(allActiveIds);
  };

  const handleDeselectAll = () => {
    notifySelectionChange([]);
  };

  const notifySelectionChange = (nextIds: number[]) => {
    const nextAccounts = connectedAccounts.filter((acc) => nextIds.includes(acc.id));
    const nextPlatforms = Array.from(
      new Set(
        ALL_SUPPORTED_PLATFORMS.filter((p) =>
          nextAccounts.some((acc) => accountMatchesPlatform(acc, p.id))
        ).map((p) => p.id)
      )
    );
    onSelectionChange(nextIds, nextAccounts, nextPlatforms);
  };

  const connectedPlatforms = ALL_SUPPORTED_PLATFORMS.filter((p) =>
    connectedAccounts.some((acc) => accountMatchesPlatform(acc, p.id))
  );

  const unconnectedPlatforms = ALL_SUPPORTED_PLATFORMS.filter(
    (p) => !connectedAccounts.some((acc) => accountMatchesPlatform(acc, p.id))
  );

  const allActiveSelected =
    activeConnectedAccounts.length > 0 &&
    selectedSocialAccountIds.length >= activeConnectedAccounts.length;

  return (
    <div className="space-y-6">
      {/* Top Header Actions */}
      <div className="flex items-center justify-between gap-4 bg-[#F8F8F6] p-4 rounded-xl border border-[#E7E5E4]">
        <div>
          <h2 className="text-sm font-semibold text-[#111827]">Destination Selection</h2>
          <p className="text-xs text-[#6B7280]">
            Select exact pages, channels, or profiles to publish your content to.
          </p>
        </div>

        {activeConnectedAccounts.length > 0 && (
          <div className="flex items-center gap-2 shrink-0">
            {allActiveSelected ? (
              <button
                type="button"
                onClick={handleDeselectAll}
                className="px-3 py-1.5 text-xs font-medium text-[#6B7280] hover:text-[#111827] bg-white border border-[#E7E5E4] rounded-lg transition-colors cursor-pointer"
              >
                Deselect All
              </button>
            ) : (
              <button
                type="button"
                onClick={handleSelectAllActive}
                className="px-3 py-1.5 text-xs font-medium text-[#0F766E] hover:bg-[#ECFDF5] bg-white border border-[#0F766E]/30 rounded-lg transition-colors cursor-pointer"
              >
                Select All ({activeConnectedAccounts.length})
              </button>
            )}
          </div>
        )}
      </div>

      {connectedAccounts.length === 0 ? (
        <div className="text-center py-12 border-2 border-dashed border-[#E7E5E4] rounded-2xl bg-white p-6">
          <p className="text-sm font-medium text-[#111827] mb-1">No Social Accounts Connected</p>
          <p className="text-xs text-[#6B7280] mb-4">
            Connect your Facebook Pages, Instagram Accounts, YouTube Channels, or LinkedIn Profiles to start posting.
          </p>
          {onNavigateToConnect && (
            <button
              type="button"
              onClick={onNavigateToConnect}
              className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold text-white bg-[#0F766E] hover:bg-[#0D655D] rounded-xl transition-colors cursor-pointer shadow-sm"
            >
              <Plus className="w-4 h-4" />
              Connect Social Accounts
            </button>
          )}
        </div>
      ) : (
        <div className="space-y-6">
          {connectedPlatforms.map((platform) => {
            const platformAccounts = connectedAccounts.filter((acc) =>
              accountMatchesPlatform(acc, platform.id)
            );

            return (
              <PlatformDestinationGroup
                key={platform.id}
                platformId={platform.id}
                platformLabel={platform.label}
                accounts={platformAccounts}
                selectedAccountIds={selectedSocialAccountIds}
                onToggleAccount={handleToggleAccount}
                onToggleGroup={handleToggleGroup}
              />
            );
          })}

          {/* Unconnected platforms list */}
          {unconnectedPlatforms.length > 0 && (
            <div className="pt-4 border-t border-[#E7E5E4]">
              <div className="flex items-center justify-between mb-3">
                <p className="text-xs font-semibold text-[#6B7280] uppercase tracking-wider">
                  Unconnected Platforms
                </p>
                {onNavigateToConnect && (
                  <button
                    type="button"
                    onClick={onNavigateToConnect}
                    className="text-xs text-[#0F766E] hover:underline font-medium"
                  >
                    + Add Connections
                  </button>
                )}
              </div>

              <div className="flex flex-wrap gap-2">
                {unconnectedPlatforms.map((platform) => (
                  <div
                    key={platform.id}
                    className="flex items-center gap-2 px-3 py-2 rounded-lg bg-[#FAFAFA] border border-[#E7E5E4] opacity-60"
                  >
                    <PlatformLogo platform={platform.id} size={18} rounded="md" />
                    <span className="text-xs font-medium text-[#6B7280]">{platform.label}</span>
                    <span className="text-[10px] text-red-500">(Not connected)</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Selected summary banner */}
      {selectedSocialAccountIds.length > 0 && (
        <div className="p-4 bg-[#ECFDF5] rounded-xl border border-[#0F766E]/20 flex items-center justify-between">
          <p className="text-sm font-medium text-[#0F766E]">
            ✓ {selectedSocialAccountIds.length} Social Destination
            {selectedSocialAccountIds.length > 1 ? "s" : ""} Selected
            {derivedSelectedPlatforms.length > 0 && (
              <span className="text-xs text-[#0F766E]/80 font-normal ml-2">
                across {derivedSelectedPlatforms.length} platform
                {derivedSelectedPlatforms.length > 1 ? "s" : ""}
              </span>
            )}
          </p>
        </div>
      )}
    </div>
  );
};
