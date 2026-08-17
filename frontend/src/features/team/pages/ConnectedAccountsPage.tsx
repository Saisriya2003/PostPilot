import { useState, useEffect } from "react";
import { Page } from "@/shared/types";
import { Btn, StatusBadge, Card, SectionHeader, PlatformLogo } from "@/shared/components/primitives";
import { Plus, RefreshCw, Trash2, Copy, Check, ChevronDown, ChevronUp, AlertTriangle } from "lucide-react";
import { platformDisplayName } from "@/shared/components/PlatformLogo";
import { apiClient } from "@/shared/utils/apiClient";

interface ConnectedAccount {
  id: number;
  user_id: number;
  platform_id: number;
  provider: string;
  account_id?: string;
  account_id_label?: string;
  username: string;
  display_name: string;
  avatar_url: string | null;
  followers_count: number;
  is_connected: boolean;
  is_active: boolean;
  deleted_at?: string | null;
  last_synced: string | null;
  created_at: string;
}

interface AccountAvatarProps {
  url: string | null;
  username: string;
  provider: string;
  size?: number;
}

function AccountAvatar({ url, username, provider, size = 40 }: AccountAvatarProps) {
  const [failed, setFailed] = useState(false);

  if (!url || failed) {
    const initial = username ? username.charAt(0).toUpperCase() : "?";
    return (
      <div
        className="rounded-full bg-[#0F766E]/10 text-[#0F766E] flex items-center justify-center font-bold shrink-0 border border-[#0F766E]/20"
        style={{ width: size, height: size, fontSize: size * 0.4 }}
      >
        {initial}
      </div>
    );
  }

  return (
    <img
      src={url}
      alt={username}
      className="rounded-full object-cover shrink-0"
      style={{ width: size, height: size }}
      referrerPolicy="no-referrer"
      onError={() => setFailed(true)}
    />
  );
}

export function ConnectedAccountsPage({ navigate: _navigate }: { navigate: (p: Page) => void }) {
  const [accounts, setAccounts] = useState<ConnectedAccount[]>([]);
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [showDisconnected, setShowDisconnected] = useState(false);
  const [accountToRemove, setAccountToRemove] = useState<ConnectedAccount | null>(null);
  const [userRole, setUserRole] = useState<string>("admin");

  const showFeedback = (message: string) => {
    setFeedback(message);
    setTimeout(() => setFeedback(null), 3000);
  };

  useEffect(() => {
    fetchAccounts();

    apiClient("/api/v1/auth/me")
      .then((me) => {
        if (me && me.role) setUserRole(me.role);
      })
      .catch(() => {});

    const handleMessage = (event: MessageEvent) => {
      if (event.origin !== window.location.origin) return;

      if (event.data.type === "oauth-success") {
        showFeedback(`${event.data.provider} account connected successfully!`);
        fetchAccounts();
      } else if (event.data.type === "oauth-error") {
        showFeedback(`Failed to connect ${event.data.provider}: ${event.data.error}`);
      }
    };

    window.addEventListener("message", handleMessage);
    return () => window.removeEventListener("message", handleMessage);
  }, []);

  const fetchAccounts = async () => {
    try {
      const data = await apiClient("/api/v1/social-accounts/?include_disconnected=true");
      setAccounts(data);
    } catch (error) {
      console.error("Failed to fetch accounts:", error);
      showFeedback("Failed to load accounts");
    } finally {
      setLoading(false);
    }
  };

  const handleDisconnect = async (accountId: number, platform: string) => {
    try {
      await apiClient(`/api/v1/social-accounts/${accountId}/disconnect`, { method: "POST" });
      showFeedback(`${platformDisplayName(platform)} account disconnected successfully`);
      fetchAccounts();
    } catch (error) {
      console.error("Failed to disconnect account:", error);
      showFeedback("Failed to disconnect account");
    }
  };

  const handleConfirmRemove = async () => {
    if (!accountToRemove) return;
    const { id, username } = accountToRemove;

    try {
      await apiClient(`/api/v1/social-accounts/${id}`, { method: "DELETE" });
      showFeedback(`${username} removed successfully`);
      setAccountToRemove(null);
      fetchAccounts();
    } catch (error) {
      console.error("Failed to remove account:", error);
      showFeedback("Failed to remove account");
    }
  };

  const handleConnect = async (provider: string) => {
    try {
      const data = await apiClient(
        `/api/v1/social-accounts/connect/initiate?provider=${provider}&rerequest=true`,
        { method: "POST" }
      );

      showFeedback(`Opening ${provider} authorization...`);
      window.open(data.authorization_url, "_blank", "width=600,height=700");
      setTimeout(() => fetchAccounts(), 5000);
    } catch (error) {
      console.error("Failed to connect account:", error);
      showFeedback(`Network error: ${error instanceof Error ? error.message : "Failed to connect"}`);
    }
  };

  const handleReconnect = async (accountId: number, provider: string) => {
    try {
      await apiClient(`/api/v1/social-accounts/${accountId}/reconnect`, { method: "POST" });
      showFeedback(`${platformDisplayName(provider)} account reconnected!`);
      fetchAccounts();
    } catch (error) {
      console.error("Failed to reconnect account:", error);
      showFeedback("Failed to reconnect account");
    }
  };

  const copyText = async (key: string, value: string) => {
    try {
      await navigator.clipboard.writeText(value);
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(null), 1500);
    } catch {
      showFeedback("Could not copy to clipboard");
    }
  };

  const formatFollowers = (count: number) => {
    if (count >= 1000000) return `${(count / 1000000).toFixed(1)}M`;
    if (count >= 1000) return `${(count / 1000).toFixed(1)}K`;
    return count.toString();
  };

  const IdRow = ({
    label,
    value,
    copyKey,
  }: {
    label: string;
    value?: string | null;
    copyKey: string;
  }) => (
    <div className="flex items-start justify-between gap-2 rounded-lg bg-[#F8F8F6] px-3 py-2">
      <div className="min-w-0">
        <p className="text-[10px] font-semibold uppercase tracking-wide text-[#9CA3AF]">{label}</p>
        <p className="mt-0.5 font-mono text-xs text-[#111827] break-all" title={value || undefined}>
          {value || "—"}
        </p>
      </div>
      {value ? (
        <button
          type="button"
          onClick={() => copyText(copyKey, value)}
          className="shrink-0 rounded-md p-1.5 text-[#6B7280] hover:bg-white hover:text-[#111827]"
          title="Copy"
        >
          {copiedKey === copyKey ? <Check className="w-3.5 h-3.5 text-[#0F766E]" /> : <Copy className="w-3.5 h-3.5" />}
        </button>
      ) : null}
    </div>
  );

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="w-8 h-8 border-4 border-[#0F766E] border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  const activeConnectedAccounts = accounts.filter((a) => a.is_connected && !a.deleted_at);
  const disconnectedAccounts = accounts.filter((a) => !a.is_connected && !a.deleted_at);

  const groupedConnectedAccounts = activeConnectedAccounts.reduce(
    (acc, account) => {
      if (!acc[account.provider]) acc[account.provider] = [];
      acc[account.provider].push(account);
      return acc;
    },
    {} as Record<string, ConnectedAccount[]>
  );

  const connectablePlatforms = [
    { name: "YouTube", provider: "youtube" },
    { name: "Instagram", provider: "instagram" },
    { name: "LinkedIn", provider: "linkedin" },
    { name: "Twitter/X", provider: "twitter" },
    { name: "Facebook", provider: "facebook" },
    { name: "TikTok", provider: "tiktok" },
  ];

  const canManageAccounts = userRole === "admin" || userRole === "super_admin";

  return (
    <div>
      <SectionHeader
        title="Connected Accounts"
        description="Manage your social media connections"
        action={
          canManageAccounts ? (
            <Btn variant="primary" onClick={() => handleConnect("facebook")}>
              <Plus className="w-4 h-4" /> Connect Account
            </Btn>
          ) : undefined
        }
      />

      {feedback && (
        <div className="mb-4 rounded-lg border border-[#0F766E]/20 bg-[#ECFDF5] px-3 py-2 text-sm text-[#0F766E]">
          {feedback}
        </div>
      )}

      {activeConnectedAccounts.length === 0 ? (
        <Card className="p-12 text-center mb-6">
          <div className="w-16 h-16 rounded-full bg-[#F3F4F6] flex items-center justify-center mx-auto mb-4">
            <Plus className="w-8 h-8 text-[#9CA3AF]" />
          </div>
          <h3 className="font-semibold text-[#111827] mb-2">No Connected Accounts</h3>
          <p className="text-sm text-[#6B7280] mb-6">
            {canManageAccounts ? "Connect your social media accounts to start posting" : "No connected social media accounts found for this workspace."}
          </p>
          {canManageAccounts && (
            <Btn variant="primary" onClick={() => handleConnect("facebook")}>
              <Plus className="w-4 h-4" /> Connect Facebook
            </Btn>
          )}
        </Card>
      ) : (
        <div className="space-y-6 mb-6">
          {Object.entries(groupedConnectedAccounts).map(([provider, platformAccounts]) => (
            <div key={provider}>
              <div className="mb-3 flex flex-wrap items-center gap-2">
                <PlatformLogo platform={provider} size={32} />
                <h3 className="font-semibold text-[#111827]">{platformDisplayName(provider)}</h3>
                <span className="text-xs bg-[#F3F4F6] text-[#6B7280] px-2 py-1 rounded-full font-medium">
                  {platformAccounts.length} {platformAccounts.length === 1 ? "account" : "accounts"}
                </span>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                {platformAccounts.map((account) => (
                  <Card key={account.id} className="p-5">
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex items-center gap-3 flex-1 min-w-0">
                        <AccountAvatar
                          url={account.avatar_url}
                          username={account.username}
                          provider={provider}
                          size={40}
                        />
                        <div className="flex-1 min-w-0">
                          <h4 className="font-semibold text-[#111827] truncate">{account.username}</h4>
                          {account.display_name && account.display_name !== account.username && (
                            <p className="text-xs text-[#9CA3AF] truncate">{account.display_name}</p>
                          )}
                          <p className="text-xs text-[#6B7280] mt-0.5">
                            {formatFollowers(account.followers_count)}{" "}
                            {provider === "youtube" ? "subscribers" : "followers"}
                          </p>
                        </div>
                      </div>
                      <StatusBadge status="connected" />
                    </div>

                    <div className="space-y-2 mb-3">
                      <IdRow
                        label={account.account_id_label || "Platform Account ID"}
                        value={account.account_id}
                        copyKey={`acct-${account.id}`}
                      />
                      <div className="grid grid-cols-2 gap-2">
                        <div>
                          <p className="text-[10px] text-[#9CA3AF] uppercase tracking-wide">Last Synced</p>
                          <p className="text-xs font-medium text-[#111827]">
                            {account.last_synced
                              ? new Date(account.last_synced).toLocaleDateString()
                              : "Never"}
                          </p>
                        </div>
                        <div>
                          <p className="text-[10px] text-[#9CA3AF] uppercase tracking-wide">Connected</p>
                          <p className="text-xs font-medium text-[#111827]">
                            {new Date(account.created_at).toLocaleDateString()}
                          </p>
                        </div>
                      </div>
                    </div>

                    {canManageAccounts && (
                      <div className="flex gap-2 pt-3 border-t border-[#F3F4F6]">
                        <Btn
                          variant="ghost"
                          size="sm"
                          className="ml-auto text-amber-700 hover:bg-amber-50"
                          onClick={() => handleDisconnect(account.id, provider)}
                        >
                          Disconnect
                        </Btn>
                      </div>
                    )}
                  </Card>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Disconnected Accounts Section */}
      {disconnectedAccounts.length > 0 && (
        <div className="mb-6">
          <button
            type="button"
            onClick={() => setShowDisconnected(!showDisconnected)}
            className="flex items-center gap-2 text-sm font-medium text-[#6B7280] hover:text-[#111827] mb-3 transition-colors"
          >
            {showDisconnected ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            {showDisconnected ? "Hide disconnected" : "Show disconnected"} ({disconnectedAccounts.length})
          </button>

          {showDisconnected && (
            <div className="space-y-4">
              <h4 className="text-xs font-semibold text-[#9CA3AF] uppercase tracking-wider">
                Disconnected Accounts ({disconnectedAccounts.length})
              </h4>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                {disconnectedAccounts.map((account) => (
                  <Card key={account.id} className="p-5 border-dashed border-[#D6D3D1]">
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex items-center gap-3 flex-1 min-w-0">
                        <AccountAvatar
                          url={account.avatar_url}
                          username={account.username}
                          provider={account.provider}
                          size={40}
                        />
                        <div className="flex-1 min-w-0">
                          <h4 className="font-semibold text-[#111827] truncate">{account.username}</h4>
                          <p className="text-xs text-[#6B7280]">{platformDisplayName(account.provider)}</p>
                        </div>
                      </div>
                      <StatusBadge status="disconnected" />
                    </div>

                    {canManageAccounts && (
                      <div className="flex items-center gap-2 pt-3 border-t border-[#F3F4F6]">
                        <Btn
                          variant="primary"
                          size="sm"
                          onClick={() => handleReconnect(account.id, account.provider)}
                        >
                          <RefreshCw className="w-3 h-3 mr-1" /> Reconnect
                        </Btn>
                        <Btn
                          variant="ghost"
                          size="sm"
                          className="ml-auto text-red-600 hover:bg-red-50"
                          onClick={() => setAccountToRemove(account)}
                        >
                          <Trash2 className="w-3 h-3 mr-1" /> Remove
                        </Btn>
                      </div>
                    )}
                  </Card>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Connect another platform card */}
      {canManageAccounts && (
        <Card className="p-5 mt-6">
          <h3 className="font-semibold text-[#111827] mb-3">Connect another platform</h3>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
            {connectablePlatforms.map((p) => (
              <button
                key={p.provider}
                onClick={() => handleConnect(p.provider)}
                className="flex items-center gap-3 rounded-xl border border-[#E7E5E4] p-3 text-left hover:border-[#0F766E]/40 hover:bg-[#F8F8F6] transition-colors"
              >
                <PlatformLogo platform={p.provider} size={36} />
                <p className="text-sm font-medium text-[#111827]">{p.name}</p>
              </button>
            ))}
          </div>
        </Card>
      )}

      {/* Remove Confirmation Modal */}
      {accountToRemove && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-xs p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-[#E7E5E4]">
            <div className="flex items-center gap-3 text-red-600 mb-4">
              <div className="w-10 h-10 rounded-full bg-red-50 flex items-center justify-center shrink-0">
                <AlertTriangle className="w-5 h-5" />
              </div>
              <h3 className="text-lg font-bold text-[#111827]">
                Remove {platformDisplayName(accountToRemove.provider)} account?
              </h3>
            </div>

            <p className="text-sm text-[#4B5563] mb-4 leading-relaxed">
              <span className="font-semibold text-[#111827]">"{accountToRemove.username}"</span> will be removed from PostPilot.
            </p>
            <p className="text-xs text-[#6B7280] mb-6 leading-relaxed bg-[#F8F8F6] p-3 rounded-xl">
              Existing post history and analytics will be preserved. To use this account again, you will need to connect it through {platformDisplayName(accountToRemove.provider)}.
            </p>

            <div className="flex justify-end gap-3">
              <Btn variant="secondary" onClick={() => setAccountToRemove(null)}>
                Cancel
              </Btn>
              <Btn
                variant="primary"
                className="bg-red-600 hover:bg-red-700 text-white border-transparent"
                onClick={handleConfirmRemove}
              >
                Remove Account
              </Btn>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
