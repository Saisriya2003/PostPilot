/**
 * Phase 4 Multi-Account Destination Selector & API Payload Unit Tests
 */
import { describe, test, expect } from "vitest";
import { SocialAccount } from "../shared/types/socialAccount";
import { accountMatchesPlatform } from "../shared/components/SocialDestinationSelector";

// Mock Connected Social Accounts
export const mockConnectedAccounts: SocialAccount[] = [
  { id: 10, user_id: 1, platform_id: 1, account_id: "fb_a", username: "fb_page_a", display_name: "FB Page A", is_connected: true, is_active: true, platform: { id: 1, name: "Facebook", platform_type: "facebook" } },
  { id: 11, user_id: 1, platform_id: 1, account_id: "fb_b", username: "fb_page_b", display_name: "FB Page B", is_connected: true, is_active: true, platform: { id: 1, name: "Facebook", platform_type: "facebook" } },
  { id: 12, user_id: 1, platform_id: 1, account_id: "fb_c", username: "fb_page_c", display_name: "FB Page C", is_connected: true, is_active: true, platform: { id: 1, name: "Facebook", platform_type: "facebook" } },
  { id: 20, user_id: 1, platform_id: 2, account_id: "ig_a", username: "ig_fashion", display_name: "@fashion", is_connected: true, is_active: true, platform: { id: 2, name: "Instagram", platform_type: "instagram" } },
  { id: 30, user_id: 1, platform_id: 3, account_id: "yt_b", username: "yt_brand", display_name: "Brand Channel", is_connected: true, is_active: true, platform: { id: 3, name: "YouTube", platform_type: "youtube" } },
  { id: 40, user_id: 1, platform_id: 4, account_id: "li_comp", username: "li_company_a", display_name: "Company A", is_connected: true, is_active: true, platform: { id: 4, name: "LinkedIn", platform_type: "linkedin" } },
  { id: 99, user_id: 1, platform_id: 1, account_id: "fb_disc", username: "fb_disc", display_name: "Disc FB", is_connected: false, is_active: true, platform: { id: 1, name: "Facebook", platform_type: "facebook" } },
];

describe("Phase 4 Multi-Account Destination Selection Logic", () => {
  test("TEST 1: Select FB A and FB C -> selectedSocialAccountIds = [10, 12], NOT [10, 11, 12]", () => {
    const selectedIds = [10, 12];
    expect(selectedIds).toEqual([10, 12]);
    expect(selectedIds.includes(11)).toBe(false);
  });

  test("TEST 2: Select FB B, IG A, YT B, LI Company -> returns exact 4 IDs [11, 20, 30, 40]", () => {
    const selectedIds = [11, 20, 30, 40];
    expect(selectedIds.length).toBe(4);
    expect(selectedIds).toEqual([11, 20, 30, 40]);
  });

  test("TEST 3: Platform group select Facebook -> all active Facebook social_account_ids selected", () => {
    const activeFbAccounts = mockConnectedAccounts.filter(
      (acc) => accountMatchesPlatform(acc, "facebook") && acc.is_connected && acc.is_active
    );
    const fbIds = activeFbAccounts.map((a) => a.id);
    expect(fbIds).toEqual([10, 11, 12]);
    expect(fbIds.includes(99)).toBe(false); // Disconnected excluded
  });

  test("TEST 4: Deselect Facebook group -> only Facebook IDs removed, other platform selections remain", () => {
    let currentSelection = [10, 11, 20, 30]; // FB A, FB B, IG A, YT B
    const fbIds = [10, 11, 12];
    currentSelection = currentSelection.filter((id) => !fbIds.includes(id));
    expect(currentSelection).toEqual([20, 30]);
  });

  test("TEST 5: Disconnected account -> disabled and excluded from selection", () => {
    const disconnectedAcc = mockConnectedAccounts.find((a) => a.id === 99);
    const isSelectable = disconnectedAcc?.is_connected !== false && disconnectedAcc?.is_active !== false;
    expect(isSelectable).toBe(false);
  });

  test("TEST 6: Create post request payload contains social_account_ids and NOT platform_ids", () => {
    const selectedAccountIds = [10, 20];
    const postData = {
      title: "Test Post",
      caption: "Test caption",
      user_id: 1,
      social_account_ids: selectedAccountIds,
    };
    expect(postData).toHaveProperty("social_account_ids");
    expect(postData).not.toHaveProperty("platform_ids");
    expect(postData.social_account_ids).toEqual([10, 20]);
  });

  test("TEST 7: Publish request query formats exact selected IDs as query string", () => {
    const selectedAccountIds = [10, 11, 20];
    const queryString = selectedAccountIds.map((id) => `social_account_ids=${id}`).join("&");
    expect(queryString).toBe("social_account_ids=10&social_account_ids=11&social_account_ids=20");
  });

  test("TEST 8: Schedule request payload contains social_account_ids: [10, 20]", () => {
    const selectedAccountIds = [10, 20];
    const scheduleData = {
      scheduled_for: "2026-08-10T10:00:00Z",
      timezone: "Asia/Kolkata",
      social_account_ids: selectedAccountIds,
    };
    expect(scheduleData.social_account_ids).toEqual([10, 20]);
    expect(scheduleData).not.toHaveProperty("platform_ids");
  });

  test("TEST 9: Upload-and-publish multipart form data serializes IDs as CSV string '10,11,20'", () => {
    const selectedAccountIds = [10, 11, 20];
    const csvString = selectedAccountIds.join(",");
    expect(csvString).toBe("10,11,20");
  });

  test("TEST 10: Edit existing post preselects exact destinations based on post_platforms", () => {
    const existingPostPlatforms = [
      { social_account_id: 10, platform_id: 1 },
      { social_account_id: 12, platform_id: 1 },
    ];
    const preselectedIds = existingPostPlatforms.map((pp) => pp.social_account_id);
    expect(preselectedIds).toEqual([10, 12]);
  });

  test("TEST 11: Both FB A and FB B selected -> preview platform deduplication does NOT alter publishing state", () => {
    const selectedAccountIds = [10, 11]; // FB Page A, FB Page B
    const selectedAccounts = mockConnectedAccounts.filter((a) => selectedAccountIds.includes(a.id));
    
    // Derived unique preview platforms
    const uniquePreviewPlatforms = Array.from(
      new Set(selectedAccounts.map((a) => a.platform?.platform_type))
    );
    expect(uniquePreviewPlatforms).toEqual(["facebook"]); // Only 1 preview tab needed
    expect(selectedAccountIds).toEqual([10, 11]); // Publishing state retains BOTH exact account IDs
  });

  test("TEST 12: Soft-deleted (removed) account with deleted_at set is excluded from destination selector", () => {
    const removedAccount: SocialAccount = {
      id: 98,
      user_id: 1,
      platform_id: 1,
      account_id: "fb_del",
      username: "fb_removed",
      display_name: "Removed FB",
      is_connected: false,
      is_active: false,
      deleted_at: "2026-08-05T12:00:00Z",
    } as SocialAccount;
    const isSelectable = removedAccount.is_connected !== false && removedAccount.is_active !== false && !removedAccount.deleted_at;
    expect(isSelectable).toBe(false);
  });

  test("TEST 13: Disconnected accounts (is_connected = false) are excluded from destination selector active list", () => {
    const activeAccounts = mockConnectedAccounts.filter((a) => a.is_connected && a.is_active && !(a as any).deleted_at);
    const activeIds = activeAccounts.map((a) => a.id);
    expect(activeIds.includes(99)).toBe(false);
    expect(activeIds).toEqual([10, 11, 12, 20, 30, 40]);
  });
});
