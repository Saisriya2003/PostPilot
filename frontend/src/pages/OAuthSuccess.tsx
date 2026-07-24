import { useEffect } from "react";

export function OAuthSuccessPage() {
  useEffect(() => {
    // Get parameters from URL
    const params = new URLSearchParams(window.location.search);
    const provider = params.get("provider");
    const username = params.get("username");

    // Send message to parent window (opener)
    if (window.opener) {
      window.opener.postMessage(
        {
          type: "oauth-success",
          provider,
          username,
        },
        window.location.origin
      );

      // Close this popup after a short delay
      setTimeout(() => {
        window.close();
      }, 1500);
    }
  }, []);

  const params = new URLSearchParams(window.location.search);
  const provider = params.get("provider");
  const username = params.get("username");

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F8F8F6]">
      <div className="bg-white p-8 rounded-2xl shadow-lg text-center max-w-md">
        <div className="w-16 h-16 rounded-full bg-[#ECFDF5] flex items-center justify-center mx-auto mb-4">
          <svg
            className="w-8 h-8 text-[#0F766E]"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M5 13l4 4L19 7"
            />
          </svg>
        </div>
        <h1 className="text-2xl font-semibold text-[#111827] mb-2">
          Successfully Connected!
        </h1>
        <p className="text-[#6B7280] mb-4">
          Your {provider} account <span className="font-medium">{username}</span> has been connected.
        </p>
        <p className="text-sm text-[#9CA3AF]">This window will close automatically...</p>
      </div>
    </div>
  );
}
