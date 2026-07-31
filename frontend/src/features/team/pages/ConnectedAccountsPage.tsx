import { useState, useEffect } from "react";
import { Page } from "@/shared/types";
import { Btn, StatusBadge, Card, SectionHeader, PlatformLogo } from "@/shared/components/primitives";
import { Plus, RefreshCw, Trash2, Copy, Check } from "lucide-react";
import { platformDisplayName } from "@/shared/components/PlatformLogo";
import { getAuthUserId } from "@/features/auth/api";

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
  last_synced: string | null;
  created_at: string;
}

export function ConnectedAccountsPage({ navigate }: { navigate: (p: Page) => void }) {
  const [accounts, setAccounts] = useState<ConnectedAccount[]>([]);
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  const showFeedback = (message: string, ms = 6000) => {
    setFeedback(message);
    setTimeout(() => setFeedback(null), ms);
  };

  useEffect(() => {
    fetchAccounts();

    const handleMessage = (event: MessageEvent) => {
      const data = event.data;
      if (!data || typeof data !== "object") return;

      if (data.type === "oauth-success") {
        const label = platformDisplayName(String(data.provider || "account"));
        showFeedback(`${label} connected${data.username ? `: ${data.username}` : ""}`);
        fetchAccounts();
      } else if (data.type === "oauth-error") {
        const err = data.error || data.message || "Unknown error";
        showFeedback(`Failed to connect ${data.provider || "account"}: ${err}`, 15000);
        fetchAccounts();
      }
    };

    window.addEventListener("message", handleMessage);
    return () => window.removeEventListener("message", handleMessage);
  }, []);

  const fetchAccounts = async () => {
    try {
      const userId = getAuthUserId();
      const response = await fetch(`http://127.0.0.1:8000/api/v1/social-accounts/?user_id=${userId}`);
      if (response.ok) {
        const data = await response.json();
        setAccounts(data);
      }
    } catch (error) {
      console.error("Failed to fetch accounts:", error);
      showFeedback("Failed to load accounts");
    } finally {
      setLoading(false);
    }
  };

  const handleDisconnect = async (accountId: number, platform: string) => {
    if (!confirm(`Are you sure you want to disconnect your ${platform} account?`)) {
      return;
    }

    try {
      const response = await fetch(`http://127.0.0.1:8000/api/v1/social-accounts/${accountId}`, {
        method: "DELETE",
      });

      if (response.ok) {
        showFeedback(`${platform} account disconnected successfully`);
        fetchAccounts();
      } else {
        showFeedback(`Failed to disconnect ${platform} account`);
      }
    } catch (error) {
      console.error("Failed to disconnect account:", error);
      showFeedback("Failed to disconnect account");
    }
  };

  const handleConnect = async (provider: string) => {
    try {
      const userId = getAuthUserId();
      const response = await fetch(
        `http://127.0.0.1:8000/api/v1/social-accounts/connect/initiate?provider=${provider}&user_id=${userId}&rerequest=true`,
        { method: "POST" }
      );

      const data = await response.json();

      if (response.ok) {
        const label = platformDisplayName(provider);
        showFeedback(`Sign in with your ${label} account in the popup window…`);
        const popup = window.open(
          data.authorization_url,
          `${provider}_oauth`,
          "width=600,height=720,menubar=no,toolbar=no,status=no"
        );
        if (!popup) {
          showFeedback("Popup blocked — allow popups for this site, then try again.");
          return;
        }
        popup.focus();
        // Refresh list after user finishes OAuth (or closes popup)
        const timer = window.setInterval(() => {
          if (popup.closed) {
            window.clearInterval(timer);
            fetchAccounts();
            showFeedback(`${label} connection updated. Refresh if it doesn't appear yet.`);
          }
        }, 1000);
        window.setTimeout(() => window.clearInterval(timer), 120000);
      } else {
        const errorMsg = data.error || `Failed to initiate ${provider} connection`;
        showFeedback(`Error: ${errorMsg}`);
        console.error(`Failed to connect ${provider}:`, data);
      }
    } catch (error) {
      console.error("Failed to connect account:", error);
      showFeedback(`Network error: ${error instanceof Error ? error.message : "Failed to connect"}`);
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

  const groupedAccounts = accounts.reduce(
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

  return (
    <div>
      <SectionHeader
        title="Connected Accounts"
        description="Manage your social media connections"
        action={
          <Btn variant="primary" onClick={() => handleConnect("instagram")}>
            <Plus className="w-4 h-4" /> Connect Account
          </Btn>
        }
      />

      {feedback && (
        <div className="mb-4 rounded-lg border border-[#0F766E]/20 bg-[#ECFDF5] px-3 py-2 text-sm text-[#0F766E]">
          {feedback}
        </div>
      )}

      {accounts.length === 0 ? (
        <Card className="p-12 text-center">
          <div className="w-16 h-16 rounded-full bg-[#F3F4F6] flex items-center justify-center mx-auto mb-4">
            <Plus className="w-8 h-8 text-[#9CA3AF]" />
          </div>
          <h3 className="font-semibold text-[#111827] mb-2">No Connected Accounts</h3>
          <p className="text-sm text-[#6B7280] mb-6">Connect your social media accounts to start posting</p>
          <Btn variant="primary" onClick={() => handleConnect("youtube")}>
            <Plus className="w-4 h-4" /> Connect YouTube
          </Btn>
        </Card>
      ) : (
        <div className="space-y-6">
          {Object.entries(groupedAccounts).map(([provider, platformAccounts]) => (
            <div key={provider}>
              <div className="mb-3 flex flex-wrap items-center gap-2">
                <PlatformLogo platform={provider} size={32} />
                <h3 className="font-semibold text-[#111827]">{platformDisplayName(provider)}</h3>
                <span className="text-xs bg-[#F3F4F6] text-[#6B7280] px-2 py-1 rounded-full">
                  {platformAccounts.length} {platformAccounts.length === 1 ? "account" : "accounts"}
                </span>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                {platformAccounts.map((account) => (
                  <Card key={account.id} className="p-5">
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex items-center gap-3 flex-1 min-w-0">
                        {account.avatar_url && (
                          <img
                            src={account.avatar_url}
                            alt={account.username}
                            className="w-10 h-10 rounded-full"
                            referrerPolicy="no-referrer"
                          />
                        )}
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
                      <StatusBadge status={account.is_connected ? "connected" : "disconnected"} />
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

                    {!account.is_connected && (
                      <div className="mb-3 px-3 py-2 bg-red-50 border border-red-200 rounded-lg">
                        <p className="text-xs text-red-600 font-medium">Token Expired</p>
                        <p className="text-xs text-red-500 mt-1">Please reconnect to restore access</p>
                      </div>
                    )}

                    <div className="flex gap-2 pt-3 border-t border-[#F3F4F6]">
                      <Btn
                        variant={!account.is_connected ? "primary" : "secondary"}
                        size="sm"
                        onClick={() => handleConnect(provider)}
                      >
                        <RefreshCw className="w-3 h-3" />{" "}
                        {!account.is_connected ? "Reconnect Now" : "Reconnect"}
                      </Btn>
                      <Btn
                        variant="ghost"
                        size="sm"
                        className="ml-auto text-red-500 hover:bg-red-50"
                        onClick={() => handleDisconnect(account.id, provider)}
                      >
                        <Trash2 className="w-3 h-3" /> Disconnect
                      </Btn>
                    </div>
                  </Card>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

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
    </div>
  );
}
