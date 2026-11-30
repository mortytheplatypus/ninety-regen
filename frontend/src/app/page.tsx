"use client";

import { SignIn } from "@/components/sign-in";
import { Button } from "@/components/ui/button";
import { useMe } from "@/lib/queries";
import { setUserId, useUserId } from "@/lib/session";

/** Signed out (or a stale user id): the picker. Signed in: who you are, until the Team page exists. */
export default function Home() {
  const userId = useUserId();
  const me = useMe();

  if (userId === undefined) return null; // hydrating
  if (!userId || me.isError) return <SignIn />;

  return (
    <main className="mx-auto w-full max-w-md space-y-4 p-6">
      <p>{me.data ? `Signed in as ${me.data.name}` : "Loading…"}</p>
      <Button variant="outline" onClick={() => setUserId(null)}>
        Switch user
      </Button>
    </main>
  );
}
