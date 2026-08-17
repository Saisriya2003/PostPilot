import React from "react";
import { PlatformLogo } from "./PlatformLogo";
import { SocialAccount } from "../types/socialAccount";
import { ALL_SUPPORTED_PLATFORMS, accountMatchesPlatform } from "./SocialDestinationSelector";

interface PublishDestinationSummaryProps {
  selectedAccounts: SocialAccount[];
}

export const PublishDestinationSummary: React.FC<PublishDestinationSummaryProps> = ({
  selectedAccounts,
}) => {
  if (!selectedAccounts || selectedAccounts.length === 0) {
    return (
      <div className="p-4 bg-[#FEF2F2] border border-red-200 rounded-xl text-sm text-red-600">
        No publishing destinations selected.
      </div>
    );
  }

  const groupedPlatforms = ALL_SUPPORTED_PLATFORMS.filter((platform) =>
    selectedAccounts.some((acc) => accountMatchesPlatform(acc, platform.id))
  );

  return (
    <div className="space-y-4 bg-white p-5 rounded-2xl border border-[#E7E5E4]">
      <div className="flex items-center justify-between pb-3 border-b border-[#E7E5E4]">
        <h3 className="text-sm font-semibold text-[#111827]">
          Target Publishing Destinations ({selectedAccounts.length})
        </h3>
        <span className="text-xs text-[#0F766E] font-medium bg-[#ECFDF5] px-2.5 py-1 rounded-full border border-[#0F766E]/20">
          {groupedPlatforms.length} Platform{groupedPlatforms.length > 1 ? "s" : ""}
        </span>
      </div>

      <div className="space-y-3">
        {groupedPlatforms.map((platform) => {
          const accountsForPlatform = selectedAccounts.filter((acc) =>
            accountMatchesPlatform(acc, platform.id)
          );

          return (
            <div key={platform.id} className="space-y-2">
              <div className="flex items-center gap-2 text-xs font-semibold text-[#374151]">
                <PlatformLogo platform={platform.id} size={18} rounded="md" />
                <span>{platform.label}</span>
                <span className="text-[#9CA3AF] font-normal">
                  ({accountsForPlatform.length})
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pl-6">
                {accountsForPlatform.map((acc) => {
                  const avatarUrl = acc.avatar_url || acc.profile_image_url;
                  const name = acc.display_name || acc.username || `Account #${acc.id}`;

                  return (
                    <div
                      key={acc.id}
                      className="flex items-center gap-2.5 p-2 rounded-lg bg-[#F8F8F6] border border-[#E7E5E4] min-w-0"
                    >
                      {avatarUrl ? (
                        <img
                          src={avatarUrl}
                          alt={name}
                          className="w-6 h-6 rounded-full object-cover shrink-0 border border-[#E7E5E4]"
                        />
                      ) : (
                        <div className="w-6 h-6 rounded-full bg-[#0F766E] text-white flex items-center justify-center font-bold text-[10px] shrink-0">
                          {name.charAt(0).toUpperCase()}
                        </div>
                      )}
                      <span className="text-xs font-medium text-[#111827] truncate">
                        {name}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
