"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const REDIRECT_SECONDS = 8;

/** Unknown URL: say so kindly, then send the user to `/` (their team when signed in, the sign-in form otherwise). */
export default function NotFound() {
  const router = useRouter();
  const [secondsLeft, setSecondsLeft] = useState(REDIRECT_SECONDS);

  useEffect(() => {
    const timer = setInterval(() => setSecondsLeft((s) => s - 1), 1000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    if (secondsLeft <= 0) router.replace("/");
  }, [secondsLeft, router]);

  return (
    <main className="grid min-h-screen place-items-center p-6">
      <div className="w-full max-w-sm space-y-6 text-center">
        <p className="text-6xl font-semibold tracking-tight text-muted-foreground">
          404
        </p>
        <div className="space-y-1">
          <p className="text-sm text-muted-foreground">
            This page wandered off, or never existed.
          </p>
        </div>
        <div className="space-y-2">
          <div
            className="h-1 overflow-hidden rounded-full bg-muted"
            role="progressbar"
            aria-label="Redirecting"
            aria-valuemin={0}
            aria-valuemax={REDIRECT_SECONDS}
            aria-valuenow={REDIRECT_SECONDS - secondsLeft}
          >
            <div
              className="h-full bg-primary transition-[width] duration-1000 ease-linear"
              style={{
                width: `${((REDIRECT_SECONDS - secondsLeft) / REDIRECT_SECONDS) * 100}%`,
              }}
            />
          </div>
          <p className="text-sm text-muted-foreground">
            Taking you back in {Math.max(secondsLeft, 0)}s
          </p>
        </div>
        <Link href="/" className={cn(buttonVariants({ size: "lg" }))}>
          Go now
        </Link>
      </div>
    </main>
  );
}
