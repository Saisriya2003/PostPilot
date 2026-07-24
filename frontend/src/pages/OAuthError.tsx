import { useEffect } from "react";

export function OAuthErrorPage() {
  useEffect(() => {
    // Get parameters from URL
    const params = new URLSearchParams(window.location.search);
    const provider = params.get("provider");
    const error = params.get("error");

    // Send message to parent window (opener)
    if (window.opener) {
      window.opener.postMessage(
        {
          type: "oauth-error",
          provider,
          error,
        },
        window.location.origin
      );

      // Close this popup after a delay
      setTimeout(() => {
        window.close();
      }, 3000);
    }
  }, []);

  const params = new URLSearchParams(window.location.search);
  const provider = params.get("provider");
  const error = params.get("error");

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F8F8F6]">
      <div className="bg-white p-8 rounded-2xl shadow-lg text-center max-w-md">
        <div className="w-16 h-16 rounded-full bg-red-50 flex items-center justify-center mx-auto mb-4">
          <svg
            className="w-8 h-8 text-red-500"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M6 18L18 6M6 6l12 12"
            />
          </svg>
        </div>
        <h1 className="text-2xl font-semibold text-[#111827] mb-2">Connection Failed</h1>
        <p className="text-[#6B7280] mb-4">
          Failed to connect your {provider} account.
        </p>
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-3 mb-4">
            <p className="text-sm text-red-600">{error}</p>
          </div>
        )}
        <p className="text-sm text-[#9CA3AF]">This window will close automatically...</p>
      </div>
    </div>
  );
}
