"use client";

import { useEffect } from "react";

/** Last resort: an error in the root layout itself. Replaces it, so it brings its own <html>, <body> and styles. */
export default function GlobalError({
  error,
  retry,
}: {
  error: unknown;
  retry: () => void;
}) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <html lang="en">
      <body
        style={{
          fontFamily: "system-ui, sans-serif",
          minHeight: "100vh",
          display: "grid",
          placeItems: "center",
          margin: 0,
          textAlign: "center",
        }}
      >
        <div role="alert">
          <h1 style={{ fontSize: "1.5rem" }}>Something went wrong</h1>
          <p style={{ color: "#666" }}>The app couldn&apos;t start.</p>
          <button onClick={() => retry()} style={{ padding: "0.5rem 1rem" }}>
            Try again
          </button>
        </div>
      </body>
    </html>
  );
}
