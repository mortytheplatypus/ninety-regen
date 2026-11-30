"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { SignIn } from "@/components/sign-in";
import { teamSlug } from "@/lib/format";
import { useMe } from "@/lib/queries";
import { useUserId } from "@/lib/session";

/** Signed out (or a stale user id): the picker. Signed in: straight to the first team. */
export default function Home() {
  const userId = useUserId();
  const me = useMe();
  const router = useRouter();
  const firstTeam = me.data?.teams[0]?.id;

  useEffect(() => {
    if (firstTeam) router.replace(`/teams/${teamSlug(firstTeam)}`);
  }, [firstTeam, router]);

  if (userId === undefined) return null; // hydrating
  if (!userId || me.isError) return <SignIn />;
  if (me.data && !firstTeam)
    return (
      <p className="p-6 text-sm">{me.data.name} isn&apos;t on any team yet.</p>
    );
  return null;
}
