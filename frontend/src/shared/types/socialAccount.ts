/**
 * Social Account & Destination Selection Types for Phase 4
 */

export interface SocialAccount {
  id: number;
  user_id: number;
  platform_id: number;
  platform_name?: string;
  account_id: string;
  username: string;
  display_name?: string;
  avatar_url?: string;
  profile_image_url?: string;
  is_connected: boolean;
  is_active: boolean;
  deleted_at?: string | null;
  followers_count?: number;
  account_metadata?: Record<string, any>;
  platform?: {
    id: number;
    name: string;
    platform_type: string;
  };
}

export interface SelectedDestination {
  social_account_id: number;
  platform_id: number;
  platform_name: string;
  account_name: string;
  username: string;
  avatar_url?: string;
}

export interface PlatformDestinationGroup {
  platformId: string;
  platformName: string;
  color: string;
  connectedAccounts: SocialAccount[];
  selectedCount: number;
  allActiveSelected: boolean;
}
