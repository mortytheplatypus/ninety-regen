"use client";

import { useEffect } from "react";

import { Button } from "@/components/ui/button";

/** A render error anywhere under the root layout: say so, and let the user retry instead of a blank screen. */
export default function Error({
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
    <main className="grid min-h-screen place-items-center p-6">
      <div role="alert" className="w-full max-w-sm space-y-4 text-center">
        <h1 className="text-2xl font-semibold">Something went wrong</h1>
        <p className="text-sm text-muted-foreground">
          An unexpected error stopped this page from loading. Your data is safe.
        </p>
        <Button onClick={() => retry()}>Try again</Button>
      </div>
    </main>
  );
}
